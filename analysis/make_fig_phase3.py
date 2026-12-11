"""
Figure 3 of the paper: recall of jump edges against the independent reference,
per corpus and tool, pooled over contracts with a usable reference, with the
95% contract-level bootstrap interval (PROTOCOL.md, A2.5 and A3.D).

    python analysis/make_fig_phase3.py \
        --report expected_results/phase3_A3_2026-12-10/report/report.json --out results/analysis

Writes fig3_recall.pdf and fig3_recall.png. EtherSolve points that rest on
fewer contracts than the corpus's usable reference (it rejects most via-IR
code) are drawn open; the caption gives their n.
"""
import argparse
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

CORPORA = [("legacy", "Legacy"), ("modern_off", "Off"), ("modern_opt", "Opt"), ("modern_ir", "Via-IR"),
           ("paris_off", "Off"), ("paris_opt", "Opt"), ("paris_ir", "Via-IR"), ("deployed", "Deployed")]
GROUPS = [(1, 3, "Modern, Cancun"), (4, 6, "Modern, Paris (post hoc)")]
# Focal series (StackSet) saturated; comparators muted; marker shapes keep them apart without colour.
TOOLS = [("backward", "Backward scan (L = 5)", "#9b9a95", "v"),
         ("stack", "Stack (constant domain)", "#7f9fbf", "s"),
         ("stackset", "StackSet (k = 16)", "#1f5fbf", "o"),
         ("ethersolve", "EtherSolve", "#c2875a", "D"),
         ("evmlisa", "EVM-LiSA (default)", "#6f9f78", "^")]


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9,
        "legend.fontsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
        "axes.spines.top": False, "axes.spines.right": False, "xtick.direction": "out",
        "ytick.direction": "out", "legend.frameon": False, "savefig.dpi": 400, "savefig.bbox": "tight",
        "pdf.fonttype": 42, "ps.fonttype": 42})


def draw(report):
    style()
    fig, ax = plt.subplots(figsize=(7.2, 3.3))
    width = 0.15
    for j, (tool, label, colour, marker) in enumerate(TOOLS):
        for i, (corpus, _) in enumerate(CORPORA):
            r = report[corpus]
            v = r["tools"][tool]["reference_all_ok"]
            if v["recall_%"] is None:
                continue
            x = i + (j - 2) * width
            lo, hi = v["recall_bootstrap_95_%"]
            partial = v["contracts"] < r["reference_usable"]
            ax.plot([x, x], [lo, hi], color=colour, lw=1.1, zorder=2, solid_capstyle="butt")
            ax.plot(x, v["recall_%"], marker=marker, ms=5 if tool == "stackset" else 4.2,
                    mfc="white" if partial else colour, mec=colour, mew=1.1, ls="none", zorder=3,
                    label=label if i == 0 else None)
    ax.set_xticks(range(len(CORPORA)))
    ax.set_xticklabels([f"{name}\nn = {report[c]['reference_usable']}" for c, name in CORPORA])
    ax.set_xlim(-0.55, len(CORPORA) - 0.45)
    ax.set_ylim(0, 104)
    ax.set_ylabel("Recall of reference jump edges (%)")
    for k in (0.5, 3.5, 6.5):
        ax.axvline(k, color="#d8d7d2", lw=0.8, zorder=0)
    for a, b, text in GROUPS:
        ax.annotate(text, xy=((a + b) / 2, 0), xycoords=("data", "axes fraction"), xytext=(0, -30),
                    textcoords="offset points", ha="center", va="top", fontsize=8, color="#52514e")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=5, handletextpad=0.3, columnspacing=1.0,
              borderaxespad=0.3)
    return fig


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", required=True, help="report.json written by phase3/evaluate.py")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    fig = draw(json.load(open(args.report)))
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(args.out, f"fig3_recall.{ext}"))
    print(f"wrote {args.out}/fig3_recall.pdf and .png")


if __name__ == "__main__":
    main()
