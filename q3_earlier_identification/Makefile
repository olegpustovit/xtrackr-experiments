# Question 3. 'make' reruns the experiment and rewrites results/.
# The data caches are built from the raw files the first time (or when the raw files change).
OTTO_RUN_PER_MILLION ?= 2000
SEEDS ?= 5
PROCESSES ?= 2
CACHE := ../data/cache/q3_earlier_identification
PY := uv run --project .. python

.PHONY: all test clean-checkpoint clean-cache

all: $(CACHE)/retailrocket.jsonl.gz $(CACHE)/otto_10000.jsonl.gz test
	cd src && $(PY) run.py --otto-per-million $(OTTO_RUN_PER_MILLION) --seeds $(SEEDS) --processes $(PROCESSES)

test:
	cd src && $(PY) test_sim.py

$(CACHE)/retailrocket.jsonl.gz: ../data/retailrocket/events.csv src/prepare.py
	cd src && $(PY) prepare.py rr

$(CACHE)/otto_10000.jsonl.gz: ../data/otto/otto-recsys-train.zip src/prepare.py
	cd src && $(PY) prepare.py otto 10000 20260

# Finished jobs are kept in a checkpoint keyed by code, assumptions, jobs and data, so an
# interrupted run continues. Remove it to recompute every job.
clean-checkpoint:
	rm -f $(CACHE)/checkpoint_*.jsonl $(CACHE)/run.log

clean-cache:
	rm -f $(CACHE)/*
