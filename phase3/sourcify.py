"""
Deployed corpus of PROTOCOL.md, Amendment 2 (A2.1): 100 verified Solidity
>= 0.8.20 contracts on Ethereum mainnet from Sourcify (API v2). Needs access
to sourcify.dev (run on the laptop).

    python -m phase3.sourcify --out phase3_data/deployed [--pool 1000] [--n 100] [--start-after MATCH_ID]

Rule:
  1. page through GET /v2/contracts/1?sort=desc&limit=200, newest first
     (or, with --start-after, older than that matchId; the run records the
     first matchId it saw so that the same pool can be rebuilt);
  2. keep a contract if runtimeMatch is "exact_match", the language is
     Solidity, the compiler is >= 0.8.20, its on-chain runtime code is not an
     EIP-1167 minimal proxy, is at least 200 bytes after metadata removal, and
     differs from every contract already kept; stop at --pool contracts;
  3. draw --n of the pool with random.Random(0) (pool sorted by matchId).
Writes <out>/<address>.hex, manifest.csv (sample), pool.csv (whole pool,
with the start matchId) and skipped.csv (reason per skipped contract).
"""
import argparse
import csv
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from evm_cfg_plus import strip_solc_metadata  # noqa: E402

API = "https://sourcify.dev/server/v2"
EIP1167 = "363d3d373d3d3d363d73"


def get(url, tries=6):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "evm-stack-cfg-phase3/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 ** k)
        except Exception:
            time.sleep(2 ** k)
    raise SystemExit(f"giving up on {url}")


def version_ok(v):
    m = re.match(r"v?(\d+)\.(\d+)\.(\d+)", v or "")
    return bool(m) and tuple(map(int, m.groups())) >= (0, 8, 20)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pool", type=int, default=1000)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--start-after", default=None, help="matchId to start below (reproduces a recorded pool)")
    ap.add_argument("--sleep", type=float, default=0.25)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    pool, skipped, seen = [], [], set()
    after, first = args.start_after, None
    while len(pool) < args.pool:
        url = f"{API}/contracts/1?sort=desc&limit=200" + (f"&afterMatchId={after}" if after else "")
        page = (get(url) or {}).get("results", [])
        if not page:
            break
        for item in page:
            first = first or item["matchId"]
            after = item["matchId"]
            if len(pool) >= args.pool:
                break
            addr = item["address"]
            if item.get("runtimeMatch") != "exact_match":
                skipped.append({"address": addr, "matchId": item["matchId"], "reason": "runtime match not exact"})
                continue
            time.sleep(args.sleep)
            c = get(f"{API}/contract/1/{addr}?fields=runtimeBytecode.onchainBytecode,compilation.language,"
                    "compilation.compilerVersion,compilation.name") or {}
            comp = c.get("compilation") or {}
            code_hex = ((c.get("runtimeBytecode") or {}).get("onchainBytecode") or "")
            code_hex = code_hex[2:] if code_hex.startswith("0x") else code_hex
            reason = ""
            if comp.get("language") != "Solidity":
                reason = f"language {comp.get('language')}"
            elif not version_ok(comp.get("compilerVersion")):
                reason = f"compiler {comp.get('compilerVersion')}"
            elif not code_hex:
                reason = "no runtime bytecode"
            elif code_hex.lower().startswith(EIP1167):
                reason = "EIP-1167 minimal proxy"
            else:
                s = strip_solc_metadata(bytes.fromhex(code_hex))
                h = hashlib.sha256(s).hexdigest()
                if len(s) < 200:
                    reason = f"runtime code under 200 bytes ({len(s)})"
                elif h in seen:
                    reason = "same runtime code as a pooled contract"
                else:
                    seen.add(h)
                    pool.append({"address": addr, "matchId": item["matchId"], "verifiedAt": item.get("verifiedAt"),
                                 "compilerVersion": comp.get("compilerVersion"), "name": comp.get("name"),
                                 "bytes": len(s), "code": code_hex})
            if reason:
                skipped.append({"address": addr, "matchId": item["matchId"], "reason": reason})
        print(f"  pool {len(pool)}/{args.pool}, skipped {len(skipped)}", flush=True)
    pool.sort(key=lambda r: int(r["matchId"]))
    sample = random.Random(0).sample(pool, min(args.n, len(pool)))
    for r in sample:
        open(os.path.join(args.out, f"{r['address'].lower()}.hex"), "w").write(r["code"] + "\n")
    fields = ["address", "matchId", "verifiedAt", "compilerVersion", "name", "bytes"]
    for fname, rows in (("manifest.csv", sample), ("pool.csv", pool)):
        with open(os.path.join(args.out, fname), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
    with open(os.path.join(args.out, "skipped.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["address", "matchId", "reason"])
        w.writeheader()
        w.writerows(skipped)
    json.dump({"start_after": args.start_after, "first_match_id_seen": first, "pool": len(pool),
               "sample": len(sample), "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
              open(os.path.join(args.out, "fetch_info.json"), "w"), indent=1)
    print(f"pool {len(pool)}, sample {len(sample)} written to {args.out}")


if __name__ == "__main__":
    main()
