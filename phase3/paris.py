"""
Builds the Paris corpora of PROTOCOL.md, Amendment 3 (A3.B): the 100 accepted
modern contracts (data/phase3/modern/manifest.csv) compiled again with solc
0.8.28 in the same three modes, with evmVersion "paris" instead of "cancun".

    python -m phase3.paris --repos /path/oz=openzeppelin@c64a1ed.. --repos /path/solmate=solmate@89365b8.. \
        --solc node_modules/solc --manifest data/phase3/modern/manifest.csv --out data/phase3/modern_paris

No contract is reselected or replaced: a contract that fails in a mode is
recorded in failures.csv and left out of that mode only.

Writes <out>/paris_off, paris_opt, paris_ir (one .hex per contract, the same
names as the Cancun corpora), manifest.csv (one row per contract and mode
compiled) and failures.csv.
"""
import argparse
import csv
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from evm_cfg_plus import disassemble, strip_solc_metadata  # noqa: E402
from phase3.modern import MODES, SOLC_VERSION, compile_json, errors  # noqa: E402

EVM_VERSION = "paris"
# Opcodes missing from EtherSolve's opcode table (PROTOCOL.md, A2.7, O1).
NOT_IN_ETHERSOLVE = {0x1E: "CLZ", 0x48: "BASEFEE", 0x49: "BLOBHASH", 0x4A: "BLOBBASEFEE",
                     0x5C: "TLOAD", 0x5D: "TSTORE", 0x5E: "MCOPY", 0x5F: "PUSH0"}


def unknown_to_ethersolve(code: bytes):
    return sorted({NOT_IN_ETHERSOLVE[code[i.pc]] for i in disassemble(code) if code[i.pc] in NOT_IN_ETHERSOLVE})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repos", action="append", required=True, help="PATH=NAME@COMMIT")
    ap.add_argument("--solc", required=True, help="path to node_modules/solc (version 0.8.28)")
    ap.add_argument("--manifest", required=True, help="the Cancun manifest of accepted contracts")
    ap.add_argument("--out", required=True)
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
        repos[name] = path
    rows = list(csv.DictReader(open(args.manifest)))
    for m in MODES:
        os.makedirs(os.path.join(args.out, f"paris_{m}"), exist_ok=True)
    cache, made, failures = {}, [], []
    for row in rows:
        root, f, name = repos[row["repo"]], row["file"], row["contract"]
        for m, st in MODES.items():
            key = (row["repo"], f, m)
            if key not in cache:
                cache[key] = compile_json(args.solc, [root], [(root, f)], {**st, "evmVersion": EVM_VERSION},
                                          {f: {"*": ["evm.deployedBytecode.object", "evm.deployedBytecode.linkReferences"]}})
            out = cache[key]
            db = out.get("contracts", {}).get(f, {}).get(name, {}).get("evm", {}).get("deployedBytecode", {})
            reason = ""
            if errors(out):
                reason = "compile error: " + errors(out)[0].get("message", "")[:160].replace("\n", " ")
            elif db.get("linkReferences"):
                reason = "needs library linking"
            elif not db.get("object"):
                reason = "no runtime code"
            if reason:
                failures.append({"id": row["id"], "mode": m, "contract": name, "reason": reason})
                continue
            code = bytes.fromhex(db["object"])
            open(os.path.join(args.out, f"paris_{m}", f"{row['id']}.hex"), "w").write(code.hex() + "\n")
            s = strip_solc_metadata(code)
            made.append({"id": row["id"], "mode": m, "repo": row["repo"], "file": f, "contract": name,
                         "solc": ver, "evm_version": EVM_VERSION, "bytes": len(s),
                         "not_decoded_by_ethersolve": " ".join(unknown_to_ethersolve(s))})
        print(f"{row['id']} done", flush=True)
    for fname, rs, fields in (("manifest.csv", made, ["id", "mode", "repo", "file", "contract", "solc", "evm_version",
                                                       "bytes", "not_decoded_by_ethersolve"]),
                              ("failures.csv", failures, ["id", "mode", "contract", "reason"])):
        with open(os.path.join(args.out, fname), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(rs)
    per_mode = {m: sum(1 for r in made if r["mode"] == m) for m in MODES}
    print(f"compiled {per_mode}; failures {len(failures)}")


if __name__ == "__main__":
    main()
