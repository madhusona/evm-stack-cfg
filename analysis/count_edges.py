"""
Edge-kind counts per CFG directory (Tables 2 and 3 of the paper).

    python analysis/count_edges.py results/cfg/backward_L5 results/cfg/backward_L10 \
        results/cfg/backward_L20 results/cfg/stack --json results/edge_counts.json

Also checks whether directories hold bit-identical CFGs (same edges and
unresolved sites for every contract), which is the window-sweep result (RQ1).
"""
import argparse
import json
from pathlib import Path

KINDS = ["jump", "cond_true", "cond_false", "fallthrough", "terminal"]
STATES = ["resolved", "partially_resolved", "unresolved", "not_reached"]


def load_dir(d: Path) -> dict:
    out = {}
    for p in sorted(d.glob("*.json")):
        o = json.loads(p.read_text())
        edges = sorted((e["src"], -1 if e.get("dst") is None else e["dst"], e["kind"]) for e in o["edges"])
        sites = sum(1 for b in o["blocks"] if b["instrs"] and b["instrs"][-1]["op"] in ("JUMP", "JUMPI"))
        states = [js["state"] for js in o.get("jump_sites", [])]
        info = o.get("analysis", {})
        out[p.stem] = (edges, sorted(o["unresolved_jumps"]), len(o["blocks"]), sites, states, info)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--json", default=None, help="write the counts here")
    args = ap.parse_args()
    table, loaded = {}, {}
    print(f"{'directory':<40s} {'contracts':>9s} {'blocks':>7s} " + " ".join(f"{k:>11s}" for k in KINDS)
          + f" {'unresolved':>10s} {'jump_sites':>10s}")
    for d in args.dirs:
        cfgs = load_dir(Path(d))
        loaded[d] = cfgs
        c = {k: 0 for k in KINDS}
        unres = blocks = 0
        sites = 0
        st = {k: 0 for k in STATES}
        flags = {"possibly_incomplete": 0, "constant_condition_jumpi": 0,
                 "blocks_with_several_entry_heights": 0}
        for edges, u, nb, ns, states, info in cfgs.values():
            sites += ns
            for x in states:
                st[x] += 1
            flags["possibly_incomplete"] += bool(info.get("possibly_incomplete"))
            flags["constant_condition_jumpi"] += info.get("constant_condition_jumpi", 0)
            flags["blocks_with_several_entry_heights"] += info.get("blocks_with_several_entry_heights", 0)
            for _, _, k in edges:
                if k in c:
                    c[k] += 1
            unres += len(u)
            blocks += nb
        c.update(contracts=len(cfgs), blocks=blocks, unresolved=unres,
                 jump_sites=sites, contracts_with_unresolved=sum(1 for v in cfgs.values() if v[1]),
                 site_states=st, contracts_possibly_incomplete=flags["possibly_incomplete"],
                 constant_condition_jumpi=flags["constant_condition_jumpi"],
                 blocks_with_several_entry_heights=flags["blocks_with_several_entry_heights"])
        table[d] = c
        print(f"{d:<40s} {c['contracts']:>9d} {blocks:>7d} " + " ".join(f"{c[k]:>11d}" for k in KINDS)
              + f" {unres:>10d} {c['jump_sites']:>10d}  states={st}")
    names = list(loaded)
    for a, b in zip(names, names[1:]):
        same = loaded[a].keys() == loaded[b].keys() and all(loaded[a][s][:2] == loaded[b][s][:2] for s in loaded[a])
        print(f"identical CFGs: {a} vs {b}: {same}")
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
