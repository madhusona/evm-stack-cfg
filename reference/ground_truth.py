"""
Bounded, merge-free abstract-state reference for jump edges, and the
precision/recall of each resolver against it.

    python reference/ground_truth.py --corpus messiq=data/hex --out results/reference

Independence: this file does NOT import the extractor's disassembler, block
splitter, opcode table or arithmetic. It has its own (written separately from
evm_cfg_plus.py, following the Yellow Paper). The only things taken from
evm_cfg_plus.py are the resolvers being scored (build_cfg_from_hex) and the
input helpers (load_bytecode, strip_solc_metadata), which run before both.

Reference: starting at pc 0 with an empty stack, interpret instruction by
instruction, keeping every distinct (pc, stack) state at jump targets and
JUMPI fall-throughs, and never merging states. Constants are exact; TOP stands
for values the code cannot know statically (calldata, storage, environment,
memory). Stack underflow, overflow, undefined opcodes and jumps to a constant
that is not a JUMPDEST end the path, as in the EVM. Each jump site records
every target it can take. Both successors of a JUMPI are explored (the
reference describes structurally possible edges, like the CFGs it scores).

A contract's reference is left out of the scores, and counted, if the
exploration hits --cap states, or if some reached jump pops TOP (its targets
cannot be enumerated), or if an undefined opcode is reached.

Edges are compared as (jump pc, target pc) pairs, so the comparison does not
depend on how either side numbers its blocks.
Writes ground_truth_contracts.csv and ground_truth.csv.
"""
import argparse
import os
import sys
import time
from collections import deque

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from evm_cfg_plus import build_cfg_from_hex, load_bytecode, strip_solc_metadata  # noqa: E402

RESOLVERS = ("backward", "stack", "stackset")
W = 1 << 256
M = W - 1
STACK_LIMIT = 1024


class Unknown:
    __slots__ = ()

    def __repr__(self):
        return "?"


U = Unknown()

# ---- own opcode table: opcode -> (mnemonic, items popped, items pushed) ----
SPEC = {}


def _add(code, name, i, o):
    SPEC[code] = (name, i, o)


