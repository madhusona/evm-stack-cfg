"""
Detection experiments (RQ4, RQ5) under the frozen protocol in PROTOCOL.md.

    python -m detection.train --arm gcn --experiment E1 \
        --cfg stack=results/cfg/stack --cfg backward=results/cfg/backward_L5 \
        --labels data/labels.csv --protocol data/protocol --out results/detection/E1

Experiments (rows of data/protocol/groups.csv; excluded contracts never used):
  E1  267 contracts, folds grouped by exact stripped bytecode   (group_exact)
  E2  234 contracts, one per exact group (keep_e2 == 1), ungrouped
  E3  267 contracts, folds grouped by clone family              (group_clone)

Folds: read from data/protocol/folds_<experiment>.csv (10 repeats x 5
folds), frozen when the protocol was set up (PROTOCOL.md, Amendment 1).
Every arm and every CFG variant of an experiment uses the same folds, on
every machine and with any scikit-learn version.

Training seed: crc32("train|evm_runtime|<arm>|<repeat>|<fold>|<seed>"),
the same for every CFG variant, so variants of one arm differ only in
their edges. Input: the 14 block features of detection/features.py.

Arms: gcn, mlp (no edges), logreg (contract opcode-frequency histogram,
standardised, L2 logistic regression, C = 1).

Edge removal (RQ5): --perturb NAME=MODE:FRACTION builds a variant from the
`stack` CFGs. MODE is
  random    remove FRACTION of all edges, chosen uniformly
  return    remove FRACTION of the return edges (jump edges present in the
            stack CFG but not in the backward-scan CFG; needs --cfg backward=)
  matched   remove as many non-return edges as `return` would remove
Edges are chosen per contract with seed
crc32("perturb|<contract>|<mode>|<fraction>|<repeat>").

Outputs in --out: metrics_<arm>_r<repeat>.csv (one row per variant x fold),
predictions_<arm>_r<repeat>.csv (one row per test contract), folds.csv,
environment.json. Finished repeats are skipped when rerun.
"""
import argparse
import json
import os
import platform
import sys
import time
import zlib

import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, average_precision_score, f1_score,
                             precision_score, recall_score, roc_auc_score)

from .features import load_dataset, opcode_histogram

NAMESPACE = "evm_runtime"
METRICS = ["auroc", "ap", "f1", "precision", "recall", "accuracy"]


def stable_seed(*parts) -> int:
    """Deterministic 32-bit seed from arbitrary parts."""
    return zlib.crc32("|".join(str(p) for p in parts).encode()) & 0xFFFFFFFF


def read_protocol(protocol_dir: str, experiment: str):
    g = pd.read_csv(os.path.join(protocol_dir, "groups.csv"), dtype={"contract": str})
    if experiment == "E1":
        return set(g.contract), dict(zip(g.contract, g.group_exact))
    if experiment == "E2":
        k = g[g.keep_e2 == 1]
        return set(k.contract), dict(zip(k.contract, k.contract))
    if experiment == "E3":
        return set(g.contract), dict(zip(g.contract, g.group_clone))
    raise ValueError(experiment)


def read_folds(protocol_dir: str, experiment: str, ids):
    """Frozen folds -> {repeat: [(train_idx, test_idx), ...]} over the order of `ids`."""
    f = pd.read_csv(os.path.join(protocol_dir, f"folds_{experiment}.csv"), dtype={"contract": str})
    pos = {c: k for k, c in enumerate(ids)}
    if set(f.contract) != set(ids):
        raise SystemExit(f"folds_{experiment}.csv does not cover exactly the experiment's contracts")
    out = {}
    for r, fr in f.groupby("repeat"):
        if sorted(fr.contract) != sorted(ids):
            raise SystemExit(f"repeat {r} of folds_{experiment}.csv is not a partition")
        folds = []
        for _, ff in sorted(fr.groupby("fold"), key=lambda t: t[0]):
            te = np.array(sorted(pos[c] for c in ff.contract))
            tr = np.setdiff1d(np.arange(len(ids)), te)
            folds.append((tr, te))
        out[int(r)] = folds
    return out


def metrics(y: np.ndarray, p: np.ndarray, thr: float = 0.5) -> dict:
    yhat = (p >= thr).astype(int)
    both = len(np.unique(y)) == 2
    return {"auroc": roc_auc_score(y, p) if both else np.nan,
            "ap": average_precision_score(y, p) if both else np.nan,
            "f1": f1_score(y, yhat, zero_division=0),
            "precision": precision_score(y, yhat, zero_division=0),
            "recall": recall_score(y, yhat, zero_division=0),
            "accuracy": accuracy_score(y, yhat)}


# ---------------------------------------------------------------- edge removal

def return_edges(stack_g: dict, backward_g: dict) -> set:
    bw = {tuple(e) for e in backward_g["edges"].tolist()}
    return {tuple(e) for e in stack_g["edges"].tolist()} - bw


