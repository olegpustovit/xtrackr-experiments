#!/bin/bash
# Runs the steps for one dataset in order. Safe to start again after an interruption: every step continues.
# Usage: ./driver.sh retailrocket|otto
set -e
cd "$(dirname "$0")"
export NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2 PYTHONHASHSEED=0
uv run --frozen python src/prep.py "$1"
uv run --frozen python src/embed.py "$1"
uv run --frozen python src/run.py main "$1"
uv run --frozen python src/run.py gaps "$1"
