"""
Builds the frozen inputs of the detection protocol (PROTOCOL.md) from the
data alone, before any model is trained:

  data/protocol/excluded.csv   contracts left out of detection, with the reason
  data/protocol/groups.csv     contract, label, exact-duplicate group (E1),
                               kept-in-E2 flag, clone family (E3)
  data/protocol/folds_E1.csv, folds_E2.csv, folds_E3.csv
                               frozen fold assignments (repeat, fold, contract)
  data/protocol/summary.json   counts reported in the paper

Fold assignments are generated once with StratifiedGroupKFold and committed:
its output differs between scikit-learn versions, so training reads these
files instead of calling scikit-learn (PROTOCOL.md, Amendment 1).

Rules (fixed in PROTOCOL.md):
  * Exclusion: a contract is excluded if its metadata-stripped runtime
    bytecode is identical to that of a contract with the other label.
  * E1 groups: SHA-256 of the metadata-stripped runtime bytecode.
  * E2: one contract per E1 group, the one with the smallest numeric id.
  * E3 clone families: connected components of the graph that links two
    contracts if any of these holds:
      - identical metadata-stripped bytecode;
      - identical opcode sequence once PUSH values are ignored;
      - identical model input (same block-feature matrix and edges in the
        stack-resolved CFG);
      - Jaccard similarity >= 0.9 of their opcode 5-gram sets;
      - Jaccard similarity >= 0.9 of their Solidity source token sets
        (comments removed).

    python analysis/make_protocol_data.py --hex data/hex --src data/sourcecode \
        --labels data/labels.csv --stack-cfg results/cfg/stack --out data/protocol
"""
import argparse
import collections
import csv
import hashlib
import itertools
import json
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from detection.features import load_cfg, read_labels  # noqa: E402
from evm_cfg_plus import disassemble, load_bytecode, strip_solc_metadata  # noqa: E402

JACCARD = 0.9
NGRAM = 5
REPEATS = 10
FOLDS = 5


def jaccard(a, b):
    return len(a & b) / max(1, len(a | b))


def source_tokens(path):
    if not os.path.exists(path):
        return None
    t = open(path, errors="replace").read()
    t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
    t = re.sub(r"//[^\n]*", "", t)
    return set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\d+|\S", t))


