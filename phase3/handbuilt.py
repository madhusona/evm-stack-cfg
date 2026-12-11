"""
The 30 hand-built EVM programs of PROTOCOL.md, Amendment 2 (A2.2).

Each program lists, by label:
  edges  the correct jump / cond_true edges (jump label -> target label), on
         the "structurally possible" definition of PROTOCOL.md section 7;
  sites  the kind of every JUMP / JUMPI:
           static          every target is a constant the code fixes
           data_dependent  the target comes from call data or storage
           invalid         the only target is a constant that is not a JUMPDEST
           unreachable     no execution reaches the jump
  inputs call data (hex) to execute in the EVM when checking the
         specification; an empty string is a call without data
  tail   bytes appended after the assembled code (metadata record)

Every program starts with solc's preamble PUSH1 0x80 PUSH1 0x40 MSTORE and
ends its code with solc's INVALID (0xfe) epilogue, before any metadata.
Neither changes control flow; without them EtherSolve rejects the input
("not a valid Solidity contract") or fails with a NullPointerException. Call data may name a label as "@label": the label's
address as one 32-byte word.

Scoring (phase3/evaluate.py): edge precision and recall over `static`
sites; for the other kinds, whether the tool's report is consistent
(data_dependent: not claimed resolved without edges to every target it can
take; invalid and unreachable: no edge).

    python -m phase3.handbuilt --out phase3_results/handbuilt     # writes <id>.hex + spec.json
"""
import argparse
import json
import os

from .assemble import assemble


def caller(i, ret, fn):
    return [f"PUSH1 @{ret}", f"PUSH1 @{fn}", f"c{i}:", "JUMP", f"{ret}:", "JUMPDEST"]


def shared_helper(n):
    asm = []
    for i in range(n):
        asm += caller(i, f"r{i}", "h")
    asm += ["STOP", "h:", "JUMPDEST", "jr:", "JUMP"]
    edges = [(f"c{i}", "h") for i in range(n)] + [("jr", f"r{i}") for i in range(n)]
    sites = {**{f"c{i}": "static" for i in range(n)}, "jr": "static"}
    return asm, edges, sites


SOLC04_RECORD = "a165627a7a72305820" + "56" * 32 + "0029"   # bzzr0 record whose hash bytes are all 0x56 (JUMP)

PROGRAMS = []


def P(pid, title, asm, edges, sites, inputs=("",), tail=""):
    PROGRAMS.append(dict(id=pid, title=title, asm=asm, edges=edges, sites=sites, inputs=list(inputs), tail=tail))


P("p01", "target pushed in the jump's block",
  ["PUSH1 @t", "j:", "JUMP", "INVALID", "t:", "JUMPDEST", "STOP"],
  [("j", "t")], {"j": "static"})
P("p02", "dispatcher JUMPI on the function selector",
  ["PUSH1 0x00", "CALLDATALOAD", "PUSH1 0xe0", "SHR",
   "DUP1", "PUSH4 0x11111111", "EQ", "PUSH1 @f1", "j1:", "JUMPI",
   "DUP1", "PUSH4 0x22222222", "EQ", "PUSH1 @f2", "j2:", "JUMPI",
   "STOP", "f1:", "JUMPDEST", "STOP", "f2:", "JUMPDEST", "STOP"],
  [("j1", "f1"), ("j2", "f2")], {"j1": "static", "j2": "static"},
  inputs=("11111111", "22222222", "33333333", ""))
P("p03", "single internal call and return",
  ["PUSH1 @ret", "PUSH1 @fn", "jc:", "JUMP", "ret:", "JUMPDEST", "STOP", "fn:", "JUMPDEST", "jr:", "JUMP"],
  [("jc", "fn"), ("jr", "ret")], {"jc": "static", "jr": "static"})
P("p04", "return address pushed in a block that falls through into the call block",
  ["PUSH1 @ret", "PUSH1 0x01", "b:", "JUMPDEST", "POP", "PUSH1 @fn", "jc:", "JUMP",
   "ret:", "JUMPDEST", "STOP", "fn:", "JUMPDEST", "jr:", "JUMP"],
  [("jc", "fn"), ("jr", "ret")], {"jc": "static", "jr": "static"})
P("p05", "nested calls, depth 2",
  ["PUSH1 @r1", "PUSH1 @f", "j0:", "JUMP", "r1:", "JUMPDEST", "STOP",
   "f:", "JUMPDEST", "PUSH1 @r2", "PUSH1 @g", "j1:", "JUMP", "r2:", "JUMPDEST", "jf:", "JUMP",
   "g:", "JUMPDEST", "jg:", "JUMP"],
  [("j0", "f"), ("j1", "g"), ("jg", "r2"), ("jf", "r1")],
  {"j0": "static", "j1": "static", "jg": "static", "jf": "static"})
