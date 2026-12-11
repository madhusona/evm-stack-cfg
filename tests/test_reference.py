"""Metadata parsing, the independent reference explorer, jump-site states on
shared helpers, and return-address provenance.  Run:  python -m pytest -q tests"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "reference"))

from evm_cfg_plus import (ProvenanceDomain, _find_block_boundaries, _split_blocks,  # noqa: E402
                          build_cfg_from_hex, disassemble, parse_solc_metadata,
                          run_abstract_interpretation, strip_solc_metadata)

# A helper called from two sites at the same stack height.
# 00 PUSH1 05 | 02 PUSH1 0e | 04 JUMP              call helper, return to 05
# 05 JUMPDEST | 06 PUSH1 0b | 08 PUSH1 0e | 0a JUMP   call helper again, return to 0b
# 0b JUMPDEST | 0c STOP | 0d INVALID
# 0e JUMPDEST | 0f JUMP                            helper: return
SHARED_HELPER = "6005600e56" "5b600b600e56" "5b00" "fe" "5b56"

SOLC08_RECORD = bytes.fromhex("a2646970667358221220" + "00" * 32 + "64736f6c6343000826") + (51).to_bytes(2, "big")
SOLC04_RECORD = bytes.fromhex("a165627a7a72305820" + "56" * 32) + bytes.fromhex("0029")


# ---------------------------------------------------------------- metadata

def test_strip_metadata_removes_well_formed_records():
    assert strip_solc_metadata(bytes.fromhex("6080") + SOLC08_RECORD) == bytes.fromhex("6080")
    assert strip_solc_metadata(bytes.fromhex("600056") + SOLC04_RECORD) == bytes.fromhex("600056")
    assert set(parse_solc_metadata(bytes.fromhex("6080") + SOLC08_RECORD)) == {"ipfs", "solc"}


def test_strip_metadata_keeps_code_that_only_looks_like_a_record():
    # a1 00 00 + length 2: a map header followed by an integer key -> not solc metadata
    assert strip_solc_metadata(bytes.fromhex("6000a1000002")) == bytes.fromhex("6000a1000002")
    # a well-formed CBOR map with a key solc never writes
    odd = bytes.fromhex("6000") + bytes.fromhex("a1636b6579" "01") + (6).to_bytes(2, "big")
    assert strip_solc_metadata(odd) == odd
    # declared length one byte too long
    bad = bytes.fromhex("6000") + SOLC04_RECORD[:-2] + (0x2A).to_bytes(2, "big")
    assert strip_solc_metadata(bad) == bad
    # plain code
    assert strip_solc_metadata(bytes.fromhex("6000600055")) == bytes.fromhex("6000600055")


def test_metadata_hash_bytes_are_spurious_jump_sites():
    # hash bytes equal to 0x56 decode as JUMP; nothing reaches them, so the
    # stack resolver reports them as not reached, the backward scan as unresolved
    code = bytes.fromhex("00") + SOLC04_RECORD
    raw = build_cfg_from_hex(code.hex(), resolver="stack")
    clean = build_cfg_from_hex(strip_solc_metadata(code).hex(), resolver="stack")
    assert raw.jump_sites and all(s.state == "not_reached" for s in raw.jump_sites)
    assert len(build_cfg_from_hex(code.hex(), resolver="backward").unresolved_jumps) > 0
    assert clean.jump_sites == [] and len(clean.blocks) < len(raw.blocks)


# ---------------------------------------------------------------- reference explorer

def test_reference_shares_no_code_with_the_extractor():
    src = open(os.path.join(ROOT, "reference", "ground_truth.py")).read()
    imported = re.search(r"from evm_cfg_plus import ([^\n]+)", src).group(1)
    names = {n.strip() for n in imported.split("#")[0].split(",")}
    assert names == {"build_cfg_from_hex", "load_bytecode", "strip_solc_metadata"}


def test_reference_explorer_follows_each_call_path():
    from ground_truth import explore
    edges, info = explore(bytes.fromhex(SHARED_HELPER))
    assert {(0x0F, 0x05), (0x0F, 0x0B)} <= edges and not info["capped"] and not info["top_target"]


def test_reference_halts_on_underflow_and_bad_targets():
    from ground_truth import explore
    assert explore(bytes.fromhex("6004" "90" "56" "5b" "00"))[0] == set()        # SWAP1 underflow
    assert explore(bytes.fromhex("6003" "56" "00" "fe" "5b" "00"))[0] == set()   # 0x03 is not a JUMPDEST


# ---------------------------------------------------------------- shared helpers

def test_single_value_domain_on_a_shared_helper_is_partially_resolved():
    # With one constant per slot the two return addresses join to TOP. The
    # first one seen is kept, the jump is reported as partially resolved, and
    # the CFG is flagged as possibly incomplete (v3 called it resolved).
    cfg = build_cfg_from_hex(SHARED_HELPER, resolver="stack")
    s = [x for x in cfg.jump_sites if x.pc == 0x0F][0]
    assert s.state == "partially_resolved" and s.targets == [0x05]
    assert cfg.unresolved_jumps == [0x0F] and cfg.analysis["possibly_incomplete"]


def test_constant_sets_resolve_the_shared_helper():
    cfg = build_cfg_from_hex(SHARED_HELPER, resolver="stackset")
    s = [x for x in cfg.jump_sites if x.pc == 0x0F][0]
    assert s.state == "resolved" and s.targets == [0x05, 0x0B] and not cfg.analysis["possibly_incomplete"]


def test_provenance_domain_points_at_the_caller_pushes():
    code = bytes.fromhex(SHARED_HELPER)
    instrs = disassemble(code)
    blocks = _split_blocks(instrs, _find_block_boundaries(instrs))
    jd = {i.pc: b.id for b in blocks for i in b.instrs if i.name == "JUMPDEST"}
    sites, _ = run_abstract_interpretation(blocks, jd, ProvenanceDomain(16))
    ret = [s for s in sites.values() if s.pc == 0x0F][0]
    assert ret.target_origins == {0x05: [0x00], 0x0B: [0x06]}
