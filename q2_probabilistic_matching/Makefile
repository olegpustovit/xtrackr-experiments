# Question 2: reruns everything from the raw data and rewrites results/.
# Usage: make            (all steps)
#        make smoke      (one small run per dataset, writes nothing to results/)
.PHONY: all fresh prep embed main gaps report smoke test clean

# At most 2 threads, and fixed hashing, so that the run is repeatable and fits the shared machine.
export NUMBA_NUM_THREADS=2
export OMP_NUM_THREADS=2
export OPENBLAS_NUM_THREADS=2
export VECLIB_MAXIMUM_THREADS=2
export PYTHONHASHSEED=0

PY = uv run --frozen python

# "make" starts from zero: it first removes everything kept from an earlier or interrupted job.
# To continue an interrupted job instead, run the steps one by one: make prep embed main gaps report
all: fresh prep embed main gaps report

fresh:
	rm -rf ../data/cache/q2_probabilistic_matching

prep:
	$(PY) src/prep.py all

embed:
	$(PY) src/embed.py retailrocket otto

main:
	$(PY) src/run.py main

gaps:
	$(PY) src/run.py gaps

report:
	$(PY) src/report.py

smoke:
	$(PY) src/run.py smoke

test:
	$(PY) tests/test_kernels.py
	$(PY) tests/test_embed_resume.py

clean:
	rm -rf ../data/cache/q2_probabilistic_matching results/*.csv results/*.json results/*.md