for _c, _n, _i, _o in [
    (0x00, "STOP", 0, 0), (0x01, "ADD", 2, 1), (0x02, "MUL", 2, 1), (0x03, "SUB", 2, 1),
    (0x04, "DIV", 2, 1), (0x05, "SDIV", 2, 1), (0x06, "MOD", 2, 1), (0x07, "SMOD", 2, 1),
    (0x08, "ADDMOD", 3, 1), (0x09, "MULMOD", 3, 1), (0x0A, "EXP", 2, 1), (0x0B, "SIGNEXTEND", 2, 1),
    (0x10, "LT", 2, 1), (0x11, "GT", 2, 1), (0x12, "SLT", 2, 1), (0x13, "SGT", 2, 1),
    (0x14, "EQ", 2, 1), (0x15, "ISZERO", 1, 1), (0x16, "AND", 2, 1), (0x17, "OR", 2, 1),
    (0x18, "XOR", 2, 1), (0x19, "NOT", 1, 1), (0x1A, "BYTE", 2, 1), (0x1B, "SHL", 2, 1),
    (0x1C, "SHR", 2, 1), (0x1D, "SAR", 2, 1), (0x1E, "CLZ", 1, 1), (0x20, "KECCAK256", 2, 1),
    (0x30, "ADDRESS", 0, 1), (0x31, "BALANCE", 1, 1), (0x32, "ORIGIN", 0, 1), (0x33, "CALLER", 0, 1),
    (0x34, "CALLVALUE", 0, 1), (0x35, "CALLDATALOAD", 1, 1), (0x36, "CALLDATASIZE", 0, 1),
    (0x37, "CALLDATACOPY", 3, 0), (0x38, "CODESIZE", 0, 1), (0x39, "CODECOPY", 3, 0),
    (0x3A, "GASPRICE", 0, 1), (0x3B, "EXTCODESIZE", 1, 1), (0x3C, "EXTCODECOPY", 4, 0),
    (0x3D, "RETURNDATASIZE", 0, 1), (0x3E, "RETURNDATACOPY", 3, 0), (0x3F, "EXTCODEHASH", 1, 1),
    (0x40, "BLOCKHASH", 1, 1), (0x41, "COINBASE", 0, 1), (0x42, "TIMESTAMP", 0, 1),
    (0x43, "NUMBER", 0, 1), (0x44, "PREVRANDAO", 0, 1), (0x45, "GASLIMIT", 0, 1),
    (0x46, "CHAINID", 0, 1), (0x47, "SELFBALANCE", 0, 1), (0x48, "BASEFEE", 0, 1),
    (0x49, "BLOBHASH", 1, 1), (0x4A, "BLOBBASEFEE", 0, 1),
    (0x50, "POP", 1, 0), (0x51, "MLOAD", 1, 1), (0x52, "MSTORE", 2, 0), (0x53, "MSTORE8", 2, 0),
    (0x54, "SLOAD", 1, 1), (0x55, "SSTORE", 2, 0), (0x56, "JUMP", 1, 0), (0x57, "JUMPI", 2, 0),
    (0x58, "PC", 0, 1), (0x59, "MSIZE", 0, 1), (0x5A, "GAS", 0, 1), (0x5B, "JUMPDEST", 0, 0),
    (0x5C, "TLOAD", 1, 1), (0x5D, "TSTORE", 2, 0), (0x5E, "MCOPY", 3, 0), (0x5F, "PUSH0", 0, 1),
    (0xF0, "CREATE", 3, 1), (0xF1, "CALL", 7, 1), (0xF2, "CALLCODE", 7, 1), (0xF3, "RETURN", 2, 0),
    (0xF4, "DELEGATECALL", 6, 1), (0xF5, "CREATE2", 4, 1), (0xFA, "STATICCALL", 6, 1),
    (0xFD, "REVERT", 2, 0), (0xFE, "INVALID", 0, 0), (0xFF, "SELFDESTRUCT", 1, 0),
]:
    _add(_c, _n, _i, _o)
for _j in range(1, 33):
    _add(0x5F + _j, f"PUSH{_j}", 0, 1)
for _j in range(1, 17):
    _add(0x7F + _j, f"DUP{_j}", _j, _j + 1)
    _add(0x8F + _j, f"SWAP{_j}", _j + 1, _j + 1)
for _j in range(5):
    _add(0xA0 + _j, f"LOG{_j}", 2 + _j, 0)

HALTS = {"STOP", "RETURN", "REVERT", "INVALID", "SELFDESTRUCT"}


def _signed(x):
    return x - W if x >> 255 else x


