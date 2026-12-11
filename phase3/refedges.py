"""
Reference edges per contract for Phase 3 scoring, from the independent
explorer in reference/ground_truth.py (no code shared with the extractor).

    python -m phase3.refedges --in-dir DIR --out FILE.json [--cap 200000]

Writes {contract: {"usable", "capped", "top_target", "undefined_opcode",
"states", "edges": [[pc, target], ...]}} on metadata-stripped code. Finished
contracts are skipped when rerun.
"""
import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "reference"))

from evm_cfg_plus import load_bytecode, strip_solc_metadata  # noqa: E402
from ground_truth import explore  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cap", type=int, default=200000)
    args = ap.parse_args()
    out = json.load(open(args.out)) if os.path.exists(args.out) else {}
    files = sorted(f for f in os.listdir(args.in_dir) if f.endswith((".hex", ".txt")))
    t0 = time.time()
    for k, f in enumerate(files):
        name = f.rsplit(".", 1)[0]
        if name in out:
            continue
        code = strip_solc_metadata(load_bytecode(open(os.path.join(args.in_dir, f)).read()))
        edges, info = explore(code, cap=args.cap)
        usable = not (info["capped"] or info["top_target"] or info["undefined_opcode"])
        out[name] = {"usable": usable, **info, "edges": sorted(edges)}
        if (k + 1) % 25 == 0:
            json.dump(out, open(args.out, "w"))
            print(f"  {k + 1}/{len(files)} ({time.time() - t0:.0f}s)", flush=True)
    json.dump(out, open(args.out, "w"))
    print(f"wrote {args.out}: usable for {sum(v['usable'] for v in out.values())}/{len(out)}")


if __name__ == "__main__":
    main()
