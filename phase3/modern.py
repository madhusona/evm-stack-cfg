"""
Builds the modern corpora of PROTOCOL.md, Amendment 2 (A2.1): the same 100
Solidity 0.8 contracts compiled three ways with solc 0.8.28 (EVM version
cancun): optimizer off, optimizer on (200 runs), and via-IR with optimizer on.

    python -m phase3.modern --repos /path/oz=openzeppelin@c64a1ed.. --repos /path/solmate=solmate@89365b8.. \
        --solc node_modules/solc --out phase3_data/modern [--n 100]

Selection, fixed in the protocol:
  1. candidates = every concrete contract (contractKind "contract", not
     abstract) in the repositories' source folders (OpenZeppelin: contracts/,
     mocks included; solmate: src/ without src/test/), sorted by file and name;
  2. shuffle the candidates with random.Random(0);
  3. walk that order and accept a contract if it compiles in all three modes,
     needs no library linking, its optimizer-off runtime code is at least 200
     bytes after metadata removal, and that code differs from every contract
     already accepted; stop at --n.
Taking contracts in a random order and keeping those that pass gives a
uniform random sample of the passing contracts.

Writes <out>/modern_off, modern_opt, modern_ir (one .hex per contract, same
names in all three), manifest.csv (one row per accepted contract) and
rejected.csv (every candidate examined but not accepted, with the reason).
"""
import argparse
import csv
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from evm_cfg_plus import build_cfg_from_hex, strip_solc_metadata  # noqa: E402

SOLC_VERSION = "0.8.28"
MODES = {
    "off": {"optimizer": {"enabled": False}},
    "opt": {"optimizer": {"enabled": True, "runs": 200}},
    "ir": {"optimizer": {"enabled": True, "runs": 200}, "viaIR": True},
}
SOURCE_DIRS = {"openzeppelin": ("contracts",), "solmate": ("src",)}
EXCLUDE = re.compile(r"(^|/)test(/|$)")


