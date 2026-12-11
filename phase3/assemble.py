"""Tiny assembler for the hand-built test programs.

Syntax, one item per string:
    "name:"            label at the current pc
    "PUSH1 @name"      push a label's address (also "@name+3", "@name-2", "@name+0xab00")
    "PUSH2 0x1234"     push a literal
    "RAW 61 5b 00"     raw bytes, no decoding
    "JUMP"             any other mnemonic from reference/ground_truth.SPEC
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reference"))
from ground_truth import SPEC  # noqa: E402

CODE = {name: op for op, (name, _, _) in SPEC.items()}


def _value(arg, labels):
    m = re.fullmatch(r"@(\w+)([+-](?:0x[0-9a-fA-F]+|\d+))?", arg)
    if m:
        return labels[m.group(1)] + (int(m.group(2), 0) if m.group(2) else 0)
    return int(arg, 0)


def assemble(items):
    """Returns (code bytes, labels {name: pc})."""
    def size(it):
        if it.endswith(":"):
            return 0
        head = it.split()[0]
        if head == "RAW":
            return len(it.split()) - 1
        if head.startswith("PUSH") and head != "PUSH0":
            return 1 + int(head[4:])
        return 1

    labels, pc = {}, 0
    for it in items:                      # pass 1: label addresses
        if it.endswith(":"):
            labels[it[:-1]] = pc
        pc += size(it)
    out = bytearray()
    for it in items:                      # pass 2: bytes
        if it.endswith(":"):
            continue
        parts = it.split()
        head = parts[0]
        if head == "RAW":
            out += bytes(int(b, 16) for b in parts[1:])
        elif head.startswith("PUSH") and head != "PUSH0":
            n = int(head[4:])
            v = _value(parts[1], labels)
            if not 0 <= v < 1 << (8 * n):
                raise ValueError(f"{it}: value {v} does not fit")
            out += bytes([CODE[head]]) + v.to_bytes(n, "big")
        else:
            out.append(CODE[head])
    return bytes(out), labels
