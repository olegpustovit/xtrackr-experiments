#!/usr/bin/env bash
# Run all stages for the two datasets side by side (two processes), then join the results.
# Usage: run_both.sh WORK_DIR RESULTS_DIR [arguments for run_experiments.py run ...]
set -uo pipefail
WORK=$1
RESULTS=$2
shift 2
mkdir -p "$WORK"
pids=()
for dataset in otto retailrocket; do
  uv run python scripts/run_experiments.py run --dataset "$dataset" --work "$WORK/$dataset" "$@" &
  pids+=($!)
done
status=0
for pid in "${pids[@]}"; do
  wait "$pid" || status=1
done
if [ "$status" -ne 0 ]; then
  echo "a dataset failed; results/ is not rewritten" >&2
  exit 1
fi
uv run python scripts/run_experiments.py merge --work "$WORK" --results "$RESULTS"
