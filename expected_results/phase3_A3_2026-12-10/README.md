# Canonical Amendment 3 results (PROTOCOL.md, Amendment 3)

Laptop, 10 December 2026: v6.0 (Paris corpus and configuration variants) and
v6.1 (A3.D: variants on the hand-built programs). Only the files that
Amendment 3 added are stored here; the Amendment 2 files are in
`../phase3_2026-12-09/`. Together the two folders make up the full Phase 3
results. To rebuild the report, merge them into one results folder and run
`python -m phase3.evaluate`.

- `report/`: report.md and report.json over all Phase 3 results (the
  Amendment 2 tables are identical to `../phase3_2026-12-09/report/`).
- `reference/`, `dynamic/`, `tools/paris_*`: the Paris corpora.
- `tools/<corpus>/`: the StackSet (k4, k64) and EVM-LiSA (l16, l64, h64_l20)
  variants.
