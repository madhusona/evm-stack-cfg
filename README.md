# Stack-Aware CFG Recovery for EVM Bytecode and Its Effect on Vulnerability Detection

Code and data for the paper by Madusudhanan B, R. Dhanalakshmi and G. Seetharaman
(Indian Institute of Information Technology Tiruchirappalli), in revision for *Automated Software Engineering*.

The repository contains:

- **`evm_cfg_plus.py`**: a single-file control-flow-graph extractor for EVM bytecode with three jump resolvers:
  - a fixed-window **backward scan**;
  - **stack**: abstract interpretation with a concrete-or-top value domain;
  - **stackset**: the same with bounded constant sets.

  The two abstract resolvers track the exact stack height, keep one abstract stack per entry height, treat underflow, overflow and undefined opcodes as exceptional halts, and label every jump site *resolved*, *partially resolved*, *unresolved* or *not reached*. The extractor removes the solc metadata record only when it parses as well-formed CBOR.
- **`reference/ground_truth.py`**: a bounded, merge-free abstract-state reference with its own disassembler and arithmetic; it shares no code with the extractor.
- **`detection/`** and **`analysis/`**: every script behind the paper's numbers, tables and figures.
- **`PROTOCOL.md`**: the evaluation protocol, frozen on 9 December 2026 before the detection models were retrained.

> **Corrections.** Earlier versions of this paper contained errors that were later found and fixed, including 20.4% duplicate leakage in cross-validation, different training seeds for the two GCN arms, and an extractor that could report a jump as resolved while missing a target. [CORRECTIONS.md](CORRECTIONS.md) lists every item and the script or test that checks it.

## CFG results reproduced by this repository (v4)

Data: 273 runtime contracts (73 reentrant), metadata record removed.

| Question | Result |
|---|---|
| RQ1: does a larger backward window help? | No improvement for L = 5, 10 and 20 on this corpus: the CFGs are bit-identical, each with 485 of 2,843 jump sites unresolved. |
| Why | Every one of the 485 targets is pushed in another block. 483 are return addresses pushed at a call site; 2 are continuation addresses pushed before a loop (`resolution_checks.json`, return provenance). |
| RQ2: stack resolver | All 2,843 sites resolved; none partially resolved or unreached. StackSet gives identical CFGs on this corpus. |
| RQ2: against the independent reference | Usable for 224 contracts (49 hit the 200,000-state cap), with 2,179 reference edges. Stack and StackSet agree with it exactly (precision and recall 100%); the backward scan has 100% precision and 81.6% recall. |
| Metadata | Left in, the record adds 469 non-existent blocks and 26 spurious jump sites in 21 contracts. The backward scan reports them as unresolved; the stack resolver as not reached. |
| Creation bytecode | Constructors reach none of the embedded runtime code: the stack resolver resolves the 301 constructor jumps and reaches none of the other 2,876 jump sites. |

## Detection results (canonical run, `expected_results/canonical_2026-12-09/`)

Mean AUROC over 50 folds (10 × 5 grouped cross-validation, 267 contracts; E2: 234):

| Arm | E1 | E2 | E3 |
|---|---|---|---|
| GCN, backward-scan CFG | 0.789 | 0.766 | 0.794 |
| GCN, stack CFG | 0.815 | 0.800 | 0.817 |
| MLP, no edges | 0.879 | 0.869 | 0.883 |
| Logistic regression, opcode histogram | 0.807 | 0.806 | 0.814 |

- **RQ4, stack vs backward.** The stack CFG is ahead by +0.023 to +0.035 AUROC (35-43 of 50 folds), but after Holm correction the difference is not statistically reliable in any experiment, and equivalence within ±0.03 is not shown either.
- **No-edge MLP vs GCN-ST.** The MLP is higher in all three experiments, significant after Holm correction for AUROC and AP.
- **RQ5, edge removal.** Removing edges changes AUROC by at most about 0.03 and no change is significant. Return-edge removal does not differ significantly from removing the same number of other edges. Removing all edges gives 0.876, close to the MLP.

Full tables: `expected_results/canonical_2026-12-09/analysis/detection.md`.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate     # or: conda create -n evmcfg python=3.11
pip install -r requirements.txt
python -m pytest -q tests                             # 32 tests, a few seconds

