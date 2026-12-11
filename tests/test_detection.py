"""Features, protocol folds, seeds, edge removal and statistics of the detection
code.  Run:  python -m pytest -q tests"""
import json
import os
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from detection.features import FEATURE_NAMES, block_features, load_cfg  # noqa: E402
from detection.stats import holm, nadeau_bengio_p, tost_p, wilcoxon_p  # noqa: E402
from detection.train import perturb, read_folds, read_protocol, stable_seed  # noqa: E402

PROTOCOL = os.path.join(ROOT, "data", "protocol")


def test_block_features_follow_the_published_schema():
    assert FEATURE_NAMES[:8] == ["ARITH", "MEM", "STO", "CTL", "ENV", "STACK", "CALLS", "LOGS"]
    assert len(FEATURE_NAMES) == 14
    v = block_features([{"op": "PUSH1"}, {"op": "PUSH0"}, {"op": "ADD"}, {"op": "SSTORE"},
                        {"op": "JUMP"}, {"op": "KECCAK256"}])
    assert v[:8] == [1, 0, 1, 1, 0, 2, 0, 0]          # KECCAK256 belongs to no family
    assert v[8 + sorted(["PUSH0", "MCOPY", "TLOAD", "TSTORE", "BLOBHASH", "BLOBBASEFEE"]).index("PUSH0")] == 1


def test_load_cfg_gives_14_features_and_drops_terminal_unresolved_self_and_duplicate_edges():
    obj = {"blocks": [{"id": 1, "instrs": [{"op": "STOP"}]}, {"id": 0, "instrs": [{"op": "JUMP"}]}],
           "edges": [{"src": 0, "dst": 1, "kind": "jump"}, {"src": 0, "dst": 1, "kind": "jump"},
                     {"src": 1, "dst": None, "kind": "terminal"}, {"src": 0, "dst": 0, "kind": "jump"},
                     {"src": 1, "dst": None, "kind": "unresolved"}]}
    path = os.path.join(tempfile.mkdtemp(), "c.json")
    json.dump(obj, open(path, "w"))
    g = load_cfg(path)
    assert g["x"].shape == (2, 14) and g["edges"].tolist() == [[0, 1]]


def test_protocol_excludes_conflicting_labels_and_sizes_match():
    ex = pd.read_csv(os.path.join(PROTOCOL, "excluded.csv"), dtype={"contract": str})
    assert sorted(ex.contract, key=int) == ["6606", "6607", "39749", "39750", "50010", "50023"]
    e1, _ = read_protocol(PROTOCOL, "E1")
    e2, _ = read_protocol(PROTOCOL, "E2")
    e3, _ = read_protocol(PROTOCOL, "E3")
    assert len(e1) == len(e3) == 267 and len(e2) == 234 and not (e1 & set(ex.contract))


def _check_folds(experiment, column):
    inc, grp = read_protocol(PROTOCOL, experiment)
    g = pd.read_csv(os.path.join(PROTOCOL, "groups.csv"), dtype={"contract": str}).set_index("contract")
    ids = sorted(inc, key=int)
    y = g.loc[ids, "label"].values
    col = g.loc[ids, column].values
    folds = read_folds(PROTOCOL, experiment, ids)
    assert sorted(folds) == list(range(10)) and all(len(fl) == 5 for fl in folds.values())
    for fl in folds.values():
        assert sorted(np.concatenate([te for _, te in fl]).tolist()) == list(range(len(ids)))   # partition
        for tr, te in fl:
            assert not set(col[te]) & set(col[tr])                                            # grouped
            assert abs(y[te].mean() - y.mean()) < 0.05                                       # stratified


def test_frozen_folds_are_partitions_grouped_and_stratified():
    # Folds are read from data/protocol/folds_E*.csv, so they are the same on
    # every machine whatever the scikit-learn version (PROTOCOL.md, Amendment 1).
    _check_folds("E1", "group_exact")
    _check_folds("E2", "group_exact")
    _check_folds("E3", "group_clone")


def test_training_seed_does_not_depend_on_the_cfg_variant():
    # the seed takes arm, repeat, fold and base seed only: GCN-BW and GCN-ST share it
    import inspect
    from detection import train
    src = inspect.getsource(train.main)
    assert 'stable_seed("train", NAMESPACE, args.arm, r, f, args.seed)' in src
    assert stable_seed("train", "evm_runtime", "gcn", 0, 0, 0) == stable_seed("train", "evm_runtime", "gcn", 0, 0, 0)


def test_edge_removal_modes():
    g = {"x": np.zeros((5, 14), np.float32),
         "edges": np.array([[0, 1], [1, 2], [2, 3], [3, 4], [4, 0], [0, 2]], dtype=np.int64)}
    ret = {(4, 0), (0, 2)}
    assert len(perturb(g, "c", "random", 0.5, 0, set())["edges"]) == 3
    full = {tuple(e) for e in perturb(g, "c", "return", 1.0, 0, ret)["edges"].tolist()}
    assert full == {(0, 1), (1, 2), (2, 3), (3, 4)}
    m = {tuple(e) for e in perturb(g, "c", "matched", 1.0, 0, ret)["edges"].tolist()}
    assert len(m) == 4 and ret <= m                                              # removes 2 non-return edges
    assert (perturb(g, "c", "random", 0.5, 0, set())["edges"] == perturb(g, "c", "random", 0.5, 0, set())["edges"]).all()


def test_corrected_test_is_more_conservative_and_equivalence_needs_precision():
    rng = np.random.default_rng(0)
    small = rng.normal(0.01, 0.02, 50)
    from scipy import stats as st
    assert nadeau_bengio_p(small, 5) >= st.ttest_1samp(small, 0).pvalue
    assert tost_p(rng.normal(0, 0.01, 50), 5, 0.03) < 0.05
    assert tost_p(rng.normal(0, 0.15, 50), 5, 0.03) > 0.05
    assert wilcoxon_p(np.zeros(10)) == 1.0
    assert list(holm([0.01, 0.04, 0.03])) == [0.03, 0.06, 0.06]
