"""Phase 3: hand-built specifications and tool adapters.  Run:  python -m pytest -q tests"""
import json
import os
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "reference"))

from evm_cfg_plus import strip_solc_metadata  # noqa: E402
from phase3.handbuilt import PROGRAMS, build  # noqa: E402
from phase3.tools import ethersolve_edges, evmlisa_edges  # noqa: E402


def test_thirty_programs_with_every_jump_classified():
    assert len(PROGRAMS) == 30
    for p in PROGRAMS:
        code, spec = build(p)
        assert code.startswith(bytes.fromhex("6080604052"))
        jumps = [i for i in __import__("evm_cfg_plus").disassemble(strip_solc_metadata(code))
                 if i.name in ("JUMP", "JUMPI")]
        assert {str(i.pc) for i in jumps} == set(spec["sites"]), p["id"]


def test_specifications_match_the_independent_reference():
    from ground_truth import explore
    for p in PROGRAMS:
        code, spec = build(p)
        static = {int(k) for k, v in spec["sites"].items() if v == "static"}
        ref, _ = explore(strip_solc_metadata(code))
        assert {e for e in ref if e[0] in static} == {tuple(e) for e in spec["edges"]}, p["id"]


def test_executed_edges_are_in_the_specification():
    pytest.importorskip("eth")
    from phase3 import dynamic
    for p in PROGRAMS:
        code, spec = build(p)
        obs, _ = dynamic.run(code, p["id"], inputs=[bytes.fromhex(x) for x in spec["inputs"]])
        truth = {tuple(e) for e in spec["edges"]}
        assert all(tuple(e) in truth or spec["sites"].get(str(e[0])) == "data_dependent" for e in obs), p["id"]


def test_ethersolve_adapter_drops_fallthrough_and_exit():
    o = {"runtimeCfg": {"nodes": [
        {"offset": 0, "length": 8, "type": "dispatcher", "parsedOpcodes": "0: PUSH1 0x01\n2: PUSH1 0x0a\n4: JUMPI"},
        {"offset": 8, "length": 2, "type": "common", "parsedOpcodes": "8: PUSH1 0x0c\n9: JUMP"},
        {"offset": 10, "length": 2, "type": "common", "parsedOpcodes": "10: JUMPDEST\n11: STOP"},
        {"offset": 20, "length": 0, "type": "exit", "parsedOpcodes": ""}],
        "successors": [{"from": 0, "to": [8, 10]}, {"from": 8, "to": [10]}, {"from": 10, "to": [20]}]}}
    path = os.path.join(tempfile.mkdtemp(), "e.json")
    json.dump(o, open(path, "w"))
    assert ethersolve_edges(path)[0] == [(4, 10), (9, 10)]


def _lisa_dir(code, dot_body, total_edges):
    d = os.path.join(tempfile.mkdtemp(), "c", "c")
    os.makedirs(d)
    json.dump({"bytecode": "0x" + code, "basic_blocks": [], "statistics": {"total_edges": total_edges}},
              open(os.path.join(d, "results.json"), "w"))
    open(os.path.join(d, "untyped_program.c.opcode().dot"), "w").write("digraph {\n" + dot_body + "}\n")
    return os.path.join(d, "results.json")


def test_evmlisa_adapter_keeps_jumps_and_taken_branches():
    # 0:PUSH1 05 2:JUMPI 3:STOP 4:INVALID 5:JUMPDEST 6:PUSH1 0a 8:JUMP 9:INVALID 10:JUMPDEST
    code = "6005" "57" "00" "fe" "5b" "600a" "56" "fe" "5b"
    body = ('"node0" [shape="rect",color="black",label=<PUSH1 0x05<BR/>>];\n'
            '"node2" [shape="rect",color="gray",label=<JUMPI<BR/>>];\n'
            '"node5" [shape="rect",color="gray",label=<JUMPDEST<BR/>>];\n'
            '"node6" [shape="rect",color="gray",label=<PUSH1 0x0a<BR/>>];\n'
            '"node8" [shape="rect",color="gray",label=<JUMP<BR/>>];\n'
            '"node10" [shape="rect",color="gray",label=<JUMPDEST<BR/>>];\n'
            '"node0" -> "node2" [color="black"];\n"node2" -> "node3" [color="red"];\n'
            '"node2" -> "node5" [color="blue"];\n"node5" -> "node6" [color="black"];\n'
            '"node6" -> "node8" [color="black"];\n"node8" -> "node10" [color="black"];\n')
    edges, _, extra = evmlisa_edges(_lisa_dir(code, body, 6))
    assert edges == [(2, 5), (8, 10)] and extra["source"] == "analysis_graph"


