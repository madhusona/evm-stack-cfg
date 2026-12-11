# Stack-Aware CFG Recovery for EVM Bytecode

Code and data for the paper *Stack-Aware CFG Recovery for EVM Bytecode: An Empirical Study of Fidelity Across Compiler Targets and Its Effect on Vulnerability Detection* (Madusudhanan B, Dhanalakshmi R and Seetharaman G; under review at *Automated Software Engineering*).

The repository contains:

- a control-flow-graph (CFG) extractor for Ethereum Virtual Machine (EVM) bytecode with three jump resolvers;
- the evaluation used in the paper:
  - an independent reference for CFG fidelity, 30 hand-built test programs and dynamic traces;
  - a comparison with EtherSolve and EVM-LiSA;
  - a reentrancy-detection study with graph neural networks.

Every number, table and figure in the paper can be regenerated from this repository.

## The extractor

`evm_cfg_plus.py` is a single file that needs only the Python standard library (3.9+). It disassembles runtime bytecode (all opcodes up to Cancun, including PUSH0, MCOPY, TLOAD, TSTORE, BLOBHASH and BLOBBASEFEE), splits it into basic blocks and resolves jump targets with one of three resolvers:

| Resolver | Method |
|---|---|
| `backward` | Looks back at most *L* instructions from each JUMP or JUMPI for the nearest PUSH (default *L* = 5). Fast, but cannot resolve a target pushed in another block, such as the return address of an internal function. |
| `stack` | Abstract interpretation of the operand stack with one constant per slot. Exact stack heights, one abstract stack per block and entry height; underflow, overflow and undefined opcodes are exceptional halts. |
| `stackset` | The same analysis with a bounded set of up to *k* constants per slot (default *k* = 16), so a shared helper function keeps all its return addresses. Recommended for Solidity 0.8 and later. |

Every jump site is labelled *resolved*, *partially resolved*, *unresolved* or *not reached*, and a CFG is flagged `possibly_incomplete` when a target could not be determined. The solc metadata record at the end of the runtime code is removed only when it parses as a well-formed CBOR record.

### Usage

Give it **runtime** bytecode (`solc --bin-runtime`, or `eth_getCode` for a deployed contract), as a hex string or a file; a `0x` prefix is accepted.

```bash
# one contract, stack resolver, metadata removed
python evm_cfg_plus.py path/to/runtime.hex --resolver stack --strip-metadata --json-out cfg.json

# a folder of .hex / .txt files, bounded constant sets
python evm_cfg_plus.py --in-dir bytecode/ --out-dir cfgs/ --json --resolver stackset --k 16 --strip-metadata

# the backward scan with a 10-instruction window, and Graphviz output
python evm_cfg_plus.py --in-dir bytecode/ --out-dir cfgs_bw/ --json --dot --resolver backward --L 10 --strip-metadata
```

The JSON output contains:

- `blocks`, with their instructions;
- `edges`, each of kind `jump`, `cond_true`, `cond_false`, `fallthrough` or `terminal`, or an `unresolved` marker;
- `jump_sites`, each with its state, its targets, any constant target that is not a JUMPDEST, and whether a JUMPI condition is constant;
- `analysis`, with exception counts, cap flags and `possibly_incomplete`.

## Installation

```bash
python -m venv .venv && source .venv/bin/activate      # Python 3.10 or later for the experiments
pip install -r requirements.txt                        # numpy, pandas, scipy, scikit-learn, matplotlib, PyTorch, PyTorch Geometric
pip install -r requirements-phase3.txt                 # py-evm, only for the dynamic traces
python -m pytest -q tests                              # 38 tests; the py-evm test is skipped without py-evm
```

The tool comparison also needs Java 11 or later and git. Node.js and npm are needed only to recompile the modern corpus.

## Reproducing the experiments

### Legacy corpus and detection (RQ1, RQ4, RQ5)

```bash
SKIP_TRAINING=1 bash run_all.sh     # CFG experiments, Figure 1, protocol-data check: a few minutes
JOBS=4 bash run_all.sh              # adds the detection experiments: about 6-7 CPU-hours divided by JOBS
```

Outputs go to `results/`. Finished training jobs are skipped when the script is run again.

### Modern and deployed code, and the tool comparison (RQ2, RQ3)

```bash
bash run_phase3.sh                  # report in phase3_results/report/report.md
```

The script builds EtherSolve (commit 59fe4412) and EVM-LiSA (commit 9b14bebe), then:

- computes the reference;
- records dynamic traces;
- runs every tool on every corpus with a limit of 300 s and 8 GB per contract.

Useful options:

| Option | Effect |
|---|---|
| `JOBS=4` | analyse contracts in parallel (timings are cleanest with the default, 1) |
| `SKIP_EVMLISA=1` | leave out EVM-LiSA, whose build needs Gradle and Maven Central |
| `STOP_AFTER_HANDBUILT=1` | build the tools and run only the 30 hand-built programs |
| `TIMEOUT=600` | change the per-contract time limit |

The runner skips every contract already present in `phase3_results/`, so it can be stopped and restarted. Start in a fresh folder when the code changes.

### Paper figures

`run_all.sh` draws Figure 1 and the detection figures (Figures 3 and 4) and tables into `results/analysis/`. Figure 2 is drawn from the fidelity report:

