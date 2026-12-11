# Canonical detection run (PROTOCOL.md, section 6)

First author's laptop, 9 December 2026, `JOBS=4 bash run_all.sh` with the v4.1 code and the frozen folds.

- `detection/`: the raw files; every table and figure is computed from these:
  - one folder per experiment (E1, E2, E3, E1_metadata, E1_removal);
  - per-fold metrics, per-contract predictions, seeds, fold assignments;
  - `environment.json`, as recorded by the training process: Python 3.10.12, numpy 2.1.2, pandas 2.2.3, scikit-learn 1.5.2, torch 2.9.1+cu128, torch_geometric 2.5.3; scipy 1.15.3 (reported by the author from the same environment).
- `analysis/`: `detection.md`, `detection.json` and Fig. 2 as produced on the laptop. Fig. 3 was redrawn from the same files after the run, with the two-panel layout of the current `analyze_detection.py`.

**Repeat 0.** The first pass skipped repeat 0, because files from a one-epoch pipeline check were left in `results/`. Those files were deleted and the 12 repeat-0 jobs retrained under the protocol settings. The logs and the per-repeat means confirm that all ten repeats were trained with 60 epochs. Later versions record the training settings in every metrics row and refuse mixed settings.

**Checks done on these files:**

- 1,250 per-fold rows; every prediction uses the frozen folds;
- every contract is tested exactly once per repeat;
- GCN variants share their seed in each fold;
- AUROC and AP recomputed from the per-contract predictions equal the logged values;
- `ret100` (stack CFG minus all return edges) reproduces GCN-BW exactly, fold by fold and contract by contract.

**Rebuilding the tables on another machine** (`python analysis/analyze_detection.py --results expected_results/canonical_2026-12-09/detection --out /tmp/a`) reproduces `detection.md` exactly, except two unadjusted Wilcoxon p-values in the third decimal (scipy version). The protocol uses no Wilcoxon p-value for any decision.