def test_evmlisa_adapter_maps_token_positions_and_checks_edge_count():
    # PUSH2 makes token positions and pcs differ:
    # pc 0 PUSH2 0x0006 (pos 0) | pc 3 JUMP (pos 2) | pc 4, 5 INVALID (pos 3, 4) | pc 6 JUMPDEST (pos 5)
    code = "610006" "56" "fefe" "5b" "00"
    body = ('"node0" [shape="rect",color="black",label=<PUSH2 0x0006<BR/>>];\n'
            '"node2" [shape="rect",color="gray",label=<JUMP<BR/>>];\n'
            '"node5" [shape="rect",color="gray",label=<JUMPDEST<BR/>>];\n'
            '"node0" -> "node2" [color="black"];\n"node2" -> "node5" [color="black"];\n')
    edges, _, extra = evmlisa_edges(_lisa_dir(code, body, 2))
    assert edges == [(3, 6)] and extra["numbering"] == "token"
    with pytest.raises(ValueError):
        evmlisa_edges(_lisa_dir(code, body, 3))        # count disagrees with EVM-LiSA's statistics


def test_evmlisa_runs_on_a_short_neutral_path(monkeypatch):
    """Stage 2 found no analysis graph for any deployed contract: LiSA names the
    graph after the full .opcode path, which passed 255 bytes with an address
    repeated three times. The runner must give EVM-LiSA a short path and an input
    name that is not an address, whatever the contract is called."""
    from types import SimpleNamespace
    from phase3 import tools
    code = "610006" "56" "fefe" "5b" "00"
    body = ('"node0" [shape="rect",color="black",label=<PUSH2 0x0006<BR/>>];\n'
            '"node2" [shape="rect",color="gray",label=<JUMP<BR/>>];\n'
            '"node5" [shape="rect",color="gray",label=<JUMPDEST<BR/>>];\n'
            '"node0" -> "node2" [color="black"];\n"node2" -> "node5" [color="black"];\n')
    seen = {}

    def fake_measured(cmd, timeout, cwd=None):          # stands in for java -jar evm-lisa
        bpath = cmd[cmd.index("--bytecode-path") + 1]
        odir = cmd[cmd.index("--output-directory-path") + 1]
        seen.update(bpath=bpath, odir=odir)
        stem = os.path.splitext(os.path.basename(bpath))[0]
        opcode = os.path.join(odir, stem, stem + ".opcode")
        graph = "untyped_program." + opcode.replace("/", "_") + "().dot"
        assert len(graph) <= 255
        os.makedirs(os.path.dirname(opcode))
        json.dump({"statistics": {"total_edges": 2}}, open(os.path.join(odir, stem, "results.json"), "w"))
        open(os.path.join(odir, stem, graph), "w").write("digraph {\n" + body + "}\n")
        return "ok", 0.1, 10.0, ""

    monkeypatch.setattr(tools, "measured", fake_measured)
    name = "0x" + "ab" * 20                                 # a deployed contract, named by its address
    base = os.path.join(tempfile.mkdtemp(), "x" * 100)      # and a long results folder
    hexpath = os.path.join(base, f"{name}.hex")
    os.makedirs(base)
    open(hexpath, "w").write(code)
    workdir = os.path.join(base, "raw", "evmlisa")
    args = SimpleNamespace(evmlisa_jar="evm-lisa.jar", timeout=10, out=base)
    rec = tools.run_one("evmlisa", name, hexpath, workdir, args)
    assert rec["status"] == "ok" and rec["edges"] == [(3, 6)]
    assert os.path.basename(seen["bpath"]) == "c.hex" and name not in seen["odir"]
    assert not os.path.exists(seen["odir"])                 # temporary folder removed
    assert os.path.exists(os.path.join(workdir, name, "c", "results.json"))   # output kept under raw/


