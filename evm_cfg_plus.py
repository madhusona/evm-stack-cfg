# evm_cfg_plus.py
# EVM CFG Plus - single-file, fork-tolerant CFG builder.
#
# Two jump-target resolvers are available:
#   --resolver backward   heuristic backward scan with window L (default L=5)
#   --resolver stack      abstract stack interpretation, concrete-or-top
#                         domain, inter-block fixpoint
#   --resolver stackset   the same with bounded constant sets (k <= 16)
#
# Supports old opcodes + new ones: PUSH0 (0x5f), MCOPY (0x5e),
# TLOAD/TSTORE (0x5c/0x5d), BLOBHASH/BLOBBASEFEE (0x49/0x4a).
# Emits JSON and DOT; includes batch mode.
#
# v4 (2026-12): exact stack heights with one abstract state per entry height
# (no truncation, no cross-height joins); underflow, overflow, undefined
# opcodes and jumps to non-JUMPDEST constants are exceptional halts; jump
# sites are resolved / partially_resolved / unresolved / not_reached; the
# metadata record is stripped only if it parses as well-formed CBOR;
# truncated PUSH operands are zero-padded; 0x-prefixed input is accepted.
#
# v2 (2026-10): adds CLZ (0x1e, Fusaka / EIP-7939); LOG0-LOG4 get their real
# stack effects; an opcode with unknown stack effect turns every abstract
# stack slot into TOP (sound). CFGs of the 273 Messi-Q runtime contracts
# are unchanged by v2.

import os
import re
import json
import argparse
from dataclasses import dataclass, field
from collections import deque
from itertools import product as _product
from typing import List, Optional, Dict, Set, Tuple, Any

# ==============================================================
# Opcode registry (old + new)
# ==============================================================
@dataclass(frozen=True)
class OpInfo:
    name: str
    pops: Optional[int]
    pushes: Optional[int]
    is_terminator: bool = False
    is_jumpdest: bool = False

BASE_OPCODES: Dict[int, OpInfo] = {
    0x00: OpInfo("STOP", 0, 0, is_terminator=True),
    0x01: OpInfo("ADD", 2, 1), 0x02: OpInfo("MUL", 2, 1),
    0x03: OpInfo("SUB", 2, 1), 0x04: OpInfo("DIV", 2, 1),
    0x05: OpInfo("SDIV", 2, 1), 0x06: OpInfo("MOD", 2, 1),
    0x07: OpInfo("SMOD", 2, 1), 0x08: OpInfo("ADDMOD", 3, 1),
    0x09: OpInfo("MULMOD", 3, 1), 0x0a: OpInfo("EXP", 2, 1),
    0x0b: OpInfo("SIGNEXTEND", 2, 1),

    0x10: OpInfo("LT", 2, 1), 0x11: OpInfo("GT", 2, 1),
    0x12: OpInfo("SLT", 2, 1), 0x13: OpInfo("SGT", 2, 1),
    0x14: OpInfo("EQ", 2, 1), 0x15: OpInfo("ISZERO", 1, 1),
    0x16: OpInfo("AND", 2, 1), 0x17: OpInfo("OR", 2, 1),
    0x18: OpInfo("XOR", 2, 1), 0x19: OpInfo("NOT", 1, 1),
    0x1a: OpInfo("BYTE", 2, 1), 0x1b: OpInfo("SHL", 2, 1),
    0x1c: OpInfo("SHR", 2, 1), 0x1d: OpInfo("SAR", 2, 1),
    0x1e: OpInfo("CLZ", 1, 1),                # Fusaka, EIP-7939

    0x20: OpInfo("KECCAK256", 2, 1),

    0x30: OpInfo("ADDRESS", 0, 1), 0x31: OpInfo("BALANCE", 1, 1),
    0x32: OpInfo("ORIGIN", 0, 1), 0x33: OpInfo("CALLER", 0, 1),
    0x34: OpInfo("CALLVALUE", 0, 1), 0x35: OpInfo("CALLDATALOAD", 1, 1),
    0x36: OpInfo("CALLDATASIZE", 0, 1), 0x37: OpInfo("CALLDATACOPY", 3, 0),
    0x38: OpInfo("CODESIZE", 0, 1), 0x39: OpInfo("CODECOPY", 3, 0),
    0x3a: OpInfo("GASPRICE", 0, 1), 0x3b: OpInfo("EXTCODESIZE", 1, 1),
    0x3c: OpInfo("EXTCODECOPY", 4, 0), 0x3d: OpInfo("RETURNDATASIZE", 0, 1),
    0x3e: OpInfo("RETURNDATACOPY", 3, 0), 0x3f: OpInfo("EXTCODEHASH", 1, 1),

    0x40: OpInfo("BLOCKHASH", 1, 1), 0x41: OpInfo("COINBASE", 0, 1),
    0x42: OpInfo("TIMESTAMP", 0, 1), 0x43: OpInfo("NUMBER", 0, 1),
    0x44: OpInfo("DIFFICULTY", 0, 1), 0x45: OpInfo("GASLIMIT", 0, 1),
    0x46: OpInfo("CHAINID", 0, 1), 0x47: OpInfo("SELFBALANCE", 0, 1),
    0x48: OpInfo("BASEFEE", 0, 1),

    0x49: OpInfo("BLOBHASH", 1, 1),
    0x4a: OpInfo("BLOBBASEFEE", 0, 1),

    0x50: OpInfo("POP", 1, 0), 0x51: OpInfo("MLOAD", 1, 1),
    0x52: OpInfo("MSTORE", 2, 0), 0x53: OpInfo("MSTORE8", 2, 0),
    0x54: OpInfo("SLOAD", 1, 1), 0x55: OpInfo("SSTORE", 2, 0),
    0x56: OpInfo("JUMP", 1, 0), 0x57: OpInfo("JUMPI", 2, 0),
    0x58: OpInfo("PC", 0, 1), 0x59: OpInfo("MSIZE", 0, 1),
    0x5a: OpInfo("GAS", 0, 1), 0x5b: OpInfo("JUMPDEST", 0, 0, is_jumpdest=True),

    0x5c: OpInfo("TLOAD", 1, 1),
    0x5d: OpInfo("TSTORE", 2, 0),
    0x5e: OpInfo("MCOPY", 3, 0),
    0x5f: OpInfo("PUSH0", 0, 1),

    0xf0: OpInfo("CREATE", 3, 1), 0xf1: OpInfo("CALL", 7, 1),
    0xf2: OpInfo("CALLCODE", 7, 1), 0xf3: OpInfo("RETURN", 2, 0, is_terminator=True),
    0xf4: OpInfo("DELEGATECALL", 6, 1), 0xf5: OpInfo("CREATE2", 4, 1),
    0xfa: OpInfo("STATICCALL", 6, 1), 0xfd: OpInfo("REVERT", 2, 0, is_terminator=True),
    0xfe: OpInfo("INVALID", None, None, is_terminator=True),
    0xff: OpInfo("SELFDESTRUCT", 1, 0, is_terminator=True),
}

