.PHONY: data all q1 q2 q3 q4 tables
data:
	bash scripts/download_data.sh
all: q1 q2 q3 q4 tables
q1:
	$(MAKE) -C q1_tracking_setups
q2:
	$(MAKE) -C q2_probabilistic_matching
q3:
	$(MAKE) -C q3_earlier_identification
q4:
	$(MAKE) -C q4_speed
tables:
	uv run python scripts/build_tables.py
