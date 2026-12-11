# Detection results (RQ4, RQ5)

Paired by (repeat, fold). CIs and main p-values: Nadeau-Bengio corrected t-test (approximate). Wilcoxon p-values unadjusted. TOST primary margin ±0.03 AUROC.

## E1

### E1: detection metrics, mean ± SD over folds

| Arm | Folds | AUROC | AP | F1 | Precision | Recall | Accuracy |
|---|---|---|---|---|---|---|---|
| GCN-BW | 50 | 0.789 ± 0.075 | 0.608 ± 0.125 | 0.405 ± 0.238 | 0.534 ± 0.309 | 0.367 ± 0.256 | 0.768 ± 0.059 |
| GCN-ST | 50 | 0.815 ± 0.065 | 0.638 ± 0.117 | 0.462 ± 0.211 | 0.593 ± 0.245 | 0.434 ± 0.252 | 0.773 ± 0.059 |
| MLP (no edges) | 50 | 0.879 ± 0.053 | 0.756 ± 0.097 | 0.632 ± 0.151 | 0.730 ± 0.176 | 0.600 ± 0.210 | 0.830 ± 0.050 |
| LogReg (opcode histogram) | 50 | 0.807 ± 0.066 | 0.637 ± 0.110 | 0.559 ± 0.135 | 0.582 ± 0.142 | 0.556 ± 0.159 | 0.776 ± 0.061 |

### E1: primary comparison, GCN-ST minus GCN-BW (Holm across 6 metrics)

| Metric | Δ mean | 95% CI | p (NB, Holm) | p (Wilcoxon, unadjusted) | TOST ±0.03 p (unadj.) | TOST ±0.03 p (Holm) | MDE80 | Folds ST better |
|---|---|---|---|---|---|---|---|---|
| AUROC | +0.027 | [−0.015, +0.068] | 1.00 | < 0.001 | 0.44 | 1.00 | 0.059 | 35/50 |
| AP | +0.030 | [−0.051, +0.112] | 1.00 | 0.01 | 0.50 | 1.00 | 0.116 | 32/50 |
| F1 | +0.057 | [−0.111, +0.225] | 1.00 | 0.03 | 0.63 | 1.00 | 0.239 | 27/50 |
| Precision | +0.059 | [−0.240, +0.359] | 1.00 | 0.61 | 0.58 | 1.00 | 0.426 | 22/50 |
| Recall | +0.067 | [−0.089, +0.223] | 1.00 | 0.008 | 0.68 | 1.00 | 0.222 | 27/50 |
| Accuracy | +0.005 | [−0.048, +0.059] | 1.00 | 0.44 | 0.18 | 1.00 | 0.076 | 22/50 |

TOST on AUROC at other margins (unadjusted p): ±0.01: 0.79, ±0.02: 0.63, ±0.03: 0.44, ±0.05: 0.13

### E1: secondary comparisons against GCN-ST (Holm across 4 tests)

| Comparison | Metric | GCN-ST | Other | Δ | 95% CI | p (NB, Holm) |
|---|---|---|---|---|---|---|
| MLP | AUROC | 0.815 | 0.879 | +0.063 | [+0.020, +0.107] | 0.02 |
| MLP | AP | 0.638 | 0.756 | +0.118 | [+0.027, +0.210] | 0.04 |
| LOGREG | AUROC | 0.815 | 0.807 | −0.008 | [−0.067, +0.052] | 1.00 |
| LOGREG | AP | 0.638 | 0.637 | −0.001 | [−0.111, +0.109] | 1.00 |

## E2

### E2: detection metrics, mean ± SD over folds

| Arm | Folds | AUROC | AP | F1 | Precision | Recall | Accuracy |
|---|---|---|---|---|---|---|---|
| GCN-BW | 50 | 0.766 ± 0.072 | 0.563 ± 0.118 | 0.279 ± 0.219 | 0.461 ± 0.333 | 0.230 ± 0.213 | 0.762 ± 0.044 |
| GCN-ST | 50 | 0.800 ± 0.064 | 0.589 ± 0.100 | 0.355 ± 0.219 | 0.564 ± 0.294 | 0.309 ± 0.236 | 0.775 ± 0.042 |
| MLP (no edges) | 50 | 0.869 ± 0.055 | 0.727 ± 0.111 | 0.582 ± 0.134 | 0.725 ± 0.170 | 0.523 ± 0.172 | 0.822 ± 0.049 |
| LogReg (opcode histogram) | 50 | 0.806 ± 0.055 | 0.606 ± 0.090 | 0.541 ± 0.115 | 0.577 ± 0.113 | 0.527 ± 0.149 | 0.784 ± 0.048 |

