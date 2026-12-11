#!/usr/bin/env bash
# Reproduce every number, table and figure of the revised paper under the
# frozen protocol in PROTOCOL.md. Run from the repository root:
#
#     bash run_all.sh                 # everything
#     SKIP_TRAINING=1 bash run_all.sh # CFG experiments only (a few minutes)
#     JOBS=4 bash run_all.sh          # training jobs in parallel (default: number of CPUs)
#
# Inputs:  data/hex (273 runtime bytecodes), data/creation, data/labels.csv,
#          data/sourcecode, data/protocol (frozen; regenerated and compared in step 5)
# Outputs: results/
# Training (step 7) fits 1,100 small neural models and 150 logistic
# regressions: about 6-7 CPU-hours, divided by JOBS. Finished jobs are
# skipped when the script is run again.
set -euo pipefail

PY=${PY:-python}
HEX=${HEX:-data/hex}
LABELS=${LABELS:-data/labels.csv}
OUT=${OUT:-results}
CFG=$OUT/cfg
DET=$OUT/detection
JOBS=${JOBS:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 2)}
REPEATS=${REPEATS:-10}        # protocol: 10 (lower values only for quick checks)
EXTRA_ARGS=${EXTRA_ARGS:-}    # e.g. "--epochs 1" for a quick check of the machinery
if [ -n "$EXTRA_ARGS" ] && [ "$OUT" = "results" ]; then
  echo "EXTRA_ARGS changes the protocol: write the check elsewhere, e.g. OUT=/tmp/check"; exit 1
fi
mkdir -p "$CFG" "$DET"

echo "== 1. Build CFGs (metadata stripped), plus a stack variant with the metadata kept"
for L in 5 10 20; do
  $PY evm_cfg_plus.py --in-dir "$HEX" --out-dir "$CFG/backward_L$L" --json --resolver backward --L "$L" --strip-metadata >/dev/null
done
$PY evm_cfg_plus.py --in-dir "$HEX" --out-dir "$CFG/stack" --json --resolver stack --strip-metadata >/dev/null
$PY evm_cfg_plus.py --in-dir "$HEX" --out-dir "$CFG/stackset" --json --resolver stackset --k 16 --strip-metadata >/dev/null
$PY evm_cfg_plus.py --in-dir "$HEX" --out-dir "$CFG/stack_with_metadata" --json --resolver stack >/dev/null

echo "== 2. Edge counts, jump-site states and the window sweep (RQ1)"
$PY analysis/count_edges.py "$CFG/backward_L5" "$CFG/backward_L10" "$CFG/backward_L20" "$CFG/stack" "$CFG/stackset" \
    --json "$OUT/edge_counts.json"

echo "== 3. Creation bytecode (why it is not used): resolution on the 301 creation bytecodes"
$PY evm_cfg_plus.py --in-dir data/creation --out-dir "$CFG/creation_backward_L5" --json --resolver backward --L 5 >/dev/null
$PY evm_cfg_plus.py --in-dir data/creation --out-dir "$CFG/creation_stack" --json --resolver stack >/dev/null
$PY analysis/count_edges.py "$CFG/creation_backward_L5" "$CFG/creation_stack" --json "$OUT/edge_counts_creation.json"

echo "== 4. Metadata, cross-block and return-address provenance checks"
$PY analysis/check_resolution.py --hex "$HEX" --out "$OUT/resolution_checks.json"

echo "== 5. Independent reference (RQ2), Figure 1, and a check of the frozen protocol data"
$PY reference/ground_truth.py --corpus messiq="$HEX" --out "$OUT/reference"
$PY analysis/make_fig1.py --counts "$OUT/edge_counts.json" --ground-truth "$OUT/reference/ground_truth.csv" \
    --corpus messiq --out "$OUT/analysis"
$PY analysis/make_protocol_data.py --stack-cfg "$CFG/stack" --out "$OUT/protocol_check" >/dev/null
for f in excluded.csv groups.csv; do
  cmp -s "data/protocol/$f" "$OUT/protocol_check/$f" || { echo "data/protocol/$f differs from a fresh build: stop"; exit 1; }
done
echo "frozen exclusions and groups reproduced exactly"
for e in E1 E2 E3; do   # folds are frozen files; a fresh build may differ with another scikit-learn version
  cmp -s "data/protocol/folds_$e.csv" "$OUT/protocol_check/folds_$e.csv" \
    || echo "note: scikit-learn here would build different folds for $e; training uses the frozen data/protocol/folds_$e.csv"
done

if [ "${SKIP_TRAINING:-0}" = "1" ]; then echo "SKIP_TRAINING=1: stopping before training"; exit 0; fi

echo "== 6. Training jobs (one per experiment, arm and repeat), $JOBS at a time"
JOBFILE=$OUT/training_jobs.txt
: > "$JOBFILE"
BASE="-m detection.train --labels $LABELS --protocol data/protocol $EXTRA_ARGS"
for r in $(seq 0 $((REPEATS - 1))); do
  for E in E1 E2 E3; do
    echo "$BASE --experiment $E --arm gcn --cfg stack=$CFG/stack --cfg backward=$CFG/backward_L5 --out $DET/$E --only-repeat $r" >> "$JOBFILE"
    echo "$BASE --experiment $E --arm mlp --cfg stack=$CFG/stack --out $DET/$E --only-repeat $r" >> "$JOBFILE"
    echo "$BASE --experiment $E --arm logreg --cfg stack=$CFG/stack --out $DET/$E --only-repeat $r" >> "$JOBFILE"
  done
  for A in gcn mlp; do
    echo "$BASE --experiment E1 --arm $A --cfg stack_with_metadata=$CFG/stack_with_metadata --out $DET/E1_metadata --only-repeat $r" >> "$JOBFILE"
  done
  echo "$BASE --experiment E1 --arm gcn --cfg stack=$CFG/stack --cfg backward=$CFG/backward_L5 --no-base \
 --perturb rand10=random:0.10 --perturb rand25=random:0.25 --perturb rand50=random:0.50 --perturb rand75=random:0.75 \
 --perturb rand100=random:1.0 --perturb ret25=return:0.25 --perturb ret50=return:0.50 --perturb ret100=return:1.0 \
 --perturb match25=matched:0.25 --perturb match50=matched:0.50 --perturb match100=matched:1.0 \
 --out $DET/E1_removal --only-repeat $r" >> "$JOBFILE"
done
mkdir -p "$OUT/logs"
n=0
while read -r line; do
  n=$((n + 1))
  printf '%s\0%s\0' "$OUT/logs/job_$n.log" "$line"
done < "$JOBFILE" | xargs -0 -n 2 -P "$JOBS" sh -c "$PY \$1 > \"\$0\" 2>&1 || { echo \"job failed: see \$0\"; exit 255; }"
echo "all $(wc -l < "$JOBFILE") training jobs finished"

if [ -n "$EXTRA_ARGS" ]; then
  echo "quick check finished: training ran with $EXTRA_ARGS; tables are only built for protocol settings"; exit 0
fi
echo "== 7. Detection tables (RQ4, RQ5), Figures 2 and 3"
$PY analysis/analyze_detection.py --results "$DET" --out "$OUT/analysis"
echo "done: see $OUT/analysis/detection.md"
