"""
Compare EVM-LiSA results before and after deviation D1 (PROTOCOL.md,
Amendment 2, A2.7): for each corpus, how many contracts have the same status
and exactly the same edges in both runs.

    python -m phase3.compare_evmlisa OLD_DIR phase3_results

OLD_DIR holds the stage 2 files, one per corpus (<corpus>.json, moved from
phase3_results/tools/<corpus>/evmlisa.json before the rerun).
"""
import json
import os
import sys

CORPORA = ["handbuilt", "legacy", "modern_off", "modern_opt", "modern_ir", "deployed"]


def main(old_dir, results):
    for c in CORPORA:
        po, pn = os.path.join(old_dir, f"{c}.json"), os.path.join(results, "tools", c, "evmlisa.json")
        if not (os.path.exists(po) and os.path.exists(pn)):
            print(f"{c}: missing ({'old' if not os.path.exists(po) else 'new'})")
            continue
        old, new = json.load(open(po)), json.load(open(pn))
        same = diff_status = diff_edges = 0
        examples = []
        for k in sorted(set(old) | set(new)):
            o, n = old.get(k, {}), new.get(k, {})
            if o.get("status") != n.get("status"):
                diff_status += 1
                if len(examples) < 5:
                    examples.append(f"{k}: {o.get('status')} -> {n.get('status')}")
            elif sorted(map(tuple, o.get("edges", []))) != sorted(map(tuple, n.get("edges", []))):
                diff_edges += 1
                if len(examples) < 5:
                    examples.append(f"{k}: edges differ ({len(o.get('edges', []))} -> {len(n.get('edges', []))})")
            else:
                same += 1
        print(f"{c}: {same} identical, {diff_status} status changed, {diff_edges} edges changed"
              + (f"  e.g. {'; '.join(examples)}" if examples else ""))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