### E2: primary comparison, GCN-ST minus GCN-BW (Holm across 6 metrics)

| Metric | Δ mean | 95% CI | p (NB, Holm) | p (Wilcoxon, unadjusted) | TOST ±0.03 p (unadj.) | TOST ±0.03 p (Holm) | MDE80 | Folds ST better |
|---|---|---|---|---|---|---|---|---|
| AUROC | +0.035 | [+0.004, +0.065] | 0.16 | < 0.001 | 0.62 | 1.00 | 0.043 | 43/50 |
| AP | +0.026 | [−0.050, +0.102] | 1.00 | 0.01 | 0.46 | 1.00 | 0.108 | 34/50 |
| F1 | +0.077 | [−0.045, +0.198] | 0.96 | < 0.001 | 0.78 | 1.00 | 0.173 | 32/50 |
| Precision | +0.103 | [−0.210, +0.417] | 1.00 | 0.02 | 0.68 | 1.00 | 0.446 | 25/50 |
| Recall | +0.079 | [−0.041, +0.200] | 0.96 | < 0.001 | 0.79 | 1.00 | 0.172 | 27/50 |
| Accuracy | +0.013 | [−0.018, +0.044] | 1.00 | 0.003 | 0.14 | 0.85 | 0.044 | 27/50 |

TOST on AUROC at other margins (unadjusted p): ±0.01: 0.95, ±0.02: 0.83, ±0.03: 0.62, ±0.05: 0.16

### E2: secondary comparisons against GCN-ST (Holm across 4 tests)

| Comparison | Metric | GCN-ST | Other | Δ | 95% CI | p (NB, Holm) |
|---|---|---|---|---|---|---|
| MLP | AUROC | 0.800 | 0.869 | +0.069 | [+0.023, +0.116] | 0.02 |
| MLP | AP | 0.589 | 0.727 | +0.138 | [+0.045, +0.231] | 0.02 |
| LOGREG | AUROC | 0.800 | 0.806 | +0.006 | [−0.056, +0.068] | 1.00 |
| LOGREG | AP | 0.589 | 0.606 | +0.017 | [−0.097, +0.131] | 1.00 |

## E3

### E3: detection metrics, mean ± SD over folds

| Arm | Folds | AUROC | AP | F1 | Precision | Recall | Accuracy |
|---|---|---|---|---|---|---|---|
| GCN-BW | 50 | 0.794 ± 0.070 | 0.613 ± 0.091 | 0.419 ± 0.250 | 0.545 ± 0.268 | 0.384 ± 0.270 | 0.773 ± 0.058 |
| GCN-ST | 50 | 0.817 ± 0.073 | 0.641 ± 0.121 | 0.478 ± 0.213 | 0.597 ± 0.209 | 0.462 ± 0.258 | 0.775 ± 0.059 |
| MLP (no edges) | 50 | 0.883 ± 0.056 | 0.775 ± 0.089 | 0.616 ± 0.182 | 0.741 ± 0.164 | 0.584 ± 0.216 | 0.825 ± 0.063 |
| LogReg (opcode histogram) | 50 | 0.814 ± 0.081 | 0.636 ± 0.143 | 0.621 ± 0.121 | 0.650 ± 0.160 | 0.623 ± 0.135 | 0.798 ± 0.080 |

### E3: primary comparison, GCN-ST minus GCN-BW (Holm across 6 metrics)

