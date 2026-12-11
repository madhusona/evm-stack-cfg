"""Extractor semantics (v4). Run:  python -m pytest -q tests"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from evm_cfg_plus import build_cfg_from_hex, disassemble, get_opinfo, load_bytecode  # noqa: E402


def cfg_of(hexcode, resolver="stack"):
    return build_cfg_from_hex(hexcode, resolver=resolver)


def site(cfg, pc):
    return [s for s in cfg.jump_sites if s.pc == pc][0]


def jump_targets(hexcode, resolver="stack"):
    cfg = cfg_of(hexcode, resolver)
    starts = {b.id: b.start_pc for b in cfg.blocks}
    return sorted(starts[e.dst] for e in cfg.edges if e.kind in ("jump", "cond_true")), cfg


# ---------------------------------------------------------------- input / decoding

def test_load_bytecode_accepts_0x_prefix():
    assert load_bytecode("0x6000600657005b00") == bytes.fromhex("6000600657005b00")
    assert load_bytecode("0X6000") == bytes.fromhex("6000")


def test_truncated_push_is_zero_padded():
    # 61 ff: PUSH2 with one byte left; the EVM reads zeros past the end -> 0xff00
    ins = disassemble(bytes.fromhex("61ff"))
    assert ins[0].name == "PUSH2" and ins[0].imm == bytes.fromhex("ff00")


def test_clz_registered_with_stack_effect():
    info = get_opinfo(0x1E)
    assert info.name == "CLZ" and (info.pops, info.pushes) == (1, 1)


# ---------------------------------------------------------------- stack semantics

def test_log_pops_its_operands():
    # 0:PUSH1 0x0c  2:PUSH1 0  4:PUSH1 0  6:LOG0  7:JUMP  8-11:INVALID  12:JUMPDEST  13:STOP
    code = "600c" "6000" "6000" "a0" "56" "fefefefe" "5b" "00"
    targets, cfg = jump_targets(code)
    assert targets == [0x0C] and cfg.unresolved_jumps == []


def test_folded_constant_that_is_not_a_jumpdest_is_an_invalid_jump():
    # PUSH1 0xff | CLZ -> 248 (0xf8) | JUMP. 0xf8 is not a JUMPDEST, so the jump
    # halts: no edge. (Skipping CLZ would wrongly jump to 0xff.)
    code = "60ff" "1e" "56" + "fe" * 300
    targets, cfg = jump_targets(code)
    s = site(cfg, 3)
    assert targets == [] and s.state == "resolved" and s.invalid_targets == [0xF8]


def test_unknown_opcode_halts_and_flags_the_cfg():
    # 0:PUSH1 07  2:0c(undefined)  3:JUMP  4-6:INVALID  7:JUMPDEST  8:STOP
    targets, cfg = jump_targets("6007" "0c" "56" "fefefe" "5b" "00")
    assert targets == [] and site(cfg, 3).state == "not_reached"
    assert cfg.analysis["exceptions"] == {"unknown_opcode": 1} and cfg.analysis["possibly_incomplete"]


def test_swap_on_a_short_stack_is_an_underflow_not_a_stale_value():
    # 0:PUSH1 04  2:SWAP1  3:JUMP  4:JUMPDEST  5:STOP
    # SWAP1 needs two items; with one it is an exceptional halt. v3 left the
    # constant 4 on top and reported a jump to 0x04.
    targets, cfg = jump_targets("6004" "90" "56" "5b" "00")
    assert targets == [] and site(cfg, 3).state == "not_reached"
    assert cfg.analysis["exceptions"] == {"stack_underflow": 1}


def test_entry_states_are_kept_per_stack_height():
    # A helper (0x13) is called at stack height 0 (return 0x08) and at height 1
    # (return 0x11). Separate states per height keep both return addresses;
    # v3's bottom-aligned join of [08] and [77, 11] lost the second one.
    code = "6008" "6013" "56" "fefefe" "5b" "6077" "6011" "6013" "56" "fe" "5b" "00" "5b" "56"
    for r in ("stack", "stackset"):
        cfg = cfg_of(code, r)
        s = site(cfg, 0x14)
        assert s.state == "resolved" and s.targets == [0x08, 0x11]
        assert cfg.analysis["blocks_with_several_entry_heights"] >= 1


def test_constant_condition_jumpi_keeps_both_edges_and_is_counted():
    # 0:PUSH1 0  2:PUSH1 6  4:JUMPI (condition is always 0)  5:STOP  6:JUMPDEST  7:STOP
    targets, cfg = jump_targets("6000" "6006" "57" "00" "5b" "00")
    kinds = sorted(e.kind for e in cfg.edges if e.src == 0)
    assert targets == [6] and kinds == ["cond_false", "cond_true"]
    assert site(cfg, 4).constant_condition == "always_false"
    assert cfg.analysis["constant_condition_jumpi"] == 1


def test_unbounded_stack_growth_hits_the_height_cap_and_is_flagged():
    # 0:JUMPDEST  1:PUSH1 0  3:PUSH1 0  5:JUMP  -> each loop leaves one more item
    cfg = cfg_of("5b" "6000" "6000" "56")
    assert cfg.analysis["height_cap_hit"] and cfg.analysis["possibly_incomplete"]


def test_backward_scan_reports_states_too():
    cfg = cfg_of("6004" "56" "fe" "5b" "00", resolver="backward")
    assert [(s.pc, s.state, s.targets) for s in cfg.jump_sites] == [(2, "resolved", [4])]
