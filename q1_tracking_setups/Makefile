# Question 1: tracking setups compared with the xtrackr simulation on recorded sessions.
# `make` reruns everything from the raw data and rewrites results/. See README.md.

ROOT := $(abspath ..)
BUILD := $(ROOT)/build
CACHE := $(ROOT)/data/cache/q1_tracking_setups
XTRACKR_DIR := $(BUILD)/xtrackr
XTRACKR := $(XTRACKR_DIR)/target/release/xtrackr
# Where to clone xtrackr from: a local copy next to this repository if there is one, else GitHub.
XTRACKR_REPO ?= $(if $(wildcard $(ROOT)/../xtrackr/.git),$(ROOT)/../xtrackr,https://github.com/olegpustovit/xtrackr)
PGDIR ?= $(BUILD)/pg/q1_tracking_setups
WORK ?= $(BUILD)/q1_tracking_setups
RESULTS ?= results
# PostgreSQL tools: from PATH if present, else from nix.
PG_ENV ?= $(if $(shell command -v initdb 2>/dev/null),,nix shell nixpkgs\#postgresql --command)

# Sample sizes. All samples are chosen by a hash of the session ID (rule of `xtrackr replay sample`).
SAMPLE_SEED ?= 20260
# OTTO buyers in the main runs: this many per million of the sessions with a purchase (about 5,850).
OTTO_BUYERS_PER_MILLION ?= 3600
# RetailRocket buyers in the main runs: this many per million of the visitors with a purchase (about 5,860).
RETAILROCKET_BUYERS_PER_MILLION ?= 500000
# OTTO sessions in the check with all sessions, buyers or not (about 12,900).
OTTO_ALL_PER_MILLION ?= 1000
# Part of the main-run buyers of each dataset used in the sensitivity runs (about 235).
SENSITIVITY_PER_MILLION ?= 40000
# Part of the main-run buyers of each dataset used in the browser-switch runs (about 1,000).
SWITCH_PER_MILLION ?= 170000
JOINT_DRAWS ?= 200
SEEDS ?= 1,2,3,4,5
STAGES ?= baseline,check,switch,oat,joint

.PHONY: all build data run resume summary clean
all: build data run summary

# Build xtrackr at the version in ../XTRACKR_VERSION. cargo does nothing when it is already built.
build:
	mkdir -p $(BUILD)
	test -d $(XTRACKR_DIR)/.git || git clone -q $(XTRACKR_REPO) $(XTRACKR_DIR)
	test "$$(git -C $(XTRACKR_DIR) rev-parse HEAD)" = "$$(cat $(ROOT)/XTRACKR_VERSION)" || \
		(git -C $(XTRACKR_DIR) fetch -q origin && git -C $(XTRACKR_DIR) checkout -q $$(cat $(ROOT)/XTRACKR_VERSION))
	cd $(XTRACKR_DIR) && SQLX_OFFLINE=true cargo build --release -p xtrackr -j 2

data: $(CACHE)/otto_meta.json $(CACHE)/retailrocket_meta.json

# One pass over the whole OTTO file (streamed from the ZIP, not unpacked).
$(CACHE)/otto_meta.json: $(ROOT)/data/otto/otto-recsys-train.zip scripts/prepare_data.py Makefile
	mkdir -p $(CACHE)
	uv run python scripts/prepare_data.py otto $< $(CACHE) --seed $(SAMPLE_SEED) \
		--all-per-million $(OTTO_ALL_PER_MILLION) --buyers-per-million $(OTTO_BUYERS_PER_MILLION)

$(CACHE)/retailrocket_meta.json: $(ROOT)/data/retailrocket/events.csv scripts/prepare_data.py Makefile
	mkdir -p $(CACHE)
	uv run python scripts/prepare_data.py retailrocket $< $(CACHE) --seed $(SAMPLE_SEED) \
		--buyers-per-million $(RETAILROCKET_BUYERS_PER_MILLION)

# Starts a private PostgreSQL, runs every simulation (the two datasets side by side), stops PostgreSQL.
# The simulation config is written from ../assumptions.json on every run.
# Every finished xtrackr run is saved in a checkpoint file. `make run` starts from nothing.
# `make resume` continues after an interruption and reuses the saved runs.
run:
	rm -f $(WORK)/otto/checkpoint.jsonl $(WORK)/retailrocket/checkpoint.jsonl
	$(MAKE) resume

resume:
	$(PG_ENV) bash scripts/with_postgres.sh $(PGDIR) bash scripts/run_both.sh $(WORK) $(RESULTS) \
		--assumptions $(ROOT)/assumptions.json --extra extra_assumptions.json \
		--xtrackr $(XTRACKR) --cache $(CACHE) \
		--seeds $(SEEDS) --stages $(STAGES) --sample-seed $(SAMPLE_SEED) \
		--sensitivity-per-million $(SENSITIVITY_PER_MILLION) --joint-draws $(JOINT_DRAWS) \
		--switch-per-million $(SWITCH_PER_MILLION)

summary:
	uv run python scripts/summarize.py --results $(RESULTS)

clean:
	rm -rf $(CACHE) $(PGDIR) $(WORK)
