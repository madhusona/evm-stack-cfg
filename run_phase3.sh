#!/usr/bin/env bash
# Phase 3 (PROTOCOL.md, Amendments 2 and 3): CFG fidelity on hand-built programs,
# legacy, modern (Cancun and Paris) and deployed bytecode; comparison with
# EtherSolve and EVM-LiSA, with StackSet and EVM-LiSA configuration variants.
#
#     bash run_phase3.sh                    # everything
#     SKIP_EVMLISA=1 bash run_phase3.sh     # without EVM-LiSA (needs Gradle + Maven Central to build)
#     SKIP_DEPLOYED=1 bash run_phase3.sh    # without the Sourcify corpus (needs sourcify.dev)
#     STOP_AFTER_HANDBUILT=1 bash run_phase3.sh   # stage 1: build tools, fetch data, run the
#                                           # hand-built programs only (to check the EVM-LiSA adapter)
#     JOBS=4 bash run_phase3.sh             # contracts analysed in parallel by the tool runner
#                                           # (timings are cleanest with JOBS=1)
# Needs: Python with requirements.txt and requirements-phase3.txt; Java 11+ for
# EtherSolve and EVM-LiSA; git; and, only to rebuild the modern corpus, node + npm.
# Every step skips what is already done when the script is run again.
set -euo pipefail

PY=${PY:-python}
OUT=${OUT:-phase3_results}
DATA=${DATA:-data/phase3}
TOOLS_DIR=${TOOLS_DIR:-.phase3_tools}
JOBS=${JOBS:-1}
TIMEOUT=${TIMEOUT:-300}
ETHERSOLVE_COMMIT=59fe4412f7230d9ee1047b25fbcf30b63cb89488
EVMLISA_COMMIT=9b14bebe616a32ee3e69c14340882edac81b0581
OZ_COMMIT=c64a1edb67b6e3f4a15cca8909c9482ad33a02b0
SOLMATE_COMMIT=89365b880c4f3c786bdd453d4b8e8fe410344a69
mkdir -p "$OUT" "$DATA" "$TOOLS_DIR"
$PY -c "import eth" 2>/dev/null || { echo "py-evm missing: pip install -r requirements-phase3.txt"; exit 1; }

echo "== 0. Tools at the pinned commits"
if [ ! -d "$TOOLS_DIR/EtherSolve" ]; then
  git clone -q https://github.com/SeUniVr/EtherSolve.git "$TOOLS_DIR/EtherSolve"
fi
git -C "$TOOLS_DIR/EtherSolve" checkout -q "$ETHERSOLVE_COMMIT"
export ETHERSOLVE_JAR="$PWD/$TOOLS_DIR/EtherSolve/artifact/EtherSolve.jar"
TOOLS="backward,stack,stackset,ethersolve"
if [ "${SKIP_EVMLISA:-0}" != "1" ]; then
  if [ ! -f "$TOOLS_DIR/evm-lisa/build/libs/evm-lisa-all.jar" ]; then
    [ -d "$TOOLS_DIR/evm-lisa" ] || git clone -q https://github.com/lisa-analyzer/evm-lisa.git "$TOOLS_DIR/evm-lisa"
    git -C "$TOOLS_DIR/evm-lisa" checkout -q "$EVMLISA_COMMIT"
    (cd "$TOOLS_DIR/evm-lisa" && ./gradlew assemble -q)
  fi
  export EVMLISA_JAR="$PWD/$TOOLS_DIR/evm-lisa/build/libs/evm-lisa-all.jar"
  TOOLS="$TOOLS,evmlisa"
fi
echo "tools: $TOOLS"

echo "== 1. Hand-built programs"
$PY -m phase3.handbuilt --out "$OUT/handbuilt"

echo "== 2. Modern corpus (committed in $DATA/modern; rebuilt only if missing)"
if [ ! -f "$DATA/modern/manifest.csv" ]; then
  [ -d "$TOOLS_DIR/oz" ] || git clone -q https://github.com/OpenZeppelin/openzeppelin-contracts.git "$TOOLS_DIR/oz"
  git -C "$TOOLS_DIR/oz" checkout -q "$OZ_COMMIT"
  [ -d "$TOOLS_DIR/solmate" ] || git clone -q https://github.com/transmissions11/solmate.git "$TOOLS_DIR/solmate"
  git -C "$TOOLS_DIR/solmate" checkout -q "$SOLMATE_COMMIT"
  mkdir -p "$TOOLS_DIR/solc" && [ -f "$TOOLS_DIR/solc/package.json" ] || echo '{}' > "$TOOLS_DIR/solc/package.json"
  npm install --prefix "$TOOLS_DIR/solc" -q solc@0.8.28
  $PY -m phase3.modern --repos "$TOOLS_DIR/oz=openzeppelin@$OZ_COMMIT" --repos "$TOOLS_DIR/solmate=solmate@$SOLMATE_COMMIT" \
      --solc "$TOOLS_DIR/solc/node_modules/solc" --out "$DATA/modern"