```bash
python analysis/make_fig_phase3.py --report phase3_results/report/report.json --out results/analysis
```

## Results at a glance

The stored outputs of the reference run are in `expected_results/`: `phase3_2026-12-09/` and `phase3_A3_2026-12-10/` (fidelity and tool comparison, full report in `phase3_A3_2026-12-10/report/report.md`) and `canonical_2026-12-09/` (detection, tables in `analysis/detection.md`).

**Legacy corpus** (273 contracts, solc 0.4.x). The backward scan leaves 485 of 2,843 jump sites unresolved for windows of 5, 10 and 20 instructions; every one is a target pushed in another block. Against the reference (224 usable contracts, 2,179 edges), `stack` and `stackset` reach 100% recall at 100% precision, and the backward scan 81.6% recall.

**Modern and deployed code.** Recall of reference jump edges, in %:

| Tool | Cancun, opt. off | Cancun, opt. on | Cancun, via-IR | Deployed |
|---|---|---|---|---|
| backward (*L* = 5) | 62.4 | 72.2 | 84.8 | 66.0 |
| stack | 55.1 | 59.8 | 88.4 | 41.7 |
| stackset (*k* = 16) | 94.7 | 98.5 | 99.1 | 66.9 |
| EtherSolve | 6.6 | 13.1 | 2.8 | 9.6 |
| EVM-LiSA (default) | 83.8 | 90.4 | 96.5 | 77.5 |

Notes on this table:

- **Precision.** `stackset` is 91.9–100% precise, the other tools 95–100%.
- **EtherSolve.** Its low recall on Cancun code is associated with opcodes it cannot decode, particularly PUSH0. On the same contracts compiled for EVM version Paris it reaches 100% with the optimizer off and on.
- **Deployed corpus.** The reference is usable for only 32 contracts, and the bootstrap intervals overlap, so these figures do not rank the tools.

**Detection** (reentrancy, 267 contracts, 10 × 5 grouped cross-validation). Mean AUROC:

| Model | E1 | E2 | E3 |
|---|---|---|---|
| GCN, backward-scan CFG | 0.789 | 0.766 | 0.794 |
| GCN, stack CFG | 0.815 | 0.800 | 0.817 |
| MLP, no edges | 0.879 | 0.869 | 0.883 |
| Logistic regression, opcode histogram | 0.807 | 0.806 | 0.814 |

The difference between the two GCNs is not statistically reliable after correction for multiple comparisons, and equivalence is not shown either. The model without edges is significantly better than either GCN.

## Data

| Corpus | Contents | Location |
|---|---|---|
| Legacy | 273 runtime bytecodes (73 reentrant) from the curated reentrancy subset of the [Messi-Q Smart Contract Dataset](https://github.com/Messi-Q/Smart-Contract-Dataset), compiled with solc 0.4.x, optimizer off; sources, labels and the compiler of each contract | `data/hex/`, `data/labels.csv`, `data/sourcecode/`, `data/manifest.csv` |
| Legacy, creation code | creation bytecode of an earlier 301-contract set, kept to show why creation code is not used | `data/creation/` |
| Modern | 100 contracts from OpenZeppelin Contracts v5.4.0 and solmate, compiled with solc 0.8.28 for Cancun (optimizer off, on, via-IR) and for Paris (97 contracts) | `data/phase3/modern/`, `data/phase3/modern_paris/` |
| Deployed | 100 verified Ethereum mainnet contracts from Sourcify (solc 0.8.24–0.8.39) | `data/phase3/deployed/` |
| Hand-built | 30 small programs with known edges, assembled by the code | `phase3/handbuilt.py` |

Detection uses the legacy corpus less six contracts whose stripped bytecode is identical to a contract with the other label. The frozen exclusions, experiment groups and fold assignments are in `data/protocol/`.

## Repository layout

| Path | Content |
|---|---|
| `evm_cfg_plus.py` | the extractor |
| `reference/ground_truth.py` | the independent reference: bounded, merge-free exploration of abstract stack states, with its own disassembler, opcode table and arithmetic (it shares only the input functions `load_bytecode` and `strip_solc_metadata` with the extractor) |
| `analysis/` | edge counts, resolution checks, protocol data, figures and detection tables |
| `detection/` | features, GCN, MLP and logistic-regression models, grouped cross-validation, edge removal, statistics |
| `phase3/` | hand-built programs, corpus builders, dynamic traces, external-tool runners and adapters, evaluation |
| `run_all.sh`, `run_phase3.sh` | the two experiment pipelines |
| `PROTOCOL.md` | the evaluation protocol, fixed before the runs, with its dated amendments |
| `data/` | all inputs (see above) |
| `expected_results/` | stored outputs of the reference run |
| `tests/` | unit tests |

## Citation

The paper is under review. Until it is published, please cite this repository:

```bibtex
@misc{madusudhanan2026stackaware,
  author = {B, Madusudhanan and R, Dhanalakshmi and G, Seetharaman},
  title  = {Stack-Aware {CFG} Recovery for {EVM} Bytecode: An Empirical Study of Fidelity Across Compiler Targets and Its Effect on Vulnerability Detection},
  year   = {2026},
  note   = {Code and data, release v6.4}
}
```
