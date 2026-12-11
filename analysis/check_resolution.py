"""
Two checks behind Sections 5.1 and 5.2 of the paper.

1. Metadata: build stack and backward CFGs WITHOUT stripping the solc
   metadata record and report the jump sites that lie inside the record
   (hash bytes decoded as JUMP/JUMPI) with their state, plus the number of
   blocks the record adds. The backward scan reports them as unresolved;
   the stack resolver, which tracks reachability, as not reached.
2. Cross-block misses: for every jump the backward scan leaves unresolved
   (metadata stripped), take the target(s) the stack resolver found and test
   whether the target constant is pushed inside the jump's own block.
3. Return-address provenance: rerun the abstract interpretation with the
   provenance domain, which records the pc of the PUSH behind every constant.
   For each backward-scan miss, report where the target's PUSH sits and
   whether the block holding it ends in a JUMP to a different place, i.e.
   whether the constant is a return address pushed at a call site.

    python analysis/check_resolution.py --hex data/hex --out results/resolution_checks.json
"""
import argparse
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from evm_cfg_plus import (ProvenanceDomain, _find_block_boundaries, _split_blocks,  # noqa: E402
                          build_cfg_from_hex, disassemble, load_bytecode,
                          run_abstract_interpretation, strip_solc_metadata)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hex", required=True, help="folder of runtime bytecode (.txt/.hex)")
    ap.add_argument("--L", type=int, default=5)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    files = sorted(f for f in os.listdir(args.hex) if f.endswith((".txt", ".hex")))

    meta = {"contracts": len(files), "with_metadata_record": 0, "blocks_with_metadata": 0, "blocks_stripped": 0}
    for r in ("stack", "backward"):
        meta[f"{r}_unresolved_with_metadata"] = 0
        meta[f"{r}_unresolved_inside_metadata"] = 0
        meta[f"{r}_unresolved_stripped"] = 0
    in_meta_contracts = set()
    cross = Counter()
    prov = Counter()

    for f in files:
        code = load_bytecode(open(os.path.join(args.hex, f), errors="replace").read())
        stripped = strip_solc_metadata(code)
        if len(stripped) < len(code):
            meta["with_metadata_record"] += 1
        mstart = len(stripped)
        for r in ("stack", "backward"):
            raw = build_cfg_from_hex(code.hex(), resolver=r, L=args.L)
            clean = build_cfg_from_hex(stripped.hex(), resolver=r, L=args.L)
            meta[f"{r}_unresolved_with_metadata"] += len(raw.unresolved_jumps)
            inside = [pc for pc in raw.unresolved_jumps if pc >= mstart]
            for js in raw.jump_sites:
                if js.pc >= mstart:
                    meta[f"{r}_sites_inside_metadata_{js.state}"] = meta.get(f"{r}_sites_inside_metadata_{js.state}", 0) + 1
            meta[f"{r}_unresolved_inside_metadata"] += len(inside)
            if r == "stack" and any(js.pc >= mstart for js in raw.jump_sites):
                in_meta_contracts.add(f)
            meta[f"{r}_unresolved_stripped"] += len(clean.unresolved_jumps)
            if r == "stack":
                meta["blocks_with_metadata"] += len(raw.blocks)
                meta["blocks_stripped"] += len(clean.blocks)
                st = clean
            else:
                bw = clean
        # cross-block test on the stripped CFGs
        start = {b.id: b.start_pc for b in st.blocks}
        by_end = {b.instrs[-1].pc: b for b in st.blocks if b.instrs}
        for pc in bw.unresolved_jumps:
            blk = by_end[pc]
            cross["unresolved_" + blk.instrs[-1].name] += 1
            targets = [start[e.dst] for e in st.edges if e.src == blk.id and e.kind in ("jump", "cond_true")]
            cross[f"targets_per_site_{len(targets)}"] += 1
            pushed = {int.from_bytes(i.imm, "big") for i in blk.instrs if i.name.startswith("PUSH") and i.imm}
            cross["target_pushed_in_same_block" if any(t in pushed for t in targets) else "target_pushed_in_other_block"] += 1
        # provenance of the targets of every backward-scan miss
        if bw.unresolved_jumps:
            instrs = disassemble(stripped)
            blocks = _split_blocks(instrs, _find_block_boundaries(instrs))
            jd = {i.pc: b.id for b in blocks for i in b.instrs if i.name == "JUMPDEST"}
            block_of_pc = {i.pc: b for b in blocks for i in b.instrs}
            sites, _ = run_abstract_interpretation(blocks, jd, ProvenanceDomain(16))
            by_pc = {js.pc: js for js in sites.values()}
            for pc in bw.unresolved_jumps:
                js = by_pc[pc]
                for t in js.targets:
                    origins = js.target_origins.get(t, [])
                    prov["targets"] += 1
                    prov[f"origins_per_target_{len(origins)}"] += 1
                    for o in origins:
                        ob = block_of_pc[o]
                        prov["push_is_PUSH" if ob.instrs and any(i.pc == o and i.name.startswith("PUSH") for i in ob.instrs) else "push_not_a_PUSH"] += 1
                        prov["push_in_other_block" if ob.start_pc != block_of_pc[pc].start_pc else "push_in_same_block"] += 1
                        # follow fall-through blocks to the first block that ends in a jump
                        cb, hops = ob, 0
                        idx = {b.start_pc: k for k, b in enumerate(blocks)}
                        while cb.instrs[-1].name not in ("JUMP", "JUMPI") and hops < 8 \
                                and idx[cb.start_pc] + 1 < len(blocks):
                            cb, hops = blocks[idx[cb.start_pc] + 1], hops + 1
                        call_jump = cb.instrs[-1]
                        callee = by_pc.get(call_jump.pc)
                        if call_jump.name == "JUMP" and callee is not None and callee.targets and t not in callee.targets:
                            prov["pushed_before_a_call_jump_elsewhere"] += 1
                            prov[f"call_jump_after_{hops}_fallthrough_blocks"] += 1
                        elif call_jump.name == "JUMPI":
                            # continuation address pushed before a loop inside the
                            # same routine (e.g. solc's storage-clearing loop)
                            prov["pushed_before_a_loop_continuation"] += 1
                        else:
                            prov["other"] += 1
    meta["contracts_with_jump_sites_inside_metadata"] = len(in_meta_contracts)
    out = {"metadata": meta, "backward_misses": dict(cross), "return_provenance": dict(prov)}
    print(json.dumps(out, indent=1))
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        json.dump(out, open(args.out, "w"), indent=1)


if __name__ == "__main__":
    main()
