# RQ3: detection results

50 paired folds. CIs and p-values: Nadeau-Bengio corrected; Holm within each table; TOST margin ±0.03.

## Table 5. Detection metrics, mean ± SD over folds

| Arm | AUROC | AUPRC | F1 | Precision | Recall | Accuracy |
|---|---|---|---|---|---|---|
| GCN-BW | 0.801 ± 0.069 | 0.613 ± 0.105 | 0.436 ± 0.201 | 0.628 ± 0.201 | 0.368 ± 0.214 | 0.777 ± 0.050 |
| GCN-ST | 0.825 ± 0.065 | 0.650 ± 0.109 | 0.432 ± 0.209 | 0.657 ± 0.238 | 0.367 ± 0.234 | 0.780 ± 0.049 |
| MLP | 0.881 ± 0.054 | 0.731 ± 0.106 | 0.659 ± 0.136 | 0.734 ± 0.114 | 0.636 ± 0.206 | 0.837 ± 0.044 |

## Table 6. Paired differences, GCN-ST minus GCN-BW

| Metric | Δ mean | 95% CI | p (NB, Holm) | p (Wilcoxon) | Equivalent ±0.03? (p, Holm) | MDE80 | Folds ST better |
|---|---|---|---|---|---|---|---|
| AUROC | +0.024 | [−0.008, +0.056] | 0.83 | < 0.001 | no (1.00) | 0.046 | 40/50 |
| AUPRC | +0.038 | [−0.040, +0.116] | 1.00 | 0.002 | no (1.00) | 0.111 | 34/50 |
| F1 | −0.005 | [−0.278, +0.268] | 1.00 | 0.84 | no (1.00) | 0.388 | 24/50 |
| Precision | +0.029 | [−0.282, +0.341] | 1.00 | 0.17 | no (1.00) | 0.444 | 26/50 |
| Recall | −0.001 | [−0.313, +0.310] | 1.00 | 0.83 | no (1.00) | 0.443 | 19/50 |
| Accuracy | +0.003 | [−0.053, +0.060] | 1.00 | 0.63 | no (1.00) | 0.080 | 25/50 |

## No-edge baseline, MLP minus GCN-ST

| Metric | GCN-ST | MLP | Δ | 95% CI | p (NB, Holm) |
|---|---|---|---|---|---|
| AUROC | 0.825 | 0.881 | +0.056 | [+0.015, +0.097] | 0.05 |
| AUPRC | 0.650 | 0.731 | +0.081 | [−0.001, +0.163] | 0.27 |
| F1 | 0.432 | 0.659 | +0.227 | [−0.025, +0.480] | 0.31 |
| Precision | 0.657 | 0.734 | +0.077 | [−0.185, +0.339] | 0.56 |
| Recall | 0.367 | 0.636 | +0.268 | [−0.045, +0.581] | 0.31 |
| Accuracy | 0.780 | 0.837 | +0.057 | [−0.006, +0.120] | 0.31 |

## Metadata control: metadata removed minus metadata kept (stack CFGs)

| Arm | Metric | Kept | Removed | Δ | 95% CI | p (NB) | p (Holm, 4 tests) | Folds improved |
|---|---|---|---|---|---|---|---|---|
| GCN | AUROC | 0.777 | 0.825 | +0.048 | [+0.002, +0.093] | 0.04 | 0.16 | 47/50 |
| GCN | AUPRC | 0.583 | 0.650 | +0.067 | [−0.007, +0.141] | 0.08 | 0.16 | 44/50 |
| MLP | AUROC | 0.855 | 0.881 | +0.026 | [+0.000, +0.052] | 0.05 | 0.16 | 41/50 |
| MLP | AUPRC | 0.695 | 0.731 | +0.037 | [−0.018, +0.091] | 0.18 | 0.18 | 37/50 |
