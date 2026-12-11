"""
CFG JSON (from evm_cfg_plus.py --json) -> node features and edges.

Feature schema (14 dims per basic block), as in the EVM-CFG-Plus papers:
  0..7   counts of instructions per opcode family, in this order:
         ARITH, MEM, STO, CTL, ENV, STACK, CALLS, LOGS
         (an opcode counts in the first family that lists it; opcodes in no
         family, e.g. KECCAK256 or RETURNDATASIZE, are not counted)
  8..13  presence flags for newer opcodes, alphabetical:
         BLOBBASEFEE, BLOBHASH, MCOPY, PUSH0, TLOAD, TSTORE
"""
import csv
import json
import os
from typing import Dict, List, Optional

import numpy as np

NEW_SPECIALS = {"PUSH0", "MCOPY", "TLOAD", "TSTORE", "BLOBHASH", "BLOBBASEFEE"}

CATEGORIES = {
    "ARITH": {"ADD", "MUL", "SUB", "DIV", "SDIV", "MOD", "SMOD", "ADDMOD", "MULMOD",
              "EXP", "SIGNEXTEND", "LT", "GT", "SLT", "SGT", "EQ", "ISZERO",
              "AND", "OR", "XOR", "NOT", "BYTE", "SHL", "SHR", "SAR"},
    "MEM":   {"MLOAD", "MSTORE", "MSTORE8", "MCOPY",
              "CODECOPY", "CALLDATACOPY", "RETURNDATACOPY"},
    "STO":   {"SLOAD", "SSTORE", "TLOAD", "TSTORE"},
    "CTL":   {"JUMP", "JUMPI", "JUMPDEST", "STOP", "RETURN",
              "REVERT", "INVALID", "SELFDESTRUCT"},
    "ENV":   {"ADDRESS", "BALANCE", "ORIGIN", "CALLER", "CALLVALUE",
              "CALLDATALOAD", "CALLDATASIZE", "CODESIZE",
              "GASPRICE", "EXTCODESIZE", "EXTCODECOPY", "EXTCODEHASH",
              "PC", "MSIZE", "GAS", "CHAINID", "BASEFEE",
              "BLOBHASH", "BLOBBASEFEE", "BLOCKHASH", "COINBASE",
              "TIMESTAMP", "NUMBER", "DIFFICULTY", "GASLIMIT", "SELFBALANCE"},
    "STACK": ({"POP"} | {f"PUSH{i}" for i in range(0, 33)}
              | {f"DUP{i}" for i in range(1, 17)} | {f"SWAP{i}" for i in range(1, 17)}),
    "CALLS": {"CALL", "CALLCODE", "DELEGATECALL", "STATICCALL", "CREATE", "CREATE2"},
    "LOGS":  {"LOG0", "LOG1", "LOG2", "LOG3", "LOG4"},
}
FAMILIES = list(CATEGORIES.keys())
MODERN = sorted(NEW_SPECIALS)
FEATURE_NAMES = FAMILIES + [f"has_{m}" for m in MODERN]

FAMILY_OF: Dict[str, int] = {}
for _i, _bag in reversed(list(enumerate(CATEGORIES.values()))):
    for _n in _bag:
        FAMILY_OF[_n] = _i  # reversed: the FIRST family listing an opcode wins


def block_features(instrs: List[dict]) -> List[float]:
    v = [0.0] * 14
    for ins in instrs:
        op = str(ins.get("op", "")).upper()
        if not op:
            continue
        f = FAMILY_OF.get(op)
        if f is not None:
            v[f] += 1.0
        if op in NEW_SPECIALS:
            v[8 + MODERN.index(op)] = 1.0
    return v


def load_cfg(path: str) -> dict:
    """One CFG JSON -> {'x': (n,14) float32, 'edges': (m,2) int64}.
    Blocks are ordered by id; edges without a destination (terminal,
    unresolved) are dropped; self loops and duplicate edges are removed."""
    with open(path) as fh:
        obj = json.load(fh)
    blocks = sorted(obj["blocks"], key=lambda b: b["id"])
    idx = {b["id"]: i for i, b in enumerate(blocks)}
    x = np.array([block_features(b["instrs"]) for b in blocks], dtype=np.float32)
    edges = [(idx[e["src"]], idx[e["dst"]]) for e in obj["edges"]
             if e["kind"] != "unresolved" and e["dst"] is not None]
    e = np.array(edges, dtype=np.int64).reshape(-1, 2)
    e = e[e[:, 0] != e[:, 1]]
    e = np.unique(e, axis=0) if len(e) else np.zeros((0, 2), dtype=np.int64)
    return {"x": x, "edges": e}


def read_labels(path: str) -> Dict[str, int]:
    """labels.csv with header 'contract,label' (contract = file name without extension)."""
    with open(path, newline="") as fh:
        return {str(r["contract"]).strip(): int(r["label"]) for r in csv.DictReader(fh)}


def load_dataset(cfg_dirs: Dict[str, str], labels_csv: str, min_nodes: int = 2,
                 include: Optional[set] = None):
    """Load the same contracts from several CFG directories.

    Keeps contracts present in every directory and in the labels, sorted by
    name; drops contracts with fewer than `min_nodes` blocks in the first
    directory, or whose block count differs between directories (block
    segmentation does not depend on the resolver, so counts normally agree).
    Returns (ids, y, {name: [graph, ...]}).
    """
    labels = read_labels(labels_csv)
    names = list(cfg_dirs)
    stems = sorted(f[:-5] for f in os.listdir(cfg_dirs[names[0]]) if f.endswith(".json"))
    stems = [s for s in stems if s in labels]
    if include is not None:
        stems = [s for s in stems if s in include]
    for n in names[1:]:
        have = {f[:-5] for f in os.listdir(cfg_dirs[n]) if f.endswith(".json")}
        stems = [s for s in stems if s in have]
    ids, graphs, skipped = [], {n: [] for n in names}, 0
    for s in stems:
        gs = {n: load_cfg(os.path.join(cfg_dirs[n], f"{s}.json")) for n in names}
        n0 = len(gs[names[0]]["x"])
        if n0 < min_nodes or any(len(g["x"]) != n0 for g in gs.values()):
            skipped += 1
            continue
        ids.append(s)
        for n in names:
            graphs[n].append(gs[n])
    if skipped:
        print(f"skipped {skipped} contracts (fewer than {min_nodes} blocks or misaligned)")
    y = np.array([labels[s] for s in ids], dtype=np.int64)
    return ids, y, graphs


def opcode_histogram(path: str) -> Dict[str, int]:
    """Contract-level opcode counts from a CFG JSON (for the logistic-regression baseline)."""
    with open(path) as fh:
        obj = json.load(fh)
    out: Dict[str, int] = {}
    for b in obj["blocks"]:
        for ins in b["instrs"]:
            op = str(ins.get("op", "")).upper()
            out[op] = out.get(op, 0) + 1
    return out


def feature_dim(graphs: List[dict]) -> Optional[int]:
    return int(graphs[0]["x"].shape[1]) if graphs else None