P("p06", "nested calls, depth 3",
  ["PUSH1 @r1", "PUSH1 @f", "j0:", "JUMP", "r1:", "JUMPDEST", "STOP",
   "f:", "JUMPDEST", "PUSH1 @r2", "PUSH1 @g", "j1:", "JUMP", "r2:", "JUMPDEST", "jf:", "JUMP",
   "g:", "JUMPDEST", "PUSH1 @r3", "PUSH1 @h", "j2:", "JUMP", "r3:", "JUMPDEST", "jg:", "JUMP",
   "h:", "JUMPDEST", "jh:", "JUMP"],
  [("j0", "f"), ("j1", "g"), ("j2", "h"), ("jh", "r3"), ("jg", "r2"), ("jf", "r1")],
  {k: "static" for k in ("j0", "j1", "j2", "jh", "jg", "jf")})
for _pid, _n in (("p07", 2), ("p08", 3), ("p09", 4)):
    _a, _e, _s = shared_helper(_n)
    P(_pid, f"helper shared by {_n} callers at the same stack height", _a, _e, _s)
P("p10", "helper called at stack heights 0 and 1",
  ["PUSH1 @r0", "PUSH1 @h", "c0:", "JUMP", "r0:", "JUMPDEST",
   "PUSH1 0x77", "PUSH1 @r1", "PUSH1 @h", "c1:", "JUMP", "r1:", "JUMPDEST", "POP", "STOP",
   "h:", "JUMPDEST", "jr:", "JUMP"],
  [("c0", "h"), ("c1", "h"), ("jr", "r0"), ("jr", "r1")], {"c0": "static", "c1": "static", "jr": "static"})
P("p11", "helper called at stack heights 0, 1 and 2",
  ["PUSH1 @r0", "PUSH1 @h", "c0:", "JUMP", "r0:", "JUMPDEST",
   "PUSH1 0x77", "PUSH1 @r1", "PUSH1 @h", "c1:", "JUMP", "r1:", "JUMPDEST",
   "PUSH1 0x78", "PUSH1 @r2", "PUSH1 @h", "c2:", "JUMP", "r2:", "JUMPDEST", "POP", "POP", "STOP",
   "h:", "JUMPDEST", "jr:", "JUMP"],
  [("c0", "h"), ("c1", "h"), ("c2", "h"), ("jr", "r0"), ("jr", "r1"), ("jr", "r2")],
  {"c0": "static", "c1": "static", "c2": "static", "jr": "static"})
_a, _e, _s = shared_helper(17)
P("p12", "helper shared by 17 callers (above the StackSet bound k = 16)", _a, _e, _s)
P("p13", "loop with a counter",
  ["PUSH1 0x03", "loop:", "JUMPDEST", "PUSH1 0x01", "SWAP1", "SUB", "DUP1", "PUSH1 @loop", "jl:", "JUMPI",
   "POP", "STOP"],
  [("jl", "loop")], {"jl": "static"})
P("p14", "loop inside a called routine, with the return address below the counter",
  ["PUSH1 @ret", "PUSH1 @fn", "jc:", "JUMP", "ret:", "JUMPDEST", "STOP",
   "fn:", "JUMPDEST", "PUSH1 0x03", "loop:", "JUMPDEST", "PUSH1 0x01", "SWAP1", "SUB", "DUP1",
   "PUSH1 @loop", "jl:", "JUMPI", "POP", "jr:", "JUMP"],
  [("jc", "fn"), ("jl", "loop"), ("jr", "ret")], {"jc": "static", "jl": "static", "jr": "static"})
P("p15", "continuation address pushed before a loop",
  ["PUSH1 @cont", "PUSH1 0x03", "loop:", "JUMPDEST", "PUSH1 0x01", "SWAP1", "SUB", "DUP1",
   "PUSH1 @loop", "jl:", "JUMPI", "POP", "jx:", "JUMP", "cont:", "JUMPDEST", "STOP"],
  [("jl", "loop"), ("jx", "cont")], {"jl": "static", "jx": "static"})
P("p16", "return address copied by DUP16",
  ["PUSH1 @ret"] + ["PUSH1 0x00"] * 15 + ["DUP16", "j:", "JUMP", "ret:", "JUMPDEST", "STOP"],
  [("j", "ret")], {"j": "static"})