def compile_json(solc, roots, sources, settings, select, timeout=1800):
    inp = {"language": "Solidity",
           "sources": {s: {"content": open(os.path.join(r, s)).read()} for r, s in sources},
           "settings": {**settings, "outputSelection": select}}
    req = json.dumps({"solc": os.path.abspath(solc), "roots": [os.path.abspath(r) for r in roots], "input": inp})
    p = subprocess.run(["node", "--stack-size=65500", os.path.join(os.path.dirname(__file__), "solc_compile.js")],
                       input=req, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        return {"errors": [{"severity": "error", "message": p.stderr[-500:]}]}
    return json.loads(p.stdout)


def errors(out):
    return [e for e in out.get("errors", []) if e.get("severity") == "error"]


def candidates(solc, repo_root, repo, roots):
    files = []
    for d in SOURCE_DIRS[repo]:
        for dp, _, fs in os.walk(os.path.join(repo_root, d)):
            for f in fs:
                rel = os.path.relpath(os.path.join(dp, f), repo_root)
                if f.endswith(".sol") and not EXCLUDE.search(os.path.relpath(rel, d)):
                    files.append(rel)
    asts = {}
    files = sorted(files)
    for i in range(0, len(files), 20):          # solc-js runs out of memory on all files at once
        batch = files[i:i + 20]
        out = compile_json(solc, roots, [(repo_root, f) for f in batch], {"stopAfter": "parsing"}, {"*": {"": ["ast"]}})
        if not out.get("sources"):
            for f in batch:                     # one file at a time
                o = compile_json(solc, roots, [(repo_root, f)], {"stopAfter": "parsing"}, {"*": {"": ["ast"]}})
                asts.update({k: v.get("ast") for k, v in o.get("sources", {}).items()})
        else:
            asts.update({k: v.get("ast") for k, v in out["sources"].items()})
    cands = []
    for f in files:
        ast = asts.get(f)
        if not ast:
            continue
        for node in ast.get("nodes", []):
            if node.get("nodeType") == "ContractDefinition" and node.get("contractKind") == "contract" \
                    and not node.get("abstract", False):
                cands.append((repo, f, node["name"]))
    return cands


def licence(path):
    m = re.search(r"SPDX-License-Identifier:\s*([^\s*]+)", open(path).read(4000))
    return m.group(1) if m else ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repos", action="append", required=True, help="PATH=NAME@COMMIT, NAME in openzeppelin, solmate")
    ap.add_argument("--solc", required=True, help="path to node_modules/solc (version 0.8.28)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=100)
    args = ap.parse_args()
    ver = subprocess.run(["node", "-e", f"console.log(require({json.dumps(os.path.abspath(args.solc))}).version())"],
                         capture_output=True, text=True).stdout.strip()
    if not ver.startswith(SOLC_VERSION):
        raise SystemExit(f"solc-js {ver!r} is not {SOLC_VERSION}")
    repos = {}
    for spec in args.repos:
        path, rest = spec.split("=", 1)
        name, commit = rest.split("@", 1)
        head = subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        if not head.startswith(commit):
            raise SystemExit(f"{path} is at {head}, protocol pins {commit}")
        repos[name] = (path, head)
    roots = [p for p, _ in repos.values()]
    cands = []
    for name, (path, _) in repos.items():
        c = candidates(args.solc, path, name, [path])
        print(f"{name}: {len(c)} concrete contracts", flush=True)
        cands += c
    cands.sort()
    random.Random(0).shuffle(cands)
    for m in MODES:
        os.makedirs(os.path.join(args.out, f"modern_{m}"), exist_ok=True)
    cache, accepted, rejected, seen = {}, [], [], set()
    t0 = time.time()
    for repo, f, name in cands:
        if len(accepted) >= args.n:
            break
        root = repos[repo][0]
        codes, reason = {}, ""
        for m, st in MODES.items():
            key = (repo, f, m)
            if key not in cache:
                cache[key] = compile_json(args.solc, [root], [(root, f)], {**st, "evmVersion": "cancun"},
                                          {f: {"*": ["evm.deployedBytecode.object", "evm.deployedBytecode.linkReferences"]}})
            out = cache[key]
            if errors(out):
                reason = f"compile error ({m}): " + errors(out)[0].get("message", "")[:120].replace("\n", " ")
                break
            db = out.get("contracts", {}).get(f, {}).get(name, {}).get("evm", {}).get("deployedBytecode", {})
            if db.get("linkReferences"):
                reason = "needs library linking"
                break
            if not db.get("object"):
                reason = f"no runtime code ({m})"
                break
            codes[m] = bytes.fromhex(db["object"])
        if not reason:
            off = strip_solc_metadata(codes["off"])
            if len(off) < 200:
                reason = f"runtime code under 200 bytes ({len(off)})"
            elif hashlib.sha256(off).hexdigest() in seen:
                reason = "same runtime code as an accepted contract"
        if reason:
            rejected.append({"repo": repo, "file": f, "contract": name, "reason": reason})
            continue
        seen.add(hashlib.sha256(strip_solc_metadata(codes["off"])).hexdigest())
        cid = f"m{len(accepted) + 1:03d}"
        for m, code in codes.items():
            open(os.path.join(args.out, f"modern_{m}", f"{cid}.hex"), "w").write(code.hex() + "\n")
        row = {"id": cid, "repo": repo, "commit": repos[repo][1], "file": f, "contract": name,
               "licence": licence(os.path.join(root, f)), "solc": ver}
        for m, code in codes.items():
            s = strip_solc_metadata(code)
            row[f"bytes_{m}"] = len(s)
            row[f"blocks_{m}"] = len(build_cfg_from_hex(s.hex(), resolver="backward").blocks)
        accepted.append(row)
        print(f"  accepted {cid} {repo}:{f}:{name} ({len(accepted)}/{args.n}, {time.time() - t0:.0f}s)", flush=True)
    for fname, rows in (("manifest.csv", accepted), ("rejected.csv", rejected)):
        with open(os.path.join(args.out, fname), "w", newline="") as fh:
            if rows:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
    print(f"accepted {len(accepted)}, rejected {len(rejected)} of {len(cands)} candidates "
          f"({time.time() - t0:.0f}s); wrote {args.out}")
    if len(accepted) < args.n:
        print(f"WARNING: only {len(accepted)} contracts passed the selection rule")


if __name__ == "__main__":
    main()