def test_evmlisa_configuration_is_passed_and_recorded(monkeypatch):
    """Amendment 3, A3.A: EVM-LiSA variants pass --stack-size/--stack-set-size
    only when set, and every record says which configuration produced it."""
    from types import SimpleNamespace
    from phase3 import tools
    cmds = []

    def fake_measured(cmd, timeout, cwd=None):
        cmds.append(cmd)
        return "crash", 0.1, 10.0, "stopped"

    monkeypatch.setattr(tools, "measured", fake_measured)
    base = tempfile.mkdtemp()
    hexpath = os.path.join(base, "c1.hex")
    open(hexpath, "w").write("00")
    for h, l, want in ((0, 0, {"stack_size": 32, "stack_set_size": 8}), (64, 20, {"stack_size": 64, "stack_set_size": 20})):
        args = SimpleNamespace(evmlisa_jar="evm-lisa.jar", timeout=10, out=base, lisa_stack_size=h, lisa_stack_set_size=l)
        rec = tools.run_one("evmlisa", "c1", hexpath, os.path.join(base, "raw"), args)
        assert rec["config"] == want
    assert "--stack-size" not in cmds[0] and "--stack-set-size" not in cmds[0]
    assert cmds[1][cmds[1].index("--stack-size") + 1] == "64"
    assert cmds[1][cmds[1].index("--stack-set-size") + 1] == "20"


def test_variants_do_not_change_common_subset_and_a3c_figures():
    """Amendment 3: the common subset is defined by the Amendment 2 tools only,
    and A3.C picks the largest contract from the reference alone."""
    from phase3 import evaluate
    res = tempfile.mkdtemp()
    ref = {"a": {"usable": True, "capped": False, "top_target": False, "edges": [[1, 2], [3, 4], [5, 6]]},
           "b": {"usable": True, "capped": False, "top_target": False, "edges": [[1, 2]]}}
    ok = lambda edges: {"status": "ok", "seconds": 1, "max_rss_mb": 1, "edges": edges}
    tools = {"stackset": {"a": ok([[1, 2]]), "b": ok([[1, 2]])},
             "evmlisa": {"a": ok([[1, 2], [3, 4], [5, 6]]), "b": ok([[1, 2]])},
             "evmlisa_l64": {"a": {"status": "timeout", "seconds": 300, "max_rss_mb": 1}, "b": ok([[1, 2]])}}
    os.makedirs(os.path.join(res, "reference"))
    os.makedirs(os.path.join(res, "tools", "deployed"))
    json.dump(ref, open(os.path.join(res, "reference", "deployed.json"), "w"))
    for t, v in tools.items():
        json.dump(v, open(os.path.join(res, "tools", "deployed", f"{t}.json"), "w"))
    r = evaluate.score_corpus("deployed", res)
    assert r["common_subset"] == 2 and r["largest_contract"] == "a"
    s = r["tools"]["stackset"]["reference_common"]
    assert s["recall_%"] == 50.0 and s["macro_recall_%"] == 66.7 and s["recall_without_largest_%"] == 100.0
    assert r["tools"]["evmlisa_l64"]["reference_common"]["contracts"] == 1


def test_bootstrap_interval_is_reproducible_and_contains_pooled_recall():
    from phase3.evaluate import bootstrap_ci
    hits, tots = [1, 3, 0, 5], [3, 3, 1, 10]
    a = bootstrap_ci(hits, tots, "deployed|stackset|all")
    assert a == bootstrap_ci(hits, tots, "deployed|stackset|all")
    assert a[0] <= 100 * sum(hits) / sum(tots) <= a[1]
    assert bootstrap_ci([], [], "x") is None


def test_handbuilt_strict_scoring_counts_edges_from_invalid_and_unreachable_sites():
    """Clarification C1: the stricter convention penalises edges from invalid and
    unreachable sites; the static-site metric does not change."""
    from phase3 import evaluate
    res = tempfile.mkdtemp()
    os.makedirs(os.path.join(res, "handbuilt"))
    os.makedirs(os.path.join(res, "tools", "handbuilt"))
    spec = [{"id": "p1", "sites": {"10": "static", "20": "unreachable", "30": "data_dependent"}, "edges": [[10, 40]]}]
    json.dump(spec, open(os.path.join(res, "handbuilt", "spec.json"), "w"))
    run = {"p1": {"status": "ok", "edges": [[10, 40], [20, 50], [30, 60]], "states": {}}}
    json.dump(run, open(os.path.join(res, "tools", "handbuilt", "backward.json"), "w"))
    r = evaluate.score_handbuilt(res)["backward"]
    assert r["static_precision_%"] == 100.0 and r["programs_exact_on_static_sites"] == 1
    assert r["strict_precision_%"] == 50.0 and r["programs_exact_strict"] == 0