SKIP_TRAINING=1 bash run_all.sh   # a few minutes: all CFG experiments, Figure 1, protocol-data check
JOBS=4 bash run_all.sh            # adds the detection experiments: about 6-7 CPU-hours divided by JOBS
OUT=/tmp/check REPEATS=1 EXTRA_ARGS="--epochs 1" bash run_all.sh   # 2-minute check, in its own folder
```

Outputs go to `results/`; compare them with `expected_results/` (its README says what must match exactly).

## Phase 3: CFG fidelity on modern code and comparison with EtherSolve and EVM-LiSA

Protocol: `PROTOCOL.md`, Amendments 2 and 3 (Phase 3 frozen on 10 December 2026). Code: `phase3/`. Data: `data/phase3/`. The modern (Cancun) and Paris corpora and the deployed corpus are committed; the deployed corpus was fetched from Sourcify.

Results of the canonical run (laptop, 9–10 December 2026):
- `expected_results/phase3_2026-12-09/`: Amendment 2 (hand-built, legacy, modern and deployed corpora), with the EVM-LiSA files from before deviation D1 kept in `evmlisa_stage2/`;
- `expected_results/phase3_A3_2026-12-10/`: what Amendment 3 added (Paris corpora, StackSet and EVM-LiSA configuration variants), with the full report in `report/report.md`.

Deviations and observations found during the runs (D1, O1, O2, and a handling slip in the A3 run) are recorded in `PROTOCOL.md`, A2.7 and the A3 run record.

To reproduce Phase 3 from scratch, in a fresh folder:

```bash
pip install -r requirements-phase3.txt            # py-evm, for the dynamic traces; Java 11+ and Node.js are also needed
bash run_phase3.sh                                # builds EtherSolve and EVM-LiSA at the pinned commits, runs every corpus;
                                                  # report in phase3_results/report/report.md
```

The runner resumes when interrupted: it skips every contract already present in `phase3_results/`. So never copy result files from another run into `phase3_results/` unless they come from the same code version. To rebuild the report from stored results, merge the two `expected_results/phase3_*` folders into one folder and run `python -m phase3.evaluate --results <folder> --out <folder>/report`.

## Using the extractor on your own bytecode

```bash
# one contract (hex string or file), stack resolver, metadata removed
python evm_cfg_plus.py path/to/runtime.hex --resolver stack --strip-metadata --json-out cfg.json

# a folder of .hex / .txt files, bounded constant sets (recommended for Solidity >= 0.8)
python evm_cfg_plus.py --in-dir bytecode/ --out-dir cfgs/ --json --resolver stackset --k 16 --strip-metadata

# the backward scan with a 10-instruction window, for comparison
python evm_cfg_plus.py --in-dir bytecode/ --out-dir cfgs_bw/ --json --resolver backward --L 10 --strip-metadata
```

Give it **runtime** bytecode (`solc --bin-runtime`, or `eth_getCode` for a deployed contract); `0x` prefixes are accepted.
The JSON output lists:

- `blocks`, with their instructions;
- `edges`, each of kind jump, cond_true, cond_false, fallthrough, terminal, or an `unresolved` marker;
- `jump_sites`, each with its state, targets, any invalid constant targets, and whether a JUMPI condition is constant;
- `analysis`, with exception counts, cap flags and `possibly_incomplete`.

A CFG flagged `possibly_incomplete` may miss edges behind a jump whose target the analysis could not determine.

## Repository layout

| Path | Content |
|---|---|
| `evm_cfg_plus.py` | the extractor (disassembler, block splitter, three resolvers, metadata parsing, JSON/DOT output) |
| `reference/ground_truth.py` | independent reference; precision and recall per resolver |
| `analysis/count_edges.py` | edge counts, jump-site states, identical-CFG check (RQ1) |
| `analysis/check_resolution.py` | metadata jump sites, cross-block test and return-address provenance |
| `analysis/make_protocol_data.py` | builds `data/protocol/` (exclusions, E1-E3 groups) from the data alone |
| `analysis/make_fig1.py`, `analysis/analyze_detection.py` | Figure 1; detection tables, Figures 2 and 3 |
| `detection/` | features, GCN/MLP models, grouped cross-validation, logistic-regression baseline, edge removal, statistics |
| `PROTOCOL.md` | frozen evaluation protocol |
| `run_all.sh` | runs everything in order |
| `data/hex/`, `data/labels.csv` | the 273 runtime bytecodes; `contract,label` (1 = reentrant) |
| `data/protocol/` | frozen exclusions and experiment groups |
| `data/sourcecode/`, `data/manifest.csv` | Solidity sources and the contract and compiler behind each bytecode (`data/README.md`) |
| `data/creation/` | creation bytecode of the earlier 301-contract set, kept to show why it is not used |
| `CORRECTIONS.md` | errors in earlier versions and how they were fixed |
| `expected_results/` | outputs of a reference run |
| `tests/` | unit tests |

## Data

The contracts are the curated reentrancy subset of the
[Messi-Q Smart Contract Dataset](https://github.com/Messi-Q/Smart-Contract-Dataset), 273 contracts after excluding
28 with compilation problems or ambiguous labels. They were compiled to runtime bytecode with `--bin-runtime` and the optimizer off:
270 with solc 0.4.25, and one each with 0.4.24, 0.4.21 and 0.4.18-0.4.20. After metadata removal the 273 bytecodes are
236 distinct ones (27 duplicate groups, 64 contracts); two groups carry both labels, and their six contracts are
excluded from detection (`data/protocol/excluded.csv`).

## Citation

If you use this code, please cite the paper (details to be added on publication).
