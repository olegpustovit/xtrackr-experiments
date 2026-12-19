# Question 4: speed test. Needs an idle Linux machine with Docker; see README.md.
XTRACKR ?= xtrackr
DB ?= postgres://xtrackr:xtrackr@127.0.0.1:55441/xtrackr_bench
OUT = results/final

all:
	@echo "Question 4 runs on a separate idle Linux machine. See q4_speed/README.md (make bench)."

bench:
	mkdir -p $(OUT)
	docker rm -f xtrackr-bench-pg 2>/dev/null || true
	docker run -d --name xtrackr-bench-pg -e POSTGRES_USER=xtrackr -e POSTGRES_PASSWORD=xtrackr -e POSTGRES_DB=xtrackr_bench -p 127.0.0.1:55441:5432 postgres:18
	until docker exec xtrackr-bench-pg pg_isready -U xtrackr -d xtrackr_bench; do sleep 1; done
	for i in 1 2 3 4 5; do $(XTRACKR) bench --mode core --reset --database-url $(DB) --postgres-container xtrackr-bench-pg --events 200000 --concurrency 4 --batch 500 --queue 10000 --flush 50 --seed $$i --out $(OUT)/core-$$i.json > /dev/null; done
	uname -a > $(OUT)/machine.txt; nproc >> $(OUT)/machine.txt; cat /proc/loadavg >> $(OUT)/machine.txt