def compute(name, a):
    """Pure opcodes on known 256-bit words; a[0] is the former stack top.
    Returns None for opcodes whose result is not a pure function of operands."""
    if name == "ADD":
        return (a[0] + a[1]) % W
    if name == "MUL":
        return (a[0] * a[1]) % W
    if name == "SUB":
        return (a[0] - a[1]) % W
    if name == "DIV":
        return a[0] // a[1] if a[1] else 0
    if name == "SDIV":
        if a[1] == 0:
            return 0
        x, y = _signed(a[0]), _signed(a[1])
        q = abs(x) // abs(y)
        return (q if (x >= 0) == (y >= 0) else -q) % W
    if name == "MOD":
        return a[0] % a[1] if a[1] else 0
    if name == "SMOD":
        if a[1] == 0:
            return 0
        x, y = _signed(a[0]), _signed(a[1])
        r = abs(x) % abs(y)
        return (r if x >= 0 else -r) % W
    if name == "ADDMOD":
        return (a[0] + a[1]) % a[2] if a[2] else 0
    if name == "MULMOD":
        return (a[0] * a[1]) % a[2] if a[2] else 0
    if name == "EXP":
        return pow(a[0], a[1], W)
    if name == "SIGNEXTEND":
        if a[0] >= 31:
            return a[1]
        bits = 8 * (a[0] + 1)
        low = a[1] & ((1 << bits) - 1)
        return (low - (1 << bits)) % W if low >> (bits - 1) else low
    if name == "LT":
        return int(a[0] < a[1])
    if name == "GT":
        return int(a[0] > a[1])
    if name == "SLT":
        return int(_signed(a[0]) < _signed(a[1]))
    if name == "SGT":
        return int(_signed(a[0]) > _signed(a[1]))
    if name == "EQ":
        return int(a[0] == a[1])
    if name == "ISZERO":
        return int(a[0] == 0)
    if name == "AND":
        return a[0] & a[1]
    if name == "OR":
        return a[0] | a[1]
    if name == "XOR":
        return a[0] ^ a[1]
    if name == "NOT":
        return M ^ a[0]
    if name == "BYTE":
        return (a[1] >> (8 * (31 - a[0]))) & 0xFF if a[0] < 32 else 0
    if name == "SHL":
        return (a[1] << a[0]) % W if a[0] < 256 else 0
    if name == "SHR":
        return a[1] >> a[0] if a[0] < 256 else 0
    if name == "SAR":
        return (_signed(a[1]) >> min(a[0], 256)) % W
    if name == "CLZ":
        return 256 - a[0].bit_length()
    return None


def decode(code: bytes):
    """pc -> (name, immediate value or None); also the set of valid JUMPDESTs."""
    ins, jds, pc = {}, set(), 0
    while pc < len(code):
        op = code[pc]
        name = SPEC.get(op, (f"UNDEFINED_{op:02x}", None, None))[0]
        if 0x60 <= op <= 0x7F:
            n = op - 0x5F
            raw = code[pc + 1:pc + 1 + n]
            raw = raw + b"\x00" * (n - len(raw))
            ins[pc] = (name, int.from_bytes(raw, "big"), pc + 1 + n)
        else:
            ins[pc] = (name, None, pc + 1)
            if op == 0x5B:
                jds.add(pc)
        pc = ins[pc][2]
    return ins, jds


def explore(code: bytes, cap: int = 200000):
    """Returns (edges, info): edges = {(jump_pc, target_pc)}; info has the
    state count and the reasons the reference may be incomplete."""
    ins, jds = decode(code)
    edges, seen = set(), set()
    info = {"states": 0, "capped": False, "top_target": False, "undefined_opcode": False}
    q = deque([(0, ())])
    while q:
        if info["states"] >= cap:
            info["capped"] = True
            break
        pc, stk = q.popleft()
        if (pc, stk) in seen:
            continue
        seen.add((pc, stk))
        info["states"] += 1
        s = list(stk)
        while pc in ins:
            name, imm, nxt = ins[pc]
            if name.startswith("UNDEFINED"):
                info["undefined_opcode"] = True
                break
            _, n_in, n_out = SPEC[code[pc]]
            if len(s) < n_in:
                break                                   # underflow: exceptional halt
            if name in HALTS:
                break
            if name == "JUMP" or name == "JUMPI":
                t = s.pop()
                if name == "JUMPI":
                    s.pop()
                    q.append((nxt, tuple(s)))
                if t is U:
                    info["top_target"] = True
                elif t in jds:
                    edges.add((pc, t))
                    q.append((t, tuple(s)))
                break                                   # non-JUMPDEST constant: halt
            if imm is not None:
                s.append(imm)
            elif name == "PUSH0":
                s.append(0)
            elif name == "PC":
                s.append(pc)
            elif name.startswith("DUP"):
                s.append(s[-n_in])
            elif name.startswith("SWAP"):
                s[-1], s[-n_in] = s[-n_in], s[-1]
            else:
                args = [s.pop() for _ in range(n_in)]
                if n_out:
                    r = None if any(x is U for x in args) else compute(name, args)
                    s.append(U if r is None else r)
            if len(s) > STACK_LIMIT:
                break                                   # overflow: exceptional halt
            pc = nxt
    return edges, info


