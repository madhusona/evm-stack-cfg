"""
Do the legacy bytecodes (solc 0.4.x) contain post-2021 opcodes?

Counts contracts in which a linear sweep finds PUSH0, MCOPY, TLOAD, TSTORE,
BLOBHASH or BLOBBASEFEE at an instruction position, before and after removing
the solc metadata record. Used for the comparison with the earlier IJMOR paper
(Phase 4 claims list, "Relation to the earlier IJMOR paper").

    python analysis/check_modern_opcode_bytes.py data/creation data/hex
"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from evm_cfg_plus import disassemble, load_bytecode, strip_solc_metadata  # noqa: E402

MODERN = {0x5F: "PUSH0", 0x5E: "MCOPY", 0x5C: "TLOAD", 0x5D: "TSTORE", 0x49: "BLOBHASH", 0x4A: "BLOBBASEFEE"}


def found(code):
    return {MODERN[code[i.pc]] for i in disassemble(code) if code[i.pc] in MODERN}


for d in sys.argv[1:]:
    files = sorted(f for f in os.listdir(d) if f.endswith((".txt", ".hex")))
    raw = stripped = 0
    names = Counter()
    for f in files:
        code = load_bytecode(open(os.path.join(d, f)).read())
        r = found(code)
        raw += bool(r)
        names.update(r)
        stripped += bool(found(strip_solc_metadata(code)))
    print(f"{d}: {len(files)} contracts; with such bytes as instructions: {raw} as compiled, "
          f"{stripped} after metadata removal; {dict(sorted(names.items()))}")
