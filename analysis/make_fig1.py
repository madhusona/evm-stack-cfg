"""
Figure 1 of the stack-resolver paper: (a) unresolved jump sites per resolver,
(b) recall of jump edges against the exhaustive reference.

    python analysis/make_fig1.py --counts results/edge_counts.json \
        --ground-truth results/reference/ground_truth.csv --corpus messiq --out results/analysis
"""
import argparse
import json
import os

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--counts", required=True, help="JSON written by count_edges.py")
    ap.add_argument("--ground-truth", required=True, help="ground_truth.csv written by modern/ground_truth.py")
    ap.add_argument("--corpus", default="messiq", help="corpus name used in ground_truth.py")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    counts = {os.path.basename(k.rstrip("/")): v for k, v in json.load(open(args.counts)).items()}
    gt = pd.read_csv(args.ground_truth).set_index("corpus").loc[args.corpus]

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": "#8f8e89", "xtick.color": "#52514e",
                         "ytick.color": "#52514e", "axes.labelcolor": "#52514e"})
    acc, grey, ink, sec = "#2a78d6", "#b8b7b1", "#0b0b0b", "#52514e"
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw={"width_ratios": [1.35, 1]})

    order = [("backward_L5", "L = 5"), ("backward_L10", "L = 10"), ("backward_L20", "L = 20"), ("stack", "Stack")]
    val = [counts[k]["unresolved"] for k, _ in order]
    sites = counts["stack"]["jump_sites"]
    a.bar([lab for _, lab in order], val, color=[grey, grey, grey, acc], width=0.6)
    top = max(val) * 1.15 or 1
    for x, v in enumerate(val):
        a.text(x, v + top * 0.02, f"{v:,}", ha="center", va="bottom", color=ink, fontsize=9,
               fontweight="bold" if x == 3 else "normal")
    a.set_ylim(0, top)
    a.set_ylabel(f"Unresolved jump sites (of {sites:,})")
    a.set_title(f"(a) Unresolved jumps, {counts['stack']['contracts']} runtime contracts", loc="left", fontsize=9.5,
                color=ink)
    a.text(1, -0.2, "backward scan", transform=a.get_xaxis_transform(), ha="center", va="top", color=sec, fontsize=8.5)
    a.plot([-0.3, 2.3], [-0.16, -0.16], transform=a.get_xaxis_transform(), clip_on=False, color=grey, lw=0.8)
    a.yaxis.grid(True, color="#e6e5e0", lw=0.6); a.set_axisbelow(True)

    rec = [gt["backward_recall_%"], gt["stack_recall_%"]]
    b.barh(["Backward L = 5", "Stack"], rec, color=[grey, acc], height=0.5)
    for y, v in enumerate(rec):
        b.text(v - 1.5, y, f"{v:.1f}%", ha="right", va="center", color="white" if y == 1 else ink, fontsize=9,
               fontweight="bold" if y == 1 else "normal")
    b.set_xlim(0, 100); b.set_xlabel("Recall of reference jump edges (%)")
    b.invert_yaxis()
    b.set_title("(b) Against exhaustive exploration", loc="left", fontsize=9.5, color=ink)
    b.xaxis.grid(True, color="#e6e5e0", lw=0.6); b.set_axisbelow(True)
    fig.tight_layout(w_pad=2.5)
    os.makedirs(args.out, exist_ok=True)
    fig.savefig(os.path.join(args.out, "fig1.png"), dpi=300); fig.savefig(os.path.join(args.out, "fig1.pdf"))
    print(f"precision: backward {gt['backward_precision_%']}%, stack {gt['stack_precision_%']}% "
          f"({int(gt['usable'])} contracts with a usable reference, {int(gt['reference_edges'])} reference edges)")
    print(f"wrote {args.out}/fig1.png")


if __name__ == "__main__":
    main()
