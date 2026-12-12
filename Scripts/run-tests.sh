#!/usr/bin/env bash
# Run every check in the lab: engine provenance, Swift tests, Python tests,
# and a dataset-free audit of the frozen test set.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT/Python${PYTHONPATH:+:$PYTHONPATH}"

echo "== engine provenance =="
Scripts/sync-engine.sh ../PositiveFinger check

echo "== swift tests =="
swift test

echo "== python tests =="
python3 -m unittest discover -s Tests/python -v

echo "== frozen dataset audit =="
python3 -m pf_eval audit Dataset/test/test_1000.jsonl

echo "all checks passed"