def perturb(g: dict, contract: str, mode: str, frac: float, repeat: int, ret: set) -> dict:
    edges = [tuple(e) for e in g["edges"].tolist()]
    rng = np.random.default_rng(stable_seed("perturb", contract, mode, frac, repeat))
    if mode == "random":
        pool = edges
        k = int(round(frac * len(pool)))
    elif mode == "return":
        pool = [e for e in edges if e in ret]
        k = int(round(frac * len(pool)))
    elif mode == "matched":
        pool = [e for e in edges if e not in ret]
        k = min(len(pool), int(round(frac * sum(1 for e in edges if e in ret))))
    else:
        raise ValueError(mode)
    drop = set()
    if k:
        idx = rng.choice(len(pool), size=k, replace=False)
        drop = {pool[i] for i in idx}
    kept = [e for e in edges if e not in drop]
    return {"x": g["x"], "edges": np.array(kept, dtype=np.int64).reshape(-1, 2)}


# ---------------------------------------------------------------- neural arms

def to_data(g: dict, y: int):
    import torch
    from torch_geometric.data import Data
    return Data(x=torch.from_numpy(g["x"]).float(),
                edge_index=torch.from_numpy(np.ascontiguousarray(g["edges"].T)).long().reshape(2, -1),
                y=torch.tensor([float(y)]))


def train_model(arm: str, data, in_dim: int, args, seed: int):
    import torch
    from torch_geometric.loader import DataLoader
    from .models import make_model
    torch.manual_seed(seed)
    np.random.seed(seed % (2 ** 32))
    model = make_model(arm, in_dim, args.hidden, args.dropout)
    opt = torch.optim.Adam(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    lossf = torch.nn.BCEWithLogitsLoss()
    g = torch.Generator()
    g.manual_seed(seed)
    loader = DataLoader(data, batch_size=args.batch_size, shuffle=True, generator=g)
    model.train()
    for _ in range(args.epochs):
        for b in loader:
            opt.zero_grad()
            loss = lossf(model(b), b.y.view(-1))
            loss.backward()
            opt.step()
    return model


def predict(model, data) -> np.ndarray:
    import torch
    from torch_geometric.loader import DataLoader
    model.eval()
    with torch.no_grad():
        out = [torch.sigmoid(model(b)).numpy() for b in DataLoader(data, batch_size=256, shuffle=False)]
    return np.concatenate(out) if out else np.zeros(0)


# ---------------------------------------------------------------- logistic regression

def histogram_matrix(cfg_dir: str, ids):
    from evm_cfg_plus import OPCODES
    vocab = sorted({info.name for info in OPCODES.values()})
    col = {n: k for k, n in enumerate(vocab)}
    X = np.zeros((len(ids), len(vocab)), dtype=np.float64)
    for r, i in enumerate(ids):
        h = opcode_histogram(os.path.join(cfg_dir, f"{i}.json"))
        tot = sum(h.values()) or 1
        for op, c in h.items():
            if op in col:
                X[r, col[op]] = c / tot
    return X


def fit_logreg(X, y):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=5000)).fit(X, y)


# ---------------------------------------------------------------- main

def _atomic_write(path: str, text: str):
    """Several jobs may write the same file at once; each writes a private temp file and renames it."""
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w") as fh:
        fh.write(text)
    os.replace(tmp, path)