def resolver_edges(cfg) -> set:
    """(jump pc, target pc) pairs from a resolver's CFG."""
    start = {b.id: b.start_pc for b in cfg.blocks}
    last = {b.id: b.instrs[-1].pc for b in cfg.blocks}
    return {(last[e.src], start[e.dst]) for e in cfg.edges if e.kind in ("jump", "cond_true")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", action="append", required=True, help="name=folder")
    ap.add_argument("--cap", type=int, default=200000, help="max explored states per contract")
    ap.add_argument("--resolvers", default=",".join(RESOLVERS), help="comma-separated: backward, stack, stackset")
    ap.add_argument("--no-strip", action="store_true", help="keep the solc metadata record")
    ap.add_argument("--out", default="results/reference")
    args = ap.parse_args()
    resolvers = [r.strip() for r in args.resolvers.split(",") if r.strip()]
    os.makedirs(args.out, exist_ok=True)
    rows = []
    for spec in args.corpus:
        name, folder = spec.split("=", 1)
        files = sorted(f for f in os.listdir(folder) if f.endswith((".hex", ".txt")))
        t0 = time.time()
        for f in files:
            with open(os.path.join(folder, f), errors="replace") as fh:
                code = load_bytecode(fh.read())
            if not args.no_strip:
                code = strip_solc_metadata(code)
            ref, info = explore(code, cap=args.cap)
            usable = not (info["capped"] or info["top_target"] or info["undefined_opcode"])
            rec = {"corpus": name, "contract": f.rsplit(".", 1)[0], "usable": usable, **info,
                   "reference_edges": len(ref)}
            for r in resolvers:
                em = resolver_edges(build_cfg_from_hex(code.hex(), resolver=r))
                rec[f"{r}_emitted"] = len(em)
                rec[f"{r}_confirmed"] = len(em & ref)
                rec[f"{r}_missed"] = len(ref - em)
            rows.append(rec)
        done = sum(1 for r in rows if r["corpus"] == name and r["usable"])
        print(f"[{name}] reference usable for {done}/{len(files)} contracts ({time.time() - t0:.0f} s)", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(args.out, "ground_truth_contracts.csv"), index=False)
    summ = []
    for name, g in df.groupby("corpus", sort=False):
        u = g[g.usable]
        rec = {"corpus": name, "contracts": len(g), "usable": len(u),
               "excluded_cap": int(g.capped.sum()), "excluded_top_target": int((g.top_target & ~g.capped).sum()),
               "excluded_undefined_opcode": int((g.undefined_opcode & ~g.capped & ~g.top_target).sum()),
               "reference_edges": int(u.reference_edges.sum())}
        for r in resolvers:
            rec[f"{r}_emitted"] = int(u[f"{r}_emitted"].sum())
            rec[f"{r}_precision_%"] = round(100 * u[f"{r}_confirmed"].sum() / max(u[f"{r}_emitted"].sum(), 1), 1)
            rec[f"{r}_recall_%"] = round(100 * u[f"{r}_confirmed"].sum() / max(u.reference_edges.sum(), 1), 1)
            rec[f"{r}_contracts_with_missed_edge"] = int((u[f"{r}_missed"] > 0).sum())
        summ.append(rec)
    summary = pd.DataFrame(summ)
    summary.to_csv(os.path.join(args.out, "ground_truth.csv"), index=False)
    pd.set_option("display.width", 250)
    print(summary.T.to_string(header=False))
    print(f"wrote {args.out}/ground_truth.csv")


if __name__ == "__main__":
    main()
