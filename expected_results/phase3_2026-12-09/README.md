# Canonical Phase 3 run (PROTOCOL.md, Amendment 2, A2.7)

Laptop, 9 December 2026. Stage 2 with v5.2 for every tool, then EVM-LiSA
rerun with v5.3 after deviation D1. `evmlisa_stage2/` keeps the stage 2
EVM-LiSA files for the comparison (`python -m phase3.compare_evmlisa`).

- `report/`: report.md and report.json (`python -m phase3.evaluate`); the
  post hoc diagnostic O1 needs `tools/<corpus>/_stripped/`, which is rebuilt by
  `python -m phase3.tools` and is not stored here.
- `reference/`, `dynamic/`, `tools/<corpus>/<tool>.json`: per-contract outputs.
- `raw/` tool outputs and `_stripped/` inputs are not stored.