def environment() -> dict:
    env = {"python": sys.version.split()[0], "platform": platform.platform()}
    for mod in ("numpy", "pandas", "scipy", "sklearn", "torch", "torch_geometric"):
        try:
            env[mod] = __import__(mod).__version__
        except Exception:
            env[mod] = None
    return env


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arm", required=True, choices=["gcn", "mlp", "logreg"])
    ap.add_argument("--experiment", required=True, choices=["E1", "E2", "E3"])
    ap.add_argument("--cfg", action="append", required=True, help="NAME=DIR of CFG JSON files; repeatable")
    ap.add_argument("--perturb", action="append", default=[], help="NAME=MODE:FRACTION, built from the 'stack' CFGs")
    ap.add_argument("--no-base", action="store_true", help="train only the --perturb variants")
    ap.add_argument("--labels", required=True)
    ap.add_argument("--protocol", default="data/protocol")
    ap.add_argument("--out", required=True, help="output directory")
    ap.add_argument("--repeats", type=int, default=10)
    ap.add_argument("--only-repeat", type=int, default=None)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--batch-size", type=int, default=1)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--weight-decay", type=float, default=5e-4)
    ap.add_argument("--hidden", type=int, default=64)
    ap.add_argument("--dropout", type=float, default=0.2)
    ap.add_argument("--threads", type=int, default=1, help="torch CPU threads (0 = library default)")
    args = ap.parse_args(argv)

    include, group_of = read_protocol(args.protocol, args.experiment)
    cfg_dirs = dict(c.split("=", 1) for c in args.cfg)
    ids, y, graphs = load_dataset(cfg_dirs, args.labels, include=include)
    missing = include - set(ids)
    if missing:
        raise SystemExit(f"{len(missing)} protocol contracts missing from the CFG folders, e.g. {sorted(missing)[:3]}")
    groups = np.array([group_of[i] for i in ids])
    os.makedirs(args.out, exist_ok=True)
    _atomic_write(os.path.join(args.out, "environment.json"), json.dumps(environment(), indent=1))

    perturbs = []
    for spec in args.perturb:
        name, rest = spec.split("=", 1)
        mode, frac = rest.split(":")
        perturbs.append((name, mode, float(frac)))
    if perturbs and "stack" not in graphs:
        raise SystemExit("--perturb needs --cfg stack=...")
    ret_sets = None
    if any(m in ("return", "matched") for _, m, _ in perturbs):
        if "backward" not in graphs:
            raise SystemExit("--perturb return/matched needs --cfg backward=...")
        ret_sets = [return_edges(s, b) for s, b in zip(graphs["stack"], graphs["backward"])]

    if args.arm != "logreg":
        import torch
        if args.threads:
            torch.set_num_threads(args.threads)
    print(f"{args.experiment}: {len(ids)} contracts, {int(y.sum())} positive, {len(set(groups))} groups; "
          f"arm {args.arm}; variants {list(cfg_dirs) if not args.no_base else []} + {[p[0] for p in perturbs]}", flush=True)

    folds = read_folds(args.protocol, args.experiment, ids)
    if len(folds) < args.repeats:
        raise SystemExit(f"folds_{args.experiment}.csv has only {len(folds)} repeats")
    for r, fl in folds.items():                         # grouping check
        for tr, te in fl:
            if set(groups[te]) & set(groups[tr]):
                raise SystemExit(f"repeat {r}: a group is split across train and test")
    settings = {"epochs": args.epochs, "lr": args.lr, "weight_decay": args.weight_decay,
                "hidden": args.hidden, "dropout": args.dropout, "batch_size": args.batch_size}
    fold_rows = [{"repeat": r, "fold": f, "contract": ids[i]}
                 for r, fl in folds.items() for f, (_, te) in enumerate(fl) for i in te]
    _atomic_write(os.path.join(args.out, "folds.csv"), pd.DataFrame(fold_rows).to_csv(index=False))

    X_hist = histogram_matrix(cfg_dirs[next(iter(cfg_dirs))], ids) if args.arm == "logreg" else None

    for r in range(args.repeats):
        if args.only_repeat is not None and r != args.only_repeat:
            continue
        mpath = os.path.join(args.out, f"metrics_{args.arm}_r{r}.csv")
        ppath = os.path.join(args.out, f"predictions_{args.arm}_r{r}.csv")
        if os.path.exists(mpath) and os.path.exists(ppath):
            old = pd.read_csv(mpath)
            same = all(c in old.columns and (old[c] == v).all() for c, v in settings.items())
            if same:
                print(f"skip (done, same settings) {mpath}")
                continue
            print(f"retrain: {mpath} exists but was trained with other settings", flush=True)
        variants = {} if args.no_base else dict(graphs)
        for name, mode, frac in perturbs:
            variants[name] = [perturb(g, ids[k], mode, frac, r, ret_sets[k] if ret_sets else set())
                              for k, g in enumerate(graphs["stack"])]
        if args.arm == "logreg":
            variants = {"opcode_histogram": None}
        data = {n: [to_data(g, yy) for g, yy in zip(gs, y)] for n, gs in variants.items()} \
            if args.arm != "logreg" else variants
        rows, preds, t0 = [], [], time.time()
        for f, (tr, te) in enumerate(folds[r]):
            seed = stable_seed("train", NAMESPACE, args.arm, r, f, args.seed)
            for name, dset in data.items():
                if args.arm == "logreg":
                    p = fit_logreg(X_hist[tr], y[tr]).predict_proba(X_hist[te])[:, 1]
                else:
                    model = train_model(args.arm, [dset[i] for i in tr], 14, args, seed)
                    p = predict(model, [dset[i] for i in te])
                rows.append({"experiment": args.experiment, "arm": args.arm, "cfg": name, "repeat": r,
                             "fold": f, "seed": seed, "n_test": len(te), **settings, **metrics(y[te], p)})
                preds += [{"experiment": args.experiment, "arm": args.arm, "cfg": name, "repeat": r, "fold": f,
                           "contract": ids[i], "label": int(y[i]), "prob": float(pp)} for i, pp in zip(te, p)]
            print(f"  {args.experiment} {args.arm} repeat {r} fold {f + 1}/{args.folds} ({time.time() - t0:.0f}s)",
                  flush=True)
        for path, frame in ((ppath, preds), (mpath, rows)):
            _atomic_write(path, pd.DataFrame(frame).to_csv(index=False))
        print(f"wrote {mpath}")


if __name__ == "__main__":
    main()