class DSU:
    def __init__(self, items):
        self.p = {i: i for i in items}

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb, key=int)] = min(ra, rb, key=int)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hex", default="data/hex")
    ap.add_argument("--src", default="data/sourcecode")
    ap.add_argument("--labels", default="data/labels.csv")
    ap.add_argument("--stack-cfg", required=True, help="stack-resolved CFG JSON folder")
    ap.add_argument("--out", default="data/protocol")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    labels = read_labels(args.labels)
    ids = sorted((f[:-4] for f in os.listdir(args.hex) if f.endswith(".txt") and f[:-4] in labels), key=int)
    code = {i: strip_solc_metadata(load_bytecode(open(os.path.join(args.hex, f"{i}.txt")).read())) for i in ids}
    exact = {i: hashlib.sha256(code[i]).hexdigest() for i in ids}

    # exclusion: identical bytecode, different labels
    by_hash = collections.defaultdict(list)
    for i in ids:
        by_hash[exact[i]].append(i)
    excluded = {}
    for h, members in by_hash.items():
        if len({labels[i] for i in members}) > 1:
            for i in members:
                excluded[i] = f"identical stripped bytecode to a contract with the other label (group {h[:12]})"
    kept = [i for i in ids if i not in excluded]

    # E1 / E2
    g_exact = {i: exact[i][:16] for i in kept}
    e2_keep = {}
    for h, members in by_hash.items():
        m = sorted((i for i in members if i not in excluded), key=int)
        for j, i in enumerate(m):
            e2_keep[i] = int(j == 0)

    # E3 clone families
    dsu = DSU(kept)
    links = collections.Counter()

    def link(rule, a, b):
        if dsu.find(a) != dsu.find(b):
            links[rule] += 1
        dsu.union(a, b)

    for key_fn, rule in [
        (lambda i: exact[i], "identical_bytecode"),
        (lambda i: tuple(x.name for x in disassemble(code[i])), "identical_opcodes_ignoring_push_values"),
    ]:
        buckets = collections.defaultdict(list)
        for i in kept:
            buckets[key_fn(i)].append(i)
        for members in buckets.values():
            for a in members[1:]:
                link(rule, a, members[0])
    model_in = {}
    for i in kept:
        g = load_cfg(os.path.join(args.stack_cfg, f"{i}.json"))
        model_in.setdefault(hashlib.sha256(np.ascontiguousarray(g["x"]).tobytes() + b"|"
                                           + np.ascontiguousarray(g["edges"]).tobytes()).hexdigest(), []).append(i)
    for members in model_in.values():
        for a in members[1:]:
            link("identical_model_input", a, members[0])
    grams = {}
    for i in kept:
        seq = [x.name for x in disassemble(code[i])]
        grams[i] = {tuple(seq[k:k + NGRAM]) for k in range(len(seq) - NGRAM + 1)}
    src = {i: source_tokens(os.path.join(args.src, f"{i}.sol")) for i in kept}
    for a, b in itertools.combinations(kept, 2):
        if jaccard(grams[a], grams[b]) >= JACCARD:
            link("opcode_5gram_jaccard_ge_0.9", a, b)
    for a, b in itertools.combinations(kept, 2):
        if src[a] and src[b] and jaccard(src[a], src[b]) >= JACCARD:
            link("source_token_jaccard_ge_0.9", a, b)
    g_clone = {i: f"c{dsu.find(i)}" for i in kept}

    with open(os.path.join(args.out, "excluded.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["contract", "label", "reason"])
        for i in sorted(excluded, key=int):
            w.writerow([i, labels[i], excluded[i]])
    with open(os.path.join(args.out, "groups.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["contract", "label", "group_exact", "keep_e2", "group_clone"])
        for i in kept:
            w.writerow([i, labels[i], g_exact[i], e2_keep[i], g_clone[i]])
    sizes = collections.Counter(g_clone.values())
    mixed = sum(1 for g in sizes if len({labels[i] for i in kept if g_clone[i] == g}) > 1)
    summary = {
        "contracts": len(ids), "excluded": len(excluded), "kept": len(kept),
        "kept_positive": sum(labels[i] for i in kept),
        "distinct_stripped_bytecodes_all": len(by_hash),
        "duplicate_groups_all": sum(1 for m in by_hash.values() if len(m) > 1),
        "contracts_in_duplicate_groups_all": sum(len(m) for m in by_hash.values() if len(m) > 1),
        "e1_groups": len(set(g_exact.values())),
        "e2_contracts": sum(e2_keep[i] for i in kept),
        "e2_positive": sum(labels[i] for i in kept if e2_keep[i]),
        "e3_families": len(sizes), "e3_largest_family": max(sizes.values()),
        "e3_families_with_both_labels": mixed,
        "e3_links_added_by_rule": dict(links),
        "jaccard_threshold": JACCARD, "ngram": NGRAM,
    }
    # frozen folds
    import sklearn
    from sklearn.model_selection import StratifiedGroupKFold
    import zlib
    exps = {"E1": (kept, g_exact), "E2": ([i for i in kept if e2_keep[i]], {i: i for i in kept}),
            "E3": (kept, g_clone)}
    for e, (members, grp) in exps.items():
        members = sorted(members, key=int)
        y = np.array([labels[i] for i in members])
        groups = np.array([grp[i] for i in members])
        rows = []
        for r in range(REPEATS):
            rs = (zlib.crc32(f"split|evm_runtime|{e}|{r}|0".encode()) & 0xFFFFFFFF) % (2 ** 31)
            cv = StratifiedGroupKFold(n_splits=FOLDS, shuffle=True, random_state=rs)
            for f, (_, te) in enumerate(cv.split(np.zeros(len(y)), y, groups)):
                rows += [(r, f, members[k]) for k in te]
        with open(os.path.join(args.out, f"folds_{e}.csv"), "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["repeat", "fold", "contract"])
            w.writerows(sorted(rows, key=lambda t: (t[0], t[1], int(t[2]))))
    summary["folds_generated_with_scikit_learn"] = sklearn.__version__
    json.dump(summary, open(os.path.join(args.out, "summary.json"), "w"), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