def build_opcode_table() -> Dict[int, OpInfo]:
    tbl = dict(BASE_OPCODES)
    for i in range(0x60, 0x80):              # PUSH1..PUSH32
        tbl[i] = OpInfo(f"PUSH{i - 0x5f}", 0, 1)
    for i in range(0x80, 0x90):              # DUP1..DUP16
        tbl[i] = OpInfo(f"DUP{i - 0x7f}", None, None)
    for i in range(0x90, 0xa0):              # SWAP1..SWAP16
        tbl[i] = OpInfo(f"SWAP{i - 0x8f}", None, None)
    for i in range(0xa0, 0xa5):              # LOG0..LOG4 pop offset, size + n topics
        tbl[i] = OpInfo(f"LOG{i - 0xa0}", 2 + (i - 0xa0), 0)
    return tbl

OPCODES = build_opcode_table()

def get_opinfo(op: int) -> OpInfo:
    return OPCODES.get(op, OpInfo(f"UNKNOWN_0x{op:02x}", None, None))


# ==============================================================
# Disassembler
# ==============================================================
HEX_RE       = re.compile(r'^(0[xX])?[0-9a-fA-F]+$')
HEX_TOKEN    = re.compile(r'[0-9a-fA-F]+')
BINARY_BLOCK = re.compile(
    r'(?is)(?:^|\n)\s*(?:Binary|Runtime|Bytecode)\s*:\s*([0-9a-fA-F\r\n\s]+)'
)

@dataclass
class Instr:
    pc: int
    opcode: int
    name: str
    imm: bytes
    pops: Optional[int]
    pushes: Optional[int]


def load_bytecode(text_or_hex: str, min_bytes: int = 20) -> bytes:
    t = text_or_hex.strip()

    s = t.replace("\n", "").replace("\r", "").replace(" ", "")
    if HEX_RE.fullmatch(s):
        if s[:2] in ("0x", "0X"):
            s = s[2:]
        if len(s) % 2:
            s = "0" + s
        return bytes.fromhex(s)

    m = BINARY_BLOCK.search(t)
    if m:
        seq = re.sub(r'\s+', '', m.group(1))
        if len(seq) >= min_bytes * 2:
            if len(seq) % 2:
                seq = "0" + seq
            return bytes.fromhex(seq)

    tokens = HEX_TOKEN.findall(t)
    long_tokens = [tok for tok in tokens if len(tok) >= min_bytes * 2]
    if long_tokens:
        seq = max(long_tokens, key=len)
        if len(seq) % 2:
            seq = "0" + seq
        return bytes.fromhex(seq)

    joined = ''.join(tokens)
    if len(joined) >= min_bytes * 2:
        if len(joined) % 2:
            joined = "0" + joined
        return bytes.fromhex(joined)

    raise ValueError("Could not find hex bytecode in input")


def disassemble(bytecode: bytes) -> List[Instr]:
    out: List[Instr] = []
    i = 0
    n = len(bytecode)
    while i < n:
        pc = i
        op = bytecode[i]
        i += 1
        if op == 0x5f:                        # PUSH0
            imm = b""
        elif 0x60 <= op <= 0x7f:              # PUSH1..PUSH32
            imm_len = op - 0x5f
            imm = bytecode[i:i + imm_len]
            if len(imm) < imm_len:
                # A PUSH cut off by the end of the code reads zero bytes past
                # the end (Yellow Paper, Appendix H): 61 ff pushes 0xff00.
                imm = imm + bytes(imm_len - len(imm))
            i += imm_len
        else:
            imm = b""
        info = get_opinfo(op)
        out.append(Instr(pc=pc, opcode=op, name=info.name, imm=imm,
                         pops=info.pops, pushes=info.pushes))
    return out


# ==============================================================
# CFG types
# ==============================================================
@dataclass
class Block:
    id: int
    start_pc: int
    end_pc: int
    instrs: List[Instr] = field(default_factory=list)

@dataclass
class Edge:
    src: int
    dst: Optional[int]
    kind: str   # fallthrough | jump | cond_true | cond_false | terminal | unresolved

@dataclass
class CFG:
    blocks: List[Block]
    edges: List[Edge]
    unresolved_jumps: List[int]
    warnings: List[str]
    jump_sites: List[Any] = field(default_factory=list)
    analysis: Dict[str, Any] = field(default_factory=dict)


def is_terminator(op: int) -> bool:
    return get_opinfo(op).is_terminator

def is_jumpdest(op: int) -> bool:
    return get_opinfo(op).is_jumpdest


def _find_block_boundaries(instrs: List[Instr]) -> List[int]:
    if not instrs:
        return []
    boundaries: Set[int] = set([instrs[0].pc])
    for idx, ins in enumerate(instrs):
        if is_jumpdest(ins.opcode):
            boundaries.add(ins.pc)
        if is_terminator(ins.opcode) or ins.name in ("JUMP", "JUMPI"):
            if idx + 1 < len(instrs):
                boundaries.add(instrs[idx + 1].pc)
    return sorted(boundaries)