P("p17", "return address brought to the top by SWAP16",
  ["PUSH1 @ret"] + ["PUSH1 0x00"] * 16 + ["SWAP16", "j:", "JUMP", "ret:", "JUMPDEST", "STOP"],
  [("j", "ret")], {"j": "static"})
P("p18", "target computed by ADD of constants",
  ["PUSH1 @t-2", "PUSH1 0x02", "ADD", "j:", "JUMP", "INVALID", "t:", "JUMPDEST", "STOP"],
  [("j", "t")], {"j": "static"})
P("p19", "target computed by AND with a mask",
  ["PUSH2 @t+0xab00", "PUSH1 0xff", "AND", "j:", "JUMP", "INVALID", "t:", "JUMPDEST", "STOP"],
  [("j", "t")], {"j": "static"})
P("p20", "target read from call data",
  ["PUSH1 0x00", "CALLDATALOAD", "j:", "JUMP", "t1:", "JUMPDEST", "STOP", "t2:", "JUMPDEST", "STOP"],
  [], {"j": "data_dependent"},
  inputs=("@t1", "@t2"))
P("p21", "target read from storage",
  ["PUSH1 0x00", "SLOAD", "j:", "JUMP", "t:", "JUMPDEST", "STOP"],
  [], {"j": "data_dependent"})
P("p22", "JUMPI whose condition is the constant 0",
  ["PUSH1 0x00", "PUSH1 @t", "j:", "JUMPI", "STOP", "t:", "JUMPDEST", "STOP"],
  [("j", "t")], {"j": "static"})
P("p23", "constant target that is not a JUMPDEST",
  ["PUSH1 @x", "j:", "JUMP", "x:", "STOP"],
  [], {"j": "invalid"})
P("p24", "target inside PUSH data",
  ["PUSH1 @d", "j:", "JUMP", "RAW 61", "d:", "RAW 5b 00", "STOP"],
  [], {"j": "invalid"})
P("p25", "stack underflow before the jump",
  ["PUSH1 @t", "SWAP1", "j:", "JUMP", "t:", "JUMPDEST", "STOP"],
  [], {"j": "unreachable"})
P("p26", "loop that grows the stack until it overflows",
  ["loop:", "JUMPDEST", "PUSH1 0x00", "PUSH1 @loop", "jl:", "JUMP"],
  [("jl", "loop")], {"jl": "static"})
P("p27", "PUSH truncated by the end of the code",
  ["PUSH1 @t", "j:", "JUMP", "t:", "JUMPDEST", "STOP", "RAW 61 ff"],
  [("j", "t")], {"j": "static"})
P("p28", "solc metadata record whose hash bytes decode as JUMP",
  ["PUSH1 @t", "j:", "JUMP", "t:", "JUMPDEST", "STOP"],
  [("j", "t")], {"j": "static"}, tail=SOLC04_RECORD)
P("p29", "PUSH0 in the target computation (Shanghai)",
  ["PUSH1 @t", "PUSH0", "ADD", "j:", "JUMP", "INVALID", "t:", "JUMPDEST", "STOP"],
  [("j", "t")], {"j": "static"})
P("p30", "unreachable block ending in JUMP",
  ["STOP", "dead:", "JUMPDEST", "PUSH1 @t", "jd:", "JUMP", "t:", "JUMPDEST", "STOP"],
  [], {"jd": "unreachable"})

assert len(PROGRAMS) == 30


PREAMBLE = ["PUSH1 0x80", "PUSH1 0x40", "MSTORE"]


def build(prog):
    """Bytecode and the specification resolved to program counters."""
    code, lab = assemble(PREAMBLE + prog["asm"] + ["INVALID"])
    code = code + bytes.fromhex(prog["tail"])
    return code, {
        "id": prog["id"], "title": prog["title"],
        "edges": sorted([lab[a], lab[b]] for a, b in prog["edges"]),
        "sites": {str(lab[k]): v for k, v in prog["sites"].items()},
        "inputs": [lab[x[1:]].to_bytes(32, "big").hex() if x.startswith("@") else x for x in prog["inputs"]],
        "has_metadata": bool(prog["tail"]),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    specs = []
    for p in PROGRAMS:
        code, spec = build(p)
        with open(os.path.join(args.out, f"{p['id']}.hex"), "w") as fh:
            fh.write(code.hex() + "\n")
        specs.append(spec)
    json.dump(specs, open(os.path.join(args.out, "spec.json"), "w"), indent=1)
    print(f"wrote {len(specs)} programs to {args.out}")


if __name__ == "__main__":
    main()