| Metric | Δ mean | 95% CI | p (NB, Holm) | p (Wilcoxon, unadjusted) | TOST ±0.03 p (unadj.) | TOST ±0.03 p (Holm) | MDE80 | Folds ST better |
|---|---|---|---|---|---|---|---|---|
| AUROC | +0.023 | [−0.016, +0.063] | 1.00 | < 0.001 | 0.37 | 1.00 | 0.056 | 38/50 |
| AP | +0.028 | [−0.066, +0.122] | 1.00 | 0.02 | 0.48 | 1.00 | 0.134 | 32/50 |
| F1 | +0.059 | [−0.153, +0.272] | 1.00 | 0.009 | 0.61 | 1.00 | 0.302 | 31/50 |
| Precision | +0.051 | [−0.249, +0.352] | 1.00 | 0.27 | 0.56 | 1.00 | 0.427 | 22/50 |
| Recall | +0.078 | [−0.131, +0.287] | 1.00 | 0.001 | 0.68 | 1.00 | 0.297 | 27/50 |
| Accuracy | +0.002 | [−0.060, +0.064] | 1.00 | 0.64 | 0.18 | 1.00 | 0.088 | 22/50 |

TOST on AUROC at other margins (unadjusted p): ±0.01: 0.75, ±0.02: 0.57, ±0.03: 0.37, ±0.05: 0.09

### E3: secondary comparisons against GCN-ST (Holm across 4 tests)

| Comparison | Metric | GCN-ST | Other | Δ | 95% CI | p (NB, Holm) |
|---|---|---|---|---|---|---|
| MLP | AUROC | 0.817 | 0.883 | +0.066 | [+0.028, +0.103] | 0.003 |
| MLP | AP | 0.641 | 0.775 | +0.134 | [+0.051, +0.218] | 0.007 |
| LOGREG | AUROC | 0.817 | 0.814 | −0.002 | [−0.062, +0.057] | 1.00 |
| LOGREG | AP | 0.641 | 0.636 | −0.005 | [−0.119, +0.110] | 1.00 |

## E1: metadata control, metadata removed minus kept (stack CFGs)

| Arm | Metric | Kept | Removed | Δ | 95% CI | p (NB) | p (Holm, 4 tests) | Folds improved |
|---|---|---|---|---|---|---|---|---|
| GCN | AUROC | 0.770 | 0.815 | +0.045 | [−0.008, +0.099] | 0.10 | 0.38 | 45/50 |
| GCN | AP | 0.578 | 0.638 | +0.060 | [−0.011, +0.130] | 0.10 | 0.38 | 41/50 |
| MLP | AUROC | 0.854 | 0.879 | +0.025 | [−0.005, +0.055] | 0.11 | 0.38 | 41/50 |
| MLP | AP | 0.712 | 0.756 | +0.044 | [−0.020, +0.108] | 0.18 | 0.38 | 39/50 |

## E1: edge removal (RQ5), GCN on stack CFGs

| Variant | Edges removed | AUROC | Δ vs full stack CFG | 95% CI | p (NB, Holm) |
|---|---|---|---|---|---|
| match25 | other edges, as many as 25% of cross-block edges | 0.816 | +0.001 | [−0.016, +0.018] | 1.00 |
| match50 | other edges, as many as 50% of cross-block edges | 0.809 | −0.006 | [−0.043, +0.031] | 1.00 |
| match100 | other edges, as many as 100% of cross-block edges | 0.811 | −0.004 | [−0.047, +0.039] | 1.00 |
| rand10 | 10% of all edges | 0.809 | −0.006 | [−0.051, +0.038] | 1.00 |
| rand25 | 25% of all edges | 0.802 | −0.014 | [−0.070, +0.043] | 1.00 |
| rand50 | 50% of all edges | 0.814 | −0.002 | [−0.072, +0.068] | 1.00 |
| rand75 | 75% of all edges | 0.823 | +0.008 | [−0.045, +0.061] | 1.00 |
| rand100 | 100% of all edges | 0.876 | +0.061 | [+0.017, +0.105] | 0.08 |
| ret25 | 25% of cross-block edges | 0.810 | −0.006 | [−0.020, +0.009] | 1.00 |
| ret50 | 50% of cross-block edges | 0.784 | −0.032 | [−0.058, −0.005] | 0.20 |
| ret100 | 100% of cross-block edges | 0.789 | −0.027 | [−0.068, +0.015] | 1.00 |

Cross-block-edge removal minus matched random removal (same number of edges):

| Fraction of cross-block edges | Δ AUROC (cross-block − matched) | 95% CI | p (NB, Holm) |
|---|---|---|---|
| 25% | −0.006 | [−0.025, +0.013] | 0.92 |
| 50% | −0.025 | [−0.072, +0.022] | 0.85 |
| 100% | −0.023 | [−0.085, +0.039] | 0.92 |