def _split_blocks(instrs: List[Instr], boundaries: List[int]) -> List[Block]:
    blocks: List[Block] = []
    pc_to_idx = {ins.pc: i for i, ins in enumerate(instrs)}
    for i, start_pc in enumerate(boundaries):
        start_idx = pc_to_idx[start_pc]
        if i + 1 < len(boundaries):
            end_idx = pc_to_idx[boundaries[i + 1]] - 1
        else:
            end_idx = len(instrs) - 1
        blocks.append(Block(
            id=i,
            start_pc=instrs[start_idx].pc,
            end_pc=instrs[end_idx].pc,
            instrs=instrs[start_idx:end_idx + 1]
        ))
    return blocks


# ==============================================================
# Resolver 1 - heuristic backward scan with window L
# ==============================================================
def _resolve_jump_target_backward(block: Block, L: int = 5) -> Optional[int]:
    """
    Heuristic: scan back at most L instructions from the terminator
    looking for the nearest PUSH* whose immediate is the jump target.
    """
    if not block.instrs or len(block.instrs) < 2:
        return None
    start = max(0, len(block.instrs) - 1 - L)
    window = block.instrs[start:-1]
    for ins in reversed(window):
        if ins.name.startswith("PUSH"):
            if ins.imm is None:
                return None
            try:
                return int.from_bytes(ins.imm, "big") if ins.imm else 0
            except Exception:
                return None
        if ins.name in ("CALL", "DELEGATECALL", "STATICCALL",
                        "CREATE", "CREATE2"):
            break
    return None


def _build_cfg_backward(instrs: List[Instr], blocks: List[Block],
                        jumpdest_blocks: Dict[int, int],
                        L: int) -> Tuple[List[Edge], List[int]]:
    edges: List[Edge] = []
    unresolved: List[int] = []
    next_block_id = {
        blocks[i].id: (blocks[i + 1].id if i + 1 < len(blocks) else None)
        for i in range(len(blocks))
    }
    for b in blocks:
        last = b.instrs[-1]
        if last.name == "JUMP":
            tgt = _resolve_jump_target_backward(b, L=L)
            if tgt is not None and tgt in jumpdest_blocks:
                edges.append(Edge(src=b.id, dst=jumpdest_blocks[tgt], kind="jump"))
            else:
                edges.append(Edge(src=b.id, dst=None, kind="unresolved"))
                unresolved.append(last.pc)
        elif last.name == "JUMPI":
            tgt = _resolve_jump_target_backward(b, L=L)
            if tgt is not None and tgt in jumpdest_blocks:
                edges.append(Edge(src=b.id, dst=jumpdest_blocks[tgt], kind="cond_true"))
            else:
                edges.append(Edge(src=b.id, dst=None, kind="unresolved"))
                unresolved.append(last.pc)
            nb = next_block_id.get(b.id)
            if nb is not None:
                edges.append(Edge(src=b.id, dst=nb, kind="cond_false"))
        elif is_terminator(last.opcode):
            edges.append(Edge(src=b.id, dst=None, kind="terminal"))
        else:
            nb = next_block_id.get(b.id)
            if nb is not None:
                edges.append(Edge(src=b.id, dst=nb, kind="fallthrough"))
    return edges, unresolved


# ==============================================================
# Resolvers 2 and 3 - abstract stack interpretation with exact stack
# heights and inter-block worklist fixpoint (v4, 2026-12)
# ==============================================================
#
# One engine, two value domains:
#   stack     concrete-or-top: a slot is one constant or TOP (unknown)
#   stackset  bounded constant sets: a slot is a set of <= k constants or TOP
# (A third domain, with the PUSH that produced each constant, is used by
#  analysis/check_resolution.py for the return-address provenance check.)
#
# Semantics, all following the EVM:
#   * The stack height is tracked exactly from the empty stack at pc 0.
#     Each block keeps one abstract stack PER ENTRY HEIGHT; only stacks of
#     equal height are joined (slot by slot). Nothing is ever truncated.
#   * Stack underflow (POP/DUP/SWAP/any pop on too few items) and overflow
#     (> 1024 items) are exceptional halts: the path ends, no successor.
#   * An opcode undefined in the table is an exceptional halt, and the
#     contract is flagged, since a later fork may define it.
#   * A jump to a constant that is not a JUMPDEST is an exceptional halt.
#   * JUMPI keeps both successors (a structural CFG); jumps whose condition
#     is a constant are counted separately.
#
# Jump sites end in one of four states:
#   resolved            reached; every reaching state gives known targets
#   partially_resolved  reached; some known targets, but some state gives TOP
#   unresolved          reached; only TOP targets
#   not_reached         the analysis never reached the jump (dead code, or a
#                       path cut off behind a TOP target)
# A TOP target stops propagation along that path, so whenever a site is
# partially resolved or unresolved, or a cap is hit, the CFG is flagged
# "possibly_incomplete": blocks behind that jump may be missing edges.
# ==============================================================

class _Top:
    __slots__ = ()

    def __repr__(self):
        return "TOP"

    def __reduce__(self):
        return (_get_top, ())


def _get_top():
    return TOP


TOP = _Top()

EVM_STACK_LIMIT = 1024          # EVM maximum stack height
MAX_FIXPOINT_ITERS = 200        # per (block, height) state, times #blocks
MAX_HEIGHTS_PER_BLOCK = 32      # distinct entry heights kept per block
SET_K = 16                      # default set bound for the stackset domain


