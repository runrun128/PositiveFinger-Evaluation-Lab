#!/usr/bin/env bash
# End-to-end experiment runner.
#
#   Scripts/run-experiment.sh [--regenerate] [--count N]
#
# Steps:
#   1. build the vendored engine + CLI
#   2. generate the synthetic dataset (AI if a key is set, otherwise offline)
#   3. freeze the test set and record its SHA-256
#   4. run every comparison configuration through the Swift CLI
#   5. compute metrics and charts
#
# The test set is frozen BEFORE any prediction is produced, so the engine
# cannot be tuned against it in the same run.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

REGENERATE=0
COUNT=1000
while [[ $# -gt 0 ]]; do
  case "$1" in
    --regenerate) REGENERATE=1; shift ;;
    --count) COUNT="$2"; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

export PYTHONPATH="$ROOT/Python${PYTHONPATH:+:$PYTHONPATH}"
GENERATED="Dataset/generated/generated_${COUNT}.jsonl"
TEST="Dataset/test/test_${COUNT}.jsonl"
MANIFEST="Dataset/test/manifest.json"
RESULTS="Results/predictions"
DATASET_VERSION="${PF_EVAL_DATASET_VERSION:-2}"

echo "== 1/5 build =="
swift build -q
BIN="$ROOT/.build/debug/pf-evaluate"
[[ -x "$BIN" ]] || { echo "error: $BIN not built" >&2; exit 1; }

echo "== 2/5 generate =="
if [[ "$REGENERATE" == "1" || ! -f "$GENERATED" ]]; then
  python3 -m pf_eval.generate --provider auto --count "$COUNT" --out "$GENERATED"
else
  echo "reusing $GENERATED"
fi

echo "== 3/5 freeze test set =="
if [[ "$REGENERATE" == "1" || ! -f "$TEST" ]]; then
  python3 -m pf_eval.freeze \
    --input "$GENERATED" \
    --output "$TEST" \
    --manifest "$MANIFEST" \
    --name "positivefinger-${COUNT}" \
    --version "$DATASET_VERSION" \
    --force
else
  echo "reusing frozen $TEST"
fi

echo "== 4/5 judge =="
mkdir -p "$RESULTS"
rm -f "$RESULTS"/*.jsonl
run_config() {
  local name="$1"; shift
  echo "  - $name"
  "$BIN" --input "$TEST" --output "$RESULTS/${name}.jsonl" --format jsonl "$@"
}

run_config app-compare --config app --mode compare
run_config app-v2      --config app --mode v2
run_config v2          --config v2
run_config engine-default --config engine-default
run_config engine-no-sarcasm --config engine-no-sarcasm
run_config engine-no-contrast --config engine-no-contrast
run_config legacy      --config legacy
run_config simple-dictionary --config simple-dictionary

echo "== 5/5 analyze =="
python3 -m pf_eval.analyze \
  --test "$TEST" \
  --manifest "$MANIFEST" \
  --results-dir "$RESULTS" \
  --out-dir Results \
  --reports-dir Reports \
  --strict-coverage

echo "  - sensitivity: sarcasm counted as negative"
python3 -m pf_eval.analyze \
  --test "$TEST" \
  --manifest "$MANIFEST" \
  --results-dir "$RESULTS" \
  --out-dir Results/sensitivity_as_negative \
  --reports-dir Reports/sensitivity_as_negative \
  --strict-coverage \
  --sarcasm-as-negative \
  --skip-joined > /dev/null

echo
echo "done. See Reports/summary.md and Reports/*.svg"
