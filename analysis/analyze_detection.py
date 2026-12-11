"""
Detection tables and figures (RQ4, RQ5) under the frozen protocol (PROTOCOL.md).

    python analysis/analyze_detection.py --results results/detection --out results/analysis

Expects the folders written by run_all.sh step 6:
  E1, E2, E3      gcn (cfg stack, backward), mlp (stack), logreg
  E1_metadata     gcn and mlp on stack CFGs with the metadata kept
  E1_removal      gcn on edge-removal variants of the stack CFGs
Missing folders are skipped.

Every comparison is paired by (repeat, fold). Confidence intervals and the
main p-values use the Nadeau-Bengio corrected resampled t-test (an
approximate correction for overlapping training sets, also under grouped
folds). Holm adjustment is applied within each family stated in PROTOCOL.md.
Wilcoxon p-values are unadjusted and for reference only. Equivalence (TOST)
uses the primary margin +-0.03 AUROC; +-0.01, +-0.02 and +-0.05 are reported
as sensitivity margins. Writes detection.md, detection.json, fig2 and fig3.
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from detection.stats import (holm, min_detectable_effect, nadeau_bengio_ci, nadeau_bengio_p,  # noqa: E402
                             tost_p, wilcoxon_p)

K = 5
MARGIN = 0.03
SENSITIVITY_MARGINS = (0.01, 0.02, 0.03, 0.05)
METRICS = ["auroc", "ap", "f1", "precision", "recall", "accuracy"]
NAMES = {"auroc": "AUROC", "ap": "AP", "f1": "F1", "precision": "Precision", "recall": "Recall",
         "accuracy": "Accuracy"}
KEY = ["repeat", "fold"]


SETTINGS = ["epochs", "lr", "weight_decay", "hidden", "dropout", "batch_size"]


def load(folder):
    files = sorted(glob.glob(os.path.join(folder, "metrics_*.csv")))
    if not files:
        return None
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    have = [c for c in SETTINGS if c in df.columns]
    if have:
        neural = df[df.arm != "logreg"]
        mixed = [c for c in have if neural[c].nunique(dropna=False) > 1]
        if mixed:
            raise SystemExit(f"{folder}: results trained with different settings ({', '.join(mixed)}); "
                             "delete the stale files and rerun")
        if len(neural) and (neural.epochs != 60).any():
            raise SystemExit(f"{folder}: results not trained with the protocol's 60 epochs")
    else:
        print(f"note: {folder} predates the settings columns; check epochs by hand", file=sys.stderr)
    return df


def sel(df, arm, cfg):
    if df is None:
        return None
    d = df[(df.arm == arm) & (df.cfg == cfg)].sort_values(KEY).reset_index(drop=True)
    return None if d.empty else d


def paired(a, b, metrics, margin=MARGIN):
    """b - a per metric, paired by (repeat, fold); Holm across `metrics`."""
    assert len(a) == len(b) > 1 and (a[KEY].values == b[KEY].values).all(), "folds do not pair"
    out = {}
    for m in metrics:
        d = (b[m].fillna(0) - a[m].fillna(0)).values
        lo, hi = nadeau_bengio_ci(d, K)
        out[m] = dict(mean_a=float(a[m].fillna(0).mean()), mean_b=float(b[m].fillna(0).mean()),
                      delta=float(d.mean()), ci_lo=lo, ci_hi=hi, p_nb=nadeau_bengio_p(d, K),
                      p_wilcoxon_unadjusted=wilcoxon_p(d), p_tost=tost_p(d, K, margin),
                      mde80=min_detectable_effect(d, K), folds_b_better=int((d > 0).sum()), n_folds=len(d))
    for field in ("p_nb", "p_tost"):
        for m, p in zip(metrics, holm([out[m][field] for m in metrics])):
            out[m][field + "_holm"] = float(p)
    return out


def tost_sensitivity(a, b):
    d = (b.auroc.fillna(0) - a.auroc.fillna(0)).values
    return {f"{mg:.2f}": tost_p(d, K, mg) for mg in SENSITIVITY_MARGINS}


def s3(x):
    return ("+" if x >= 0 else "−") + f"{abs(x):.3f}"


def pf(p):
    return "< 0.001" if p < 0.001 else (f"{p:.3f}" if p < 0.01 else f"{p:.2f}")


def ms(d, m):
    return f"{d[m].fillna(0).mean():.3f} ± {d[m].fillna(0).std(ddof=1):.3f}"


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def experiment_section(name, df, lines, numbers):
    bw, st_, mlp, lr = sel(df, "gcn", "backward"), sel(df, "gcn", "stack"), sel(df, "mlp", "stack"), \
        sel(df, "logreg", "opcode_histogram")
    arms = [(n, d) for n, d in (("GCN-BW", bw), ("GCN-ST", st_), ("MLP (no edges)", mlp),
                                ("LogReg (opcode histogram)", lr)) if d is not None]
    lines += [f"## {name}", "", f"### {name}: detection metrics, mean ± SD over folds", "",
              table(["Arm", "Folds"] + [NAMES[m] for m in METRICS],
                    [[n, len(d)] + [ms(d, m) for m in METRICS] for n, d in arms]), ""]
    num = {}
    if bw is not None and st_ is not None:
        res = paired(bw, st_, METRICS)
        sens = tost_sensitivity(bw, st_)
        num["gcn_st_minus_gcn_bw"] = res
        num["tost_auroc_by_margin_unadjusted"] = sens
        lines += [f"### {name}: primary comparison, GCN-ST minus GCN-BW (Holm across 6 metrics)", "",
                  table(["Metric", "Δ mean", "95% CI", "p (NB, Holm)", "p (Wilcoxon, unadjusted)",
                         "TOST ±0.03 p (unadj.)", "TOST ±0.03 p (Holm)", "MDE80", "Folds ST better"],
                        [[NAMES[m], s3(r["delta"]), f"[{s3(r['ci_lo'])}, {s3(r['ci_hi'])}]", pf(r["p_nb_holm"]),
                          pf(r["p_wilcoxon_unadjusted"]), pf(r["p_tost"]), pf(r["p_tost_holm"]),
                          f"{r['mde80']:.3f}", f"{r['folds_b_better']}/{r['n_folds']}"] for m, r in res.items()]),
                  "", f"TOST on AUROC at other margins (unadjusted p): "
                  + ", ".join(f"±{k}: {pf(v)}" for k, v in sens.items()), ""]
    sec = {}
    if st_ is not None:
        for lab, d in (("mlp_minus_gcn_st", mlp), ("logreg_minus_gcn_st", lr)):
            if d is not None:
                sec[lab] = paired(st_, d, ["auroc", "ap"])
    if sec:
        flat = [(k, m) for k in sec for m in ("auroc", "ap")]
        for (k, m), p in zip(flat, holm([sec[k][m]["p_nb"] for k, m in flat])):
            sec[k][m]["p_nb_holm_secondary"] = float(p)
        num.update(sec)
        lines += [f"### {name}: secondary comparisons against GCN-ST (Holm across {len(flat)} tests)", "",
                  table(["Comparison", "Metric", "GCN-ST", "Other", "Δ", "95% CI", "p (NB, Holm)"],
                        [[k.replace("_minus_gcn_st", "").upper(), NAMES[m], f"{sec[k][m]['mean_a']:.3f}",
                          f"{sec[k][m]['mean_b']:.3f}", s3(sec[k][m]["delta"]),
                          f"[{s3(sec[k][m]['ci_lo'])}, {s3(sec[k][m]['ci_hi'])}]",
                          pf(sec[k][m]["p_nb_holm_secondary"])] for k, m in flat]), ""]
    numbers[name] = num
    return bw, st_, mlp


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True, help="folder holding E1, E2, E3, E1_metadata, E1_removal")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    lines = ["# Detection results (RQ4, RQ5)", "",
             "Paired by (repeat, fold). CIs and main p-values: Nadeau-Bengio corrected t-test (approximate). "
             "Wilcoxon p-values unadjusted. TOST primary margin ±0.03 AUROC.", ""]
    numbers, keep = {}, {}
    for e in ("E1", "E2", "E3"):
        df = load(os.path.join(args.results, e))
        if df is not None:
            keep[e] = experiment_section(e, df, lines, numbers)

    mdf = load(os.path.join(args.results, "E1_metadata"))
    if mdf is not None and "E1" in keep:
        _, st_, mlp = keep["E1"]
        meta = {arm: paired(sel(mdf, arm, "stack_with_metadata"), ref, ["auroc", "ap"])
                for arm, ref in (("gcn", st_), ("mlp", mlp)) if ref is not None and sel(mdf, arm, "stack_with_metadata") is not None}
        flat = [(a, m) for a in meta for m in ("auroc", "ap")]
        for (a, m), p in zip(flat, holm([meta[a][m]["p_nb"] for a, m in flat])):
            meta[a][m]["p_nb_holm_family"] = float(p)
        numbers["E1_metadata_removed_minus_kept"] = meta
        lines += ["## E1: metadata control, metadata removed minus kept (stack CFGs)", "",
                  table(["Arm", "Metric", "Kept", "Removed", "Δ", "95% CI", "p (NB)", f"p (Holm, {len(flat)} tests)",
                         "Folds improved"],
                        [[a.upper(), NAMES[m], f"{meta[a][m]['mean_a']:.3f}", f"{meta[a][m]['mean_b']:.3f}",
                          s3(meta[a][m]["delta"]), f"[{s3(meta[a][m]['ci_lo'])}, {s3(meta[a][m]['ci_hi'])}]",
                          pf(meta[a][m]["p_nb"]), pf(meta[a][m]["p_nb_holm_family"]),
                          f"{meta[a][m]['folds_b_better']}/{meta[a][m]['n_folds']}"] for a, m in flat]), ""]

    rdf = load(os.path.join(args.results, "E1_removal"))
    if rdf is not None and "E1" in keep:
        _, st_, _ = keep["E1"]
        removal = edge_removal(rdf, st_)
        numbers["E1_edge_removal"] = removal
        lines += ["## E1: edge removal (RQ5), GCN on stack CFGs", "",
                  table(["Variant", "Edges removed", "AUROC", "Δ vs full stack CFG", "95% CI", "p (NB, Holm)"],
                        [[r["variant"], r["description"], f"{r['auroc']:.3f}", s3(r["delta"]),
                          f"[{s3(r['ci_lo'])}, {s3(r['ci_hi'])}]", pf(r["p_holm"])] for r in removal["vs_full"]]), "",
                  "Cross-block-edge removal minus matched random removal (same number of edges):", "",
                  table(["Fraction of cross-block edges", "Δ AUROC (cross-block − matched)", "95% CI", "p (NB, Holm)"],
                        [[f"{r['fraction']:.0%}", s3(r["delta"]), f"[{s3(r['ci_lo'])}, {s3(r['ci_hi'])}]",
                          pf(r["p_holm"])] for r in removal["return_vs_matched"]]), ""]
        figure3(removal, st_, args.out)

    open(os.path.join(args.out, "detection.md"), "w").write("\n".join(lines) + "\n")
    json.dump(numbers, open(os.path.join(args.out, "detection.json"), "w"), indent=1)
    if "E1" in keep and keep["E1"][0] is not None:
        bw, st_, mlp = keep["E1"]
        figure2(bw, st_, numbers["E1"]["gcn_st_minus_gcn_bw"], numbers["E1"].get("mlp_minus_gcn_st"), args.out)
    print("\n".join(lines))
    print(f"\nwrote {args.out}/detection.md, detection.json and figures")


def _parse_variant(name):
    """rand25 -> (random, 0.25); ret50 -> (return, 0.5); match50 -> (matched, 0.5)"""
    for prefix, mode in (("rand", "random"), ("ret", "return"), ("match", "matched")):
        if name.startswith(prefix):
            return mode, int(name[len(prefix):]) / 100
    return None, None


def edge_removal(rdf, full):
    vs_full = []
    variants = sorted(rdf.cfg.unique(), key=lambda n: (_parse_variant(n)[0] or "", _parse_variant(n)[1] or 0))
    for v in variants:
        d = sel(rdf, "gcn", v)
        mode, frac = _parse_variant(v)
        r = paired(full, d, ["auroc"])["auroc"]
        desc = {"random": f"{frac:.0%} of all edges", "return": f"{frac:.0%} of cross-block edges",
                "matched": f"other edges, as many as {frac:.0%} of cross-block edges"}.get(mode, v)
        vs_full.append(dict(variant=v, mode=mode, fraction=frac, description=desc, auroc=r["mean_b"],
                            delta=r["delta"], ci_lo=r["ci_lo"], ci_hi=r["ci_hi"], p=r["p_nb"]))
    for row, p in zip(vs_full, holm([r["p"] for r in vs_full])):
        row["p_holm"] = float(p)
    rvm = []
    for v in variants:
        mode, frac = _parse_variant(v)
        if mode == "return":
            m = f"match{int(round(frac * 100))}"
            if m in variants:
                r = paired(sel(rdf, "gcn", m), sel(rdf, "gcn", v), ["auroc"])["auroc"]
                rvm.append(dict(fraction=frac, delta=r["delta"], ci_lo=r["ci_lo"], ci_hi=r["ci_hi"], p=r["p_nb"]))
    for row, p in zip(rvm, holm([r["p"] for r in rvm])):
        row["p_holm"] = float(p)
    return {"vs_full": vs_full, "return_vs_matched": rvm}


def _style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": "#8f8e89", "xtick.color": "#52514e",
                         "ytick.color": "#52514e", "axes.labelcolor": "#52514e"})
    return plt


def figure2(bw, st_, res, vs_mlp, out):
    plt = _style()
    acc, dark, ink, grid = "#2a78d6", "#6f6e69", "#0b0b0b", "#e6e5e0"
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.2, 3.2), gridspec_kw={"width_ratios": [1, 1.25]})
    x, y = bw.auroc.values, st_.auroc.values
    lo, hi = min(x.min(), y.min()) - 0.03, max(x.max(), y.max()) + 0.03
    ax.plot([lo, hi], [lo, hi], color="#b8b7b1", lw=1, zorder=1)
    ax.scatter(x, y, s=22, color=acc, alpha=0.75, edgecolor="white", linewidth=0.6, zorder=2)
    ax.set_xlim(lo, hi); ax.set_ylim(lo, hi); ax.set_aspect("equal")
    ax.set_xlabel("AUROC, backward-scan CFGs"); ax.set_ylabel("AUROC, stack-resolved CFGs")
    ax.set_title(f"(a) {res['auroc']['folds_b_better']} of {len(x)} folds above the diagonal", loc="left",
                 fontsize=9.5, color=ink)
    ax.grid(True, color=grid, lw=0.6); ax.set_axisbelow(True)
    ys = np.arange(len(METRICS))[::-1]
    for off, comp, col, lab in [(0.16, res, acc, "GCN-ST − GCN-BW")]:
        d = np.array([comp[m]["delta"] for m in METRICS])
        lo_ = np.array([comp[m]["ci_lo"] for m in METRICS]); hi_ = np.array([comp[m]["ci_hi"] for m in METRICS])
        bx.errorbar(d, ys + off, xerr=[d - lo_, hi_ - d], fmt="o", ms=5, color=col, ecolor=col, elinewidth=1.4,
                    capsize=0, label=lab)
    if vs_mlp:
        dm = np.array([vs_mlp[m]["delta"] if m in vs_mlp else np.nan for m in METRICS])
        lo_ = np.array([vs_mlp[m]["ci_lo"] if m in vs_mlp else np.nan for m in METRICS])
        hi_ = np.array([vs_mlp[m]["ci_hi"] if m in vs_mlp else np.nan for m in METRICS])
        ok = ~np.isnan(dm)
        bx.errorbar(dm[ok], (ys - 0.16)[ok], xerr=[(dm - lo_)[ok], (hi_ - dm)[ok]], fmt="o", ms=5, color=dark,
                    ecolor=dark, elinewidth=1.4, capsize=0, label="MLP − GCN-ST")
    bx.axvline(0, color="#8f8e89", lw=1)
    bx.set_yticks(ys); bx.set_yticklabels([NAMES[m] for m in METRICS])
    bx.set_xlabel("Mean paired difference (95% CI)")
    bx.set_title(f"(b) Paired differences over {len(x)} folds (E1)", loc="left", fontsize=9.5, color=ink)
    bx.xaxis.grid(True, color=grid, lw=0.6); bx.set_axisbelow(True)
    bx.legend(frameon=False, fontsize=8, loc="lower right")
    fig.tight_layout(w_pad=2)
    fig.savefig(os.path.join(out, "fig2.png"), dpi=300); fig.savefig(os.path.join(out, "fig2.pdf"))
    plt.close(fig)


def figure3(removal, full, out):
    """(a) random removal of all edges; (b) cross-block edges vs matched other
    edges. Both panels: change in AUROC against the full stack CFG, 95% CI."""
    plt = _style()
    acc, dark, grid, ink = "#2a78d6", "#6f6e69", "#e6e5e0", "#0b0b0b"
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True,
                                 gridspec_kw={"width_ratios": [1.35, 1]})
    rows = removal["vs_full"]

    def pts(mode):
        return sorted((r["fraction"], r["delta"], r["ci_lo"], r["ci_hi"]) for r in rows if r["mode"] == mode)

    def draw(axis, p, x, col, label, marker="o"):
        if not p:
            return
        d = np.array([q[1] for q in p]); lo = np.array([q[2] for q in p]); hi = np.array([q[3] for q in p])
        axis.errorbar(x, d, yerr=[d - lo, hi - d], fmt=marker, ms=5, color=col, ecolor=col,
                      elinewidth=1.4, capsize=0, label=label)

    pr = pts("random")
    draw(ax, pr, [100 * q[0] for q in pr], dark, "random edges")
    ax.axhline(0, color="#8f8e89", lw=1)
    ax.set_xticks([100 * q[0] for q in pr]); ax.set_xticklabels([f"{100 * q[0]:.0f}%" for q in pr])
    ax.set_xlabel("Share of all edges removed")
    ax.set_ylabel("Change in AUROC vs full stack CFG")
    ax.set_title("(a) Random edges removed", loc="left", fontsize=9.5, color=ink)
    pt, pm = pts("return"), pts("matched")
    xs = np.arange(len(pt))
    draw(bx, pt, xs - 0.12, acc, "cross-block edges")
    draw(bx, pm, xs + 0.12, dark, "matched other edges", marker="s")
    bx.axhline(0, color="#8f8e89", lw=1)
    bx.set_xticks(xs); bx.set_xticklabels([f"{100 * q[0]:.0f}%" for q in pt])
    bx.set_xlim(-0.5, len(pt) - 0.5)
    bx.set_xlabel("Share of cross-block edges removed\n(matched: same number of other edges)")
    bx.set_title("(b) Cross-block edges vs matched", loc="left", fontsize=9.5, color=ink)
    bx.legend(frameon=False, fontsize=7.5, loc="upper right")
    for axis in (ax, bx):
        axis.yaxis.grid(True, color=grid, lw=0.6); axis.set_axisbelow(True)
    fig.tight_layout(w_pad=1.5)
    fig.savefig(os.path.join(out, "fig3.png"), dpi=300); fig.savefig(os.path.join(out, "fig3.pdf"))
    plt.close(fig)


if __name__ == "__main__":
    main()