fi

echo "== 2b. Paris corpus, Amendment 3 (committed in $DATA/modern_paris; rebuilt only if missing)"
if [ ! -f "$DATA/modern_paris/manifest.csv" ]; then
  [ -d "$TOOLS_DIR/oz" ] || git clone -q https://github.com/OpenZeppelin/openzeppelin-contracts.git "$TOOLS_DIR/oz"
  git -C "$TOOLS_DIR/oz" checkout -q "$OZ_COMMIT"
  [ -d "$TOOLS_DIR/solmate" ] || git clone -q https://github.com/transmissions11/solmate.git "$TOOLS_DIR/solmate"
  git -C "$TOOLS_DIR/solmate" checkout -q "$SOLMATE_COMMIT"
  mkdir -p "$TOOLS_DIR/solc" && [ -f "$TOOLS_DIR/solc/package.json" ] || echo '{}' > "$TOOLS_DIR/solc/package.json"
  [ -d "$TOOLS_DIR/solc/node_modules/solc" ] || npm install --prefix "$TOOLS_DIR/solc" -q solc@0.8.28
  $PY -m phase3.paris --repos "$TOOLS_DIR/oz=openzeppelin@$OZ_COMMIT" --repos "$TOOLS_DIR/solmate=solmate@$SOLMATE_COMMIT" \
      --solc "$TOOLS_DIR/solc/node_modules/solc" --manifest "$DATA/modern/manifest.csv" --out "$DATA/modern_paris"
fi
echo "== 3. Deployed corpus from Sourcify (committed in $DATA/deployed once fetched)"
if [ "${SKIP_DEPLOYED:-0}" != "1" ] && [ ! -f "$DATA/deployed/manifest.csv" ]; then
  $PY -m phase3.sourcify --out "$DATA/deployed"
fi

declare -A DIRS=( [legacy]=data/hex [modern_off]=$DATA/modern/modern_off [modern_opt]=$DATA/modern/modern_opt
                  [modern_ir]=$DATA/modern/modern_ir [deployed]=$DATA/deployed
                  [paris_off]=$DATA/modern_paris/paris_off [paris_opt]=$DATA/modern_paris/paris_opt
                  [paris_ir]=$DATA/modern_paris/paris_ir )
echo "== 4. Tools on the hand-built programs"
$PY -m phase3.tools --in-dir "$OUT/handbuilt" --out "$OUT/tools/handbuilt" --tools "$TOOLS" --timeout "$TIMEOUT" --jobs "$JOBS"
# Amendment 3, A3.D: the configuration variants on the hand-built programs too
variants() {   # $1 input folder, $2 output folder
  local in_dir="$1" out_dir="$2" k cfg label h l
  for k in 4 64; do
    $PY -m phase3.tools --in-dir "$in_dir" --out "$out_dir" --tools stackset --k "$k" --label "k$k" --timeout "$TIMEOUT" --jobs "$JOBS"
  done
  if [ "${SKIP_EVMLISA:-0}" != "1" ]; then       # Amendment 3, A3.A: label, stack size (0 = default), stack-set size
    for cfg in "l16 0 16" "l64 0 64" "h64_l20 64 20"; do
      read -r label h l <<< "$cfg"
      $PY -m phase3.tools --in-dir "$in_dir" --out "$out_dir" --tools evmlisa --label "$label" \
          --lisa-stack-size "$h" --lisa-stack-set-size "$l" --timeout "$TIMEOUT" --jobs "$JOBS"
    done
  fi
}
variants "$OUT/handbuilt" "$OUT/tools/handbuilt"
if [ "${STOP_AFTER_HANDBUILT:-0}" = "1" ]; then
  $PY -m phase3.evaluate --results "$OUT" --out "$OUT/report" >/dev/null
  echo "stage 1 done: send $OUT/tools/handbuilt (with raw/) and $OUT/report/report.md before the corpus run"
  exit 0
fi

for c in legacy modern_off modern_opt modern_ir deployed paris_off paris_opt paris_ir; do
  d=${DIRS[$c]}
  [ -d "$d" ] || { echo "skip $c: $d not found"; continue; }
  echo "== 5. $c: independent reference, dynamic traces, tools"
  mkdir -p "$OUT/reference" "$OUT/dynamic"
  $PY -m phase3.refedges --in-dir "$d" --out "$OUT/reference/$c.json"
  $PY -m phase3.dynamic --in-dir "$d" --out "$OUT/dynamic/$c.json"
  $PY -m phase3.tools --in-dir "$d" --out "$OUT/tools/$c" --tools "$TOOLS" --timeout "$TIMEOUT" --jobs "$JOBS"
  if [ "$c" != "legacy" ]; then
    variants "$d" "$OUT/tools/$c"
  fi
done

echo "== 6. Report"
$PY -m phase3.evaluate --results "$OUT" --out "$OUT/report"
echo "done: see $OUT/report/report.md"