def _is_const(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _eval_constant_op(name: str, operands: List[int]) -> Any:
    """
    Constant-fold pure arithmetic / bitwise opcodes when all operands
    are concrete. operands[0] is the top of stack (popped first).
    Covers all pure opcodes that the EVM defines with known stack effects.
    """
    MASK = (1 << 256) - 1
    SIGN_BIT = 1 << 255
    try:
        if name == "ADD":    return (operands[0] + operands[1]) & MASK
        if name == "SUB":    return (operands[0] - operands[1]) & MASK
        if name == "MUL":    return (operands[0] * operands[1]) & MASK
        if name == "DIV":    return 0 if operands[1] == 0 else (operands[0] // operands[1])
        if name == "MOD":    return 0 if operands[1] == 0 else (operands[0] % operands[1])
        if name == "SDIV":
            if operands[1] == 0: return 0
            a = operands[0] if operands[0] < SIGN_BIT else operands[0] - (1 << 256)
            b = operands[1] if operands[1] < SIGN_BIT else operands[1] - (1 << 256)
            r = abs(a) // abs(b)
            if (a < 0) != (b < 0): r = -r
            return r & MASK
        if name == "SMOD":
            if operands[1] == 0: return 0
            a = operands[0] if operands[0] < SIGN_BIT else operands[0] - (1 << 256)
            b = operands[1] if operands[1] < SIGN_BIT else operands[1] - (1 << 256)
            r = abs(a) % abs(b)
            if a < 0: r = -r
            return r & MASK
        if name == "ADDMOD":
            return 0 if operands[2] == 0 else ((operands[0] + operands[1]) % operands[2])
        if name == "MULMOD":
            return 0 if operands[2] == 0 else ((operands[0] * operands[1]) % operands[2])
        if name == "EXP":
            return pow(operands[0], operands[1], 1 << 256)
        if name == "SIGNEXTEND":
            b = operands[0]
            x = operands[1]
            if b < 31:
                sign_bit = 1 << (b * 8 + 7)
                mask_val = sign_bit - 1
                if x & sign_bit:
                    return (x | (MASK - mask_val)) & MASK
                else:
                    return x & mask_val
            return x & MASK
        if name == "AND":    return operands[0] & operands[1]
        if name == "OR":     return operands[0] | operands[1]
        if name == "XOR":    return operands[0] ^ operands[1]
        if name == "NOT":    return (~operands[0]) & MASK
        if name == "BYTE":
            i, x = operands[0], operands[1]
            return 0 if i >= 32 else ((x >> (248 - i * 8)) & 0xFF)
        if name == "SHL":
            shift, val = operands[0], operands[1]
            return 0 if shift >= 256 else ((val << shift) & MASK)
        if name == "SHR":
            shift, val = operands[0], operands[1]
            return 0 if shift >= 256 else (val >> shift)
        if name == "SAR":
            shift, val = operands[0], operands[1]
            if shift >= 256:
                return MASK if val & SIGN_BIT else 0
            signed = val if val < SIGN_BIT else val - (1 << 256)
            return (signed >> shift) & MASK
        if name == "EQ":     return 1 if operands[0] == operands[1] else 0
        if name == "LT":     return 1 if operands[0] <  operands[1] else 0
        if name == "GT":     return 1 if operands[0] >  operands[1] else 0
        if name == "SLT":
            a = operands[0] if operands[0] < SIGN_BIT else operands[0] - (1 << 256)
            b = operands[1] if operands[1] < SIGN_BIT else operands[1] - (1 << 256)
            return 1 if a < b else 0
        if name == "SGT":
            a = operands[0] if operands[0] < SIGN_BIT else operands[0] - (1 << 256)
            b = operands[1] if operands[1] < SIGN_BIT else operands[1] - (1 << 256)
            return 1 if a > b else 0
        if name == "ISZERO": return 1 if operands[0] == 0 else 0
        if name == "CLZ":    return 256 - (operands[0] & MASK).bit_length()
    except Exception:
        return TOP
    return TOP


class ConstDomain:
    """Concrete-or-top: a value is an int or TOP."""
    name = "stack"

    def const(self, c: int, pc: int):
        return c

    def consts(self, v) -> Optional[Set[int]]:
        return None if v is TOP else {v}

    def join(self, a, b):
        return a if (a is not TOP and a == b) else TOP

    def fold(self, name: str, ops: List[Any], pc: int):
        if any(o is TOP for o in ops):
            return TOP
        r = _eval_constant_op(name, list(ops))
        return r if _is_const(r) else TOP


class SetDomain:
    """Bounded constant sets: a value is a frozenset of <= k ints, or TOP."""
    name = "stackset"

    def __init__(self, k: int = SET_K):
        self.k = k

    def const(self, c: int, pc: int):
        return frozenset((c,))

    def consts(self, v) -> Optional[Set[int]]:
        return None if v is TOP else set(v)

    def join(self, a, b):
        if a is TOP or b is TOP:
            return TOP
        u = a | b
        return u if len(u) <= self.k else TOP

    def fold(self, name: str, ops: List[Any], pc: int):
        if any(o is TOP for o in ops):
            return TOP
        combos = 1
        for o in ops:
            combos *= len(o)
        if combos > self.k:
            return TOP
        vals = set()
        for combo in _product(*ops):
            r = _eval_constant_op(name, list(combo))
            if not _is_const(r):
                return TOP
            vals.add(r)
        return frozenset(vals) if len(vals) <= self.k else TOP


class ProvenanceDomain(SetDomain):
    """Like SetDomain, but each constant carries the pc of the instruction
    that produced it: a value is a frozenset of (const, origin_pc) pairs."""
    name = "provenance"

    def const(self, c: int, pc: int):
        return frozenset(((c, pc),))

    def consts(self, v) -> Optional[Set[int]]:
        return None if v is TOP else {c for c, _ in v}

    def origins(self, v) -> Dict[int, Set[int]]:
        out: Dict[int, Set[int]] = {}
        if v is not TOP:
            for c, o in v:
                out.setdefault(c, set()).add(o)
        return out

    def fold(self, name: str, ops: List[Any], pc: int):
        if any(o is TOP for o in ops):
            return TOP
        plain = [frozenset(c for c, _ in o) for o in ops]
        r = SetDomain.fold(self, name, plain, pc)
        return TOP if r is TOP else frozenset((c, pc) for c in r)


@dataclass
class BlockOutcome:
    kind: str                       # jump | jumpi | fall | halt | exception
    stack: Tuple[Any, ...] = ()
    target: Any = None              # abstract value popped by JUMP/JUMPI
    cond: Any = None                # abstract condition popped by JUMPI
    reason: str = ""                # for exceptions


_TERMINATORS = ("STOP", "RETURN", "REVERT", "INVALID", "SELFDESTRUCT")


def simulate_block(block: Block, entry: Tuple[Any, ...], dom) -> BlockOutcome:
    """Run `block` on an exact-height abstract stack (top at the end)."""
    stk: List[Any] = list(entry)
    for ins in block.instrs:
        name = ins.name
        if name == "PUSH0":
            stk.append(dom.const(0, ins.pc))
        elif name.startswith("PUSH"):
            stk.append(dom.const(int.from_bytes(ins.imm, "big"), ins.pc))
        elif name.startswith("DUP"):
            n = int(name[3:])
            if len(stk) < n:
                return BlockOutcome("exception", reason="stack_underflow")
            stk.append(stk[-n])
        elif name.startswith("SWAP"):
            n = int(name[4:])
            if len(stk) < n + 1:
                return BlockOutcome("exception", reason="stack_underflow")
            stk[-1], stk[-(n + 1)] = stk[-(n + 1)], stk[-1]
        elif name == "JUMPDEST":
            continue
        elif name == "JUMP":
            if not stk:
                return BlockOutcome("exception", reason="stack_underflow")
            t = stk.pop()
            return BlockOutcome("jump", tuple(stk), target=t)
        elif name == "JUMPI":
            if len(stk) < 2:
                return BlockOutcome("exception", reason="stack_underflow")
            t = stk.pop()
            c = stk.pop()
            return BlockOutcome("jumpi", tuple(stk), target=t, cond=c)
        elif name == "PC":
            stk.append(dom.const(ins.pc, ins.pc))
        else:
            pops, pushes = ins.pops, ins.pushes
            if pops is None or pushes is None:
                if name == "INVALID":
                    return BlockOutcome("halt")
                return BlockOutcome("exception", reason="unknown_opcode")
            if len(stk) < pops:
                return BlockOutcome("exception", reason="stack_underflow")
            ops = [stk.pop() for _ in range(pops)]
            if name in _TERMINATORS:
                return BlockOutcome("halt")
            if pushes == 1:
                stk.append(dom.fold(name, ops, ins.pc))
            else:
                stk.extend([TOP] * pushes)
        if len(stk) > EVM_STACK_LIMIT:
            return BlockOutcome("exception", reason="stack_overflow")
    return BlockOutcome("fall", tuple(stk))


@dataclass
class JumpSite:
    pc: int
    op: str
    state: str                       # resolved | partially_resolved | unresolved | not_reached
    targets: List[int] = field(default_factory=list)          # valid JUMPDEST pcs
    invalid_targets: List[int] = field(default_factory=list)  # constants that are not JUMPDESTs
    constant_condition: Optional[str] = None                  # always_true | always_false (JUMPI)
    target_origins: Dict[int, List[int]] = field(default_factory=dict)  # provenance domain only


def run_abstract_interpretation(blocks: List[Block], jumpdest_blocks: Dict[int, int], dom):
    """Worklist fixpoint over (block, entry height) states.

    Returns (sites, info): sites maps the id of every block ending in
    JUMP/JUMPI to a JumpSite; info holds counts and flags."""
    n = len(blocks)
    by_id = {b.id: b for b in blocks}
    next_id = {blocks[i].id: (blocks[i + 1].id if i + 1 < n else None) for i in range(n)}
    entry: Dict[int, Dict[int, Tuple[Any, ...]]] = {b.id: {} for b in blocks}
    entry[blocks[0].id][0] = ()
    worklist: deque = deque([(blocks[0].id, 0)])
    in_wl = {(blocks[0].id, 0)}
    tgt_vals: Dict[int, Set[int]] = {b.id: set() for b in blocks}
    invalid: Dict[int, Set[int]] = {b.id: set() for b in blocks}
    top_seen: Dict[int, bool] = {b.id: False for b in blocks}
    reached_end: Dict[int, bool] = {b.id: False for b in blocks}
    conds: Dict[int, Set[str]] = {b.id: set() for b in blocks}
    origins: Dict[int, Dict[int, Set[int]]] = {b.id: {} for b in blocks}
    exceptions: Dict[str, int] = {}
    info = {"iterations": 0, "iteration_cap_hit": False, "height_cap_hit": False}
    cap = MAX_FIXPOINT_ITERS * max(n, 1)

    def propagate(s: int, stk: Tuple[Any, ...]):
        h = len(stk)
        states = entry[s]
        if h not in states:
            if len(states) >= MAX_HEIGHTS_PER_BLOCK:
                info["height_cap_hit"] = True
                return
            states[h] = stk
        else:
            old = states[h]
            j = tuple(dom.join(x, y) for x, y in zip(old, stk))
            if j == old:
                return
            states[h] = j
        if (s, h) not in in_wl:
            in_wl.add((s, h))
            worklist.append((s, h))

    while worklist:
        if info["iterations"] >= cap:
            info["iteration_cap_hit"] = True
            break
        info["iterations"] += 1
        bid, h = worklist.popleft()
        in_wl.discard((bid, h))
        out = simulate_block(by_id[bid], entry[bid][h], dom)
        if out.kind == "exception":
            exceptions[out.reason] = exceptions.get(out.reason, 0) + 1
            continue
        if out.kind == "halt":
            continue
        if out.kind == "fall":
            if next_id[bid] is not None:
                propagate(next_id[bid], out.stack)
            continue
        reached_end[bid] = True
        cs = dom.consts(out.target)
        if cs is None:
            top_seen[bid] = True
        else:
            if hasattr(dom, "origins"):
                for c, os_ in dom.origins(out.target).items():
                    origins[bid].setdefault(c, set()).update(os_)
            for t in cs:
                if t in jumpdest_blocks:
                    tgt_vals[bid].add(t)
                    propagate(jumpdest_blocks[t], out.stack)
                else:
                    invalid[bid].add(t)
        if out.kind == "jumpi":
            cc = dom.consts(out.cond)
            if cc is None:
                conds[bid].add("unknown")
            else:
                conds[bid].update("nonzero" if c else "zero" for c in cc)
            if next_id[bid] is not None:
                propagate(next_id[bid], out.stack)

    sites: Dict[int, JumpSite] = {}
    for b in blocks:
        last = b.instrs[-1]
        if last.name not in ("JUMP", "JUMPI"):
            continue
        bid = b.id
        if not reached_end[bid]:
            state = "not_reached"
        elif top_seen[bid]:
            state = "partially_resolved" if tgt_vals[bid] else "unresolved"
        else:
            state = "resolved"
        cc = None
        if last.name == "JUMPI" and reached_end[bid]:
            if conds[bid] == {"zero"}:
                cc = "always_false"
            elif conds[bid] == {"nonzero"}:
                cc = "always_true"
        sites[bid] = JumpSite(pc=last.pc, op=last.name, state=state,
                              targets=sorted(tgt_vals[bid]), invalid_targets=sorted(invalid[bid]),
                              constant_condition=cc,
                              target_origins={t: sorted(o) for t, o in origins[bid].items()})
    counts = {k: 0 for k in ("resolved", "partially_resolved", "unresolved", "not_reached")}
    for st in sites.values():
        counts[st.state] += 1
    info.update(
        domain=dom.name,
        site_states=counts,
        exceptions=exceptions,
        blocks_with_several_entry_heights=sum(1 for v in entry.values() if len(v) > 1),
        blocks_reached=sum(1 for v in entry.values() if v),
        constant_condition_jumpi=sum(1 for st in sites.values() if st.constant_condition),
        possibly_incomplete=bool(counts["partially_resolved"] or counts["unresolved"]
                                 or info["iteration_cap_hit"] or info["height_cap_hit"]
                                 or exceptions.get("unknown_opcode")),
    )
    return sites, info


def _build_cfg_abstract(blocks: List[Block], jumpdest_blocks: Dict[int, int], dom):
    """Edges from the abstract-interpretation result. Fall-through, cond_false
    and terminal edges are structural and emitted for every block; jump and
    cond_true edges only for targets the analysis found. A partially resolved
    or unresolved site also gets an `unresolved` marker edge."""
    n = len(blocks)
    if n == 0:
        return [], [], [], {}
    sites, info = run_abstract_interpretation(blocks, jumpdest_blocks, dom)
    next_id = {blocks[i].id: (blocks[i + 1].id if i + 1 < n else None) for i in range(n)}
    edges: List[Edge] = []
    unresolved: List[int] = []
    for b in blocks:
        last = b.instrs[-1]
        bid = b.id
        if last.name in ("JUMP", "JUMPI"):
            st = sites[bid]
            kind = "jump" if last.name == "JUMP" else "cond_true"
            for t in st.targets:
                edges.append(Edge(src=bid, dst=jumpdest_blocks[t], kind=kind))
            if st.state in ("partially_resolved", "unresolved"):
                edges.append(Edge(src=bid, dst=None, kind="unresolved"))
                unresolved.append(last.pc)
            if last.name == "JUMPI" and next_id[bid] is not None:
                edges.append(Edge(src=bid, dst=next_id[bid], kind="cond_false"))
        elif is_terminator(last.opcode):
            edges.append(Edge(src=bid, dst=None, kind="terminal"))
        elif next_id[bid] is not None:
            edges.append(Edge(src=bid, dst=next_id[bid], kind="fallthrough"))
    return edges, unresolved, [sites[k] for k in sorted(sites)], info


# Keys solc writes into the metadata map, and the value types it uses.
_METADATA_KEYS = {"ipfs": "bytes", "bzzr0": "bytes", "bzzr1": "bytes",
                  "solc": "bytes_or_text", "experimental": "bool"}


def _cbor_item(buf: bytes, i: int):
    """Decode one CBOR item of the small subset solc uses (unsigned int,
    byte string, text string, map, true/false). Returns (value, next index);
    raises ValueError on anything else or on truncation."""
    if i >= len(buf):
        raise ValueError("truncated")
    ib = buf[i]
    major, info = ib >> 5, ib & 0x1F
    i += 1
    if major == 7:
        if info == 20:
            return False, i
        if info == 21:
            return True, i
        raise ValueError("unsupported simple value")
    if info < 24:
        arg = info
    elif info in (24, 25, 26, 27):
        n = 1 << (info - 24)
        if i + n > len(buf):
            raise ValueError("truncated")
        arg = int.from_bytes(buf[i:i + n], "big")
        i += n
    else:
        raise ValueError("indefinite or reserved length")
    if major == 0:
        return arg, i
    if major in (2, 3):
        if i + arg > len(buf):
            raise ValueError("truncated")
        raw = buf[i:i + arg]
        return (raw if major == 2 else raw.decode("utf-8")), i + arg
    if major == 5:
        out = {}
        for _ in range(arg):
            k, i = _cbor_item(buf, i)
            v, i = _cbor_item(buf, i)
            if not isinstance(k, str) or k in out:
                raise ValueError("bad map key")
            out[k] = v
        return out, i
    raise ValueError("unsupported major type")


def parse_solc_metadata(code: bytes):
    """Return the decoded metadata map if `code` ends with a well-formed solc
    metadata record (CBOR map + 2-byte big-endian length), else None.

    The record must decode completely and exactly fill the declared length,
    every key must be one solc writes, and every value must have the expected
    type (ipfs 34 bytes, bzzr0/bzzr1 32 bytes, solc 3 bytes or text,
    experimental true/false)."""
    if len(code) < 3:
        return None
    n = int.from_bytes(code[-2:], "big")
    start = len(code) - 2 - n
    if n == 0 or start < 0:
        return None
    rec = code[start:len(code) - 2]
    try:
        obj, end = _cbor_item(rec, 0)
    except (ValueError, UnicodeDecodeError):
        return None
    if end != len(rec) or not isinstance(obj, dict) or not obj:
        return None
    for k, v in obj.items():
        kind = _METADATA_KEYS.get(k)
        if kind is None:
            return None
        if k == "ipfs" and not (isinstance(v, bytes) and len(v) == 34):
            return None
        if k in ("bzzr0", "bzzr1") and not (isinstance(v, bytes) and len(v) == 32):
            return None
        if k == "solc" and not ((isinstance(v, bytes) and len(v) == 3) or isinstance(v, str)):
            return None
        if k == "experimental" and not isinstance(v, bool):
            return None
    return obj


def strip_solc_metadata(code: bytes) -> bytes:
    """Remove the CBOR metadata record that solc appends to runtime code, but
    only when it parses as a complete, well-formed solc record
    (parse_solc_metadata). Code without such a record is returned unchanged.
    Without stripping, metadata bytes are disassembled as fake instructions."""
    if parse_solc_metadata(code) is None:
        return code
    n = int.from_bytes(code[-2:], "big")
    return code[:len(code) - 2 - n]


# ==============================================================
# Top-level CFG builder (resolver-agnostic)
# ==============================================================
def build_cfg_from_hex(text_or_hex: str,
                       resolver: str = "backward",
                       L: int = 5, strip_metadata: bool = False,
                       k: int = SET_K) -> CFG:
    """
    Args:
        text_or_hex:    bytecode hex (or text containing hex).
        resolver:       "backward" (default), "stack" (concrete-or-top, as
                        published) or "stackset" (bounded k-set domain).
        L:              lookback window for the backward-scan resolver.
        strip_metadata: remove solc's CBOR metadata tail first (recommended
                        for new work; off by default so published CFGs are
                        reproduced exactly).
        k:              set size bound for "stackset".
    """
    bc = load_bytecode(text_or_hex)
    if strip_metadata:
        bc = strip_solc_metadata(bc)
    instrs = disassemble(bc)
    if not instrs:
        return CFG(blocks=[], edges=[], unresolved_jumps=[],
                   warnings=["Empty bytecode"])

    boundaries = _find_block_boundaries(instrs)
    blocks = _split_blocks(instrs, boundaries)

    jumpdest_blocks: Dict[int, int] = {}
    for b in blocks:
        for ins in b.instrs:
            if ins.name == "JUMPDEST":
                jumpdest_blocks[ins.pc] = b.id

    warnings: List[str] = []
    sites: List[Any] = []
    info: Dict[str, Any] = {}
    if resolver in ("stack", "stackset"):
        dom = ConstDomain() if resolver == "stack" else SetDomain(k)
        edges, unresolved, sites, info = _build_cfg_abstract(blocks, jumpdest_blocks, dom)
        if info.get("iteration_cap_hit"):
            warnings.append(f"{resolver}: fixpoint iteration cap reached; CFG may be incomplete")
        if info.get("height_cap_hit"):
            warnings.append(f"{resolver}: more than {MAX_HEIGHTS_PER_BLOCK} entry heights at a block; CFG may be incomplete")
    else:
        edges, unresolved = _build_cfg_backward(instrs, blocks, jumpdest_blocks, L=L)
        unres = set(unresolved)
        start_of = {b.id: b.start_pc for b in blocks}
        tg: Dict[int, List[int]] = {}
        for e in edges:
            if e.kind in ("jump", "cond_true"):
                tg.setdefault(e.src, []).append(start_of[e.dst])
        for b in blocks:
            last = b.instrs[-1]
            if last.name in ("JUMP", "JUMPI"):
                sites.append(JumpSite(pc=last.pc, op=last.name,
                                      state="unresolved" if last.pc in unres else "resolved",
                                      targets=sorted(tg.get(b.id, []))))

    return CFG(blocks=blocks, edges=edges, unresolved_jumps=unresolved, warnings=warnings,
               jump_sites=sites, analysis=info)


# ==============================================================
# Emitters
# ==============================================================
def to_json(cfg: CFG, contract_name: str = "contract", fork: str = "auto",
            resolver: str = "backward", L: Optional[int] = None,
            k: Optional[int] = None) -> str:
    """
    Emit the CFG as JSON. The resolver type and (if applicable) L value
    are recorded for reproducibility / auditability.
    """
    if resolver == "stack":
        resolver_meta: Dict[str, Any] = {
            "type": "stack",
            "domain": "concrete_or_top",
            "interblock": True,
            "stack_heights": "exact, one state per entry height",
        }
    elif resolver == "stackset":
        resolver_meta = {"type": "stackset", "domain": "bounded_constant_set",
                         "k": k if k is not None else SET_K,
                         "stack_heights": "exact, one state per entry height"}
    else:
        resolver_meta = {"type": "backward_scan", "L": L}

    obj: Dict[str, Any] = {
        "contract": contract_name,
        "fork": fork,
        "resolver": resolver_meta,
        "blocks": [],
        "edges": [],
        "unresolved_jumps": cfg.unresolved_jumps,
        "jump_sites": [
            {"pc": js.pc, "op": js.op, "state": js.state, "targets": js.targets,
             "invalid_targets": js.invalid_targets,
             "constant_condition": js.constant_condition}
            for js in cfg.jump_sites
        ],
        "analysis": {k_: v for k_, v in cfg.analysis.items()},
        "metadata": {"parse_warnings": cfg.warnings},
    }
    for b in cfg.blocks:
        obj["blocks"].append({
            "id": b.id,
            "start_pc": b.start_pc,
            "end_pc": b.end_pc,
            "instrs": [
                {"pc": ins.pc, "op": ins.name, "opcode": ins.opcode,
                 "imm_hex": ins.imm.hex(), "pops": ins.pops, "pushes": ins.pushes}
                for ins in b.instrs
            ]
        })
    for e in cfg.edges:
        obj["edges"].append({"src": e.src, "dst": e.dst, "kind": e.kind})
    return json.dumps(obj, indent=2)


def to_dot(cfg: CFG, contract_name: str = "contract") -> str:
    lines: List[str] = []
    lines.append(f'digraph "{contract_name}" {{')
    for b in cfg.blocks:
        label_lines = [
            f"{ins.pc:04x}: {ins.name}" + (f" {ins.imm.hex()}" if ins.imm else "")
            for ins in b.instrs
        ]
        label = "\\l".join(label_lines) + "\\l"
        lines.append(f'  block_{b.id} [shape=box, label="{label}"];')
    for e in cfg.edges:
        if e.dst is None:
            continue
        lines.append(f'  block_{e.src} -> block_{e.dst} [label="{e.kind}"];')
    lines.append("}")
    return "\n".join(lines)


# ==============================================================
# CLI
# ==============================================================
_STRIP_METADATA = False


def _run_single(input_path_or_hex: str, name: str,
                json_out: Optional[str], dot_out: Optional[str],
                resolver: str, L: int, k: int = SET_K) -> None:
    try:
        with open(input_path_or_hex, "r", errors="replace") as f:
            data = f.read()
    except Exception:
        data = input_path_or_hex

    cfg = build_cfg_from_hex(data, resolver=resolver, L=L, strip_metadata=_STRIP_METADATA, k=k)

    L_for_json: Optional[int] = L if resolver == "backward" else None

    if not json_out and not dot_out:
        print(to_json(cfg, name, resolver=resolver, L=L_for_json, k=k))
        return

    if json_out:
        with open(json_out, "w") as f:
            f.write(to_json(cfg, name, resolver=resolver, L=L_for_json, k=k))
        print(f"Wrote JSON: {json_out}")
    if dot_out:
        with open(dot_out, "w") as f:
            f.write(to_dot(cfg, name))
        print(f"Wrote DOT: {dot_out}")


def _run_batch(in_dir: str, out_dir: str,
               emit_json: bool, emit_dot: bool,
               resolver: str, L: int, k: int = SET_K) -> None:
    os.makedirs(out_dir, exist_ok=True)
    exts = {".sol", ".hex", ".txt"}
    files = [f for f in sorted(os.listdir(in_dir))
             if any(f.lower().endswith(x) for x in exts)]
    if not files:
        print("No candidate files found.")
        return

    L_for_json: Optional[int] = L if resolver == "backward" else None

    n_ok, n_fail = 0, 0
    for fname in files:
        path = os.path.join(in_dir.rstrip('/'), fname)
        try:
            with open(path, "r", errors="replace") as f:
                data = f.read()
            cfg = build_cfg_from_hex(data, resolver=resolver, L=L, strip_metadata=_STRIP_METADATA, k=k)
            stem = fname.rsplit(".", 1)[0]
            if emit_json:
                with open(os.path.join(out_dir.rstrip('/'), f"{stem}.json"), "w") as f:
                    f.write(to_json(cfg, stem, resolver=resolver, L=L_for_json, k=k))
            if emit_dot:
                with open(os.path.join(out_dir.rstrip('/'), f"{stem}.dot"), "w") as f:
                    f.write(to_dot(cfg, stem))
            n_ok += 1
            print(f"[ok]   {fname}  (blocks={len(cfg.blocks)}, "
                  f"edges={len(cfg.edges)}, unresolved={len(cfg.unresolved_jumps)})")
        except Exception as e:
            n_fail += 1
            print(f"[fail] {fname} -> {e}")

    print(f"\nDone. ok={n_ok}, fail={n_fail}, "
          f"resolver={resolver}, L={L if resolver == 'backward' else 'n/a'}, "
          f"out_dir={out_dir}")


def main():
    ap = argparse.ArgumentParser(description="EVM CFG Plus (single-file)")
    ap.add_argument("input", nargs="?",
                    help="Hex string OR file path; omit if using --in-dir")
    ap.add_argument("--name", default="contract",
                    help="Contract name for outputs")
    ap.add_argument("--json-out", default=None, help="Write JSON to this path")
    ap.add_argument("--dot-out", default=None, help="Write DOT to this path")
    ap.add_argument("--in-dir", default=None,
                    help="Batch: input directory with .sol/.hex/.txt hex files")
    ap.add_argument("--out-dir", default=None,
                    help="Batch: output directory for results")
    ap.add_argument("--json", action="store_true", help="Batch: emit JSON")
    ap.add_argument("--dot", action="store_true", help="Batch: emit DOT")
    ap.add_argument("--L", type=int, default=5,
                    help="Lookback window for backward-scan resolver "
                         "(default: 5; ignored when --resolver=stack)")
    ap.add_argument("--resolver", choices=("backward", "stack", "stackset"),
                    default="backward",
                    help="Jump-target resolver: 'backward' (heuristic L-scan), "
                         "'stack' (concrete-or-top abstract stack) or 'stackset' "
                         "(bounded constant sets; recommended for Solidity >= 0.8). "
                         "Default: backward")
    ap.add_argument("--k", type=int, default=SET_K,
                    help=f"set bound for --resolver stackset (default {SET_K})")
    ap.add_argument("--strip-metadata", action="store_true",
                    help="remove solc's CBOR metadata tail before disassembly")
    args = ap.parse_args()
    global _STRIP_METADATA
    _STRIP_METADATA = args.strip_metadata

    if args.in_dir:
        if not args.out_dir:
            raise SystemExit("--out-dir is required for batch mode")
        _run_batch(args.in_dir, args.out_dir, args.json, args.dot,
                   resolver=args.resolver, L=args.L, k=args.k)
    else:
        if not args.input:
            raise SystemExit("Provide an input hex or path, or use --in-dir for batch")
        _run_single(args.input, args.name, args.json_out, args.dot_out,
                    resolver=args.resolver, L=args.L, k=args.k)


if __name__ == "__main__":
    main()