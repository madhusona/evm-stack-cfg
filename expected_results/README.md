# Reference outputs

Outputs of `SKIP_TRAINING=1 bash run_all.sh` with the v4 code (December 2026), kept so that a new run can be compared with them.
These steps are deterministic and must match exactly.

| File | From step | Content |
|---|---|---|
| `edge_counts.json` | 2 | edge counts and jump-site states per resolver (RQ1, RQ2) |
| `edge_counts_creation.json` | 3 | creation bytecode: why it is not used |
| `resolution_checks.json` | 4 | metadata jump sites, cross-block test, return-address provenance |
| `ground_truth.csv`, `ground_truth_contracts.csv`, `fig1.png` | 5 | independent reference: precision and recall per resolver; Figure 1 |

The detection results (RQ4, RQ5) of the canonical run (`PROTOCOL.md`, section 6) are in `canonical_2026-12-09/`, with its raw files and the checks done on them.

`v3_detection/` keeps the v3 detection outputs for the record only. They were produced with leaking folds, different seeds for the two GCN arms and a padded feature vector (CORRECTIONS.md items 9-11), and must not be cited.
