"""Run the xtrackr simulation on recorded sessions for Question 1 and score every run.

    run_experiments.py run --dataset otto|retailrocket ...   all stages for one dataset
    run_experiments.py merge ...                             join the two datasets into results/

Stages:
  baseline   every assumption at its value; 5 seeds.
  check      (OTTO only) the same on a sample of all sessions, not only buyers.
  oat        sensitivity, one assumption at a time: lowest and highest value of its range.
  joint      sensitivity, all assumptions at once: random draws inside the ranges.
  switch     every shopper gets several browsers and changes browser between visits.

Every run starts xtrackr once (`xtrackr replay run`) with one set of values and one seed.
Then the rows left in PostgreSQL are scored purchase by purchase (scoring.py).

The values come from ../assumptions.json every time this script runs.
"""

import argparse
import csv
import json
import os
import platform
import random
import subprocess
import sys
import time
from pathlib import Path

from scoring import CAUSES, OUTCOMES, Truth, score_setup, write_browser_switch_input
from splitmix import keep_in_sample

# The 22 values the simulation needs (config.rs at the pinned xtrackr version).
PARAMETERS = [
    "visit_gap_minutes", "p_safari", "safari_script_storage_days", "server_cookie_days",
    "safari_server_cookie_days", "p_refuse_consent", "p_adblock", "p_adblock_blocks_first_party",
    "p_inapp", "p_inapp_link_carry", "p_login", "p_checkout_domain", "p_checkout_link_carry",
    "p_checkout_email", "p_checkout_phone", "webhook_retries", "max_group_size", "p_shared_device",
    "p_shared_email", "p_shared_phone", "p_reassigned_phone", "p_forwarded_link",
]
WHOLE_NUMBERS = {
    "visit_gap_minutes", "safari_script_storage_days", "server_cookie_days",
    "safari_server_cookie_days", "webhook_retries", "max_group_size",
}
# Names in xtrackr -> the fifth setup is the FPTA code path with identifier capture turned off.
XTRACKR_SETUPS = ["pixel", "conventional", "fpta", "fpta_no_retro"]
COOKIE_ONLY = "server_cookie"
COOKIE_ONLY_ZEROES = {"p_login": 0.0, "p_checkout_email": 0.0, "p_checkout_phone": 0.0}
COUNTS = ["purchases", "no_prior", "eligible"] + OUTCOMES + ["false_match_" + cause for cause in CAUSES]
# xtrackr column -> our column, for the check that both scorers agree.
SAME_AS_XTRACKR = {
    "purchases": "purchases", "no_prior": "no_prior", "eligible": "eligible", "correct": "correct",
    "correct_mixed_history": "correct_mixed_history", "wrong_other_user": "false_match",
    "wrong_first_event": "right_shopper_later_visit", "unlinked": "missed",
    "consent_violation": "consent_violation",
}


def load_assumptions(path, extra_path):
    data = json.loads(Path(path).read_text())["assumptions"]
    extra = json.loads(Path(extra_path).read_text())
    missing = [name for name in PARAMETERS if name not in data]
    if missing:
        sys.exit(f"assumptions.json lacks {missing}")
    values = {name: float(data[name]["value"]) for name in PARAMETERS}
    sources = {name: (data[name].get("source") or "no source given") for name in PARAMETERS}
    ranges, range_origin = {}, {}
    for name in PARAMETERS:
        found = data[name].get("range")
        origin = "assumptions.json"
        if found is None and name in extra.get("sensitivity_ranges", {}):
            found = extra["sensitivity_ranges"][name]["range"]
            origin = "extra_assumptions.json (placeholder, not sourced)"
        if found is None:
            continue
        if isinstance(found, dict):
            found = [found["min"], found["max"]]
        low, high = float(min(found)), float(max(found))
        if low < high:
            ranges[name] = (low, high)
            range_origin[name] = origin
    design = extra["assumptions"]
    return values, sources, ranges, range_origin, design


class Runner:
    def __init__(self, args, sources, design):
        self.args = args
        self.sources = sources
        self.design = design
        self.work = Path(args.work)
        self.work.mkdir(parents=True, exist_ok=True)
        self.url = os.environ["Q1_DATABASE_URL_BASE"] + "xtrackr_q1_" + args.dataset
        self.truths = {}
        self.runs = 0
        self.xtrackr_seconds = 0.0
        self.scoring_seconds = 0.0
        # Every finished xtrackr run is saved here. `make resume` continues after an
        # interruption and skips the saved runs. `make run` deletes the file first.
        self.checkpoint = self.work / "checkpoint.jsonl"
        self.saved = {}
        self.reused = 0
        if self.checkpoint.exists():
            for line in self.checkpoint.read_text().splitlines():
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue  # a line cut off by the interruption
                self.saved[entry["key"]] = entry

    def truth(self, path, seed, gap, parts):
        key = (str(path), seed, gap, parts)
        if key not in self.truths:
            self.truths[key] = Truth(path, seed, gap, parts)
            # Keep memory small: at most 6 inputs and about 300,000 events in memory.
            while len(self.truths) > 1 and (len(self.truths) > 6 or sum(len(t.ev_ts) for t in self.truths.values()) > 300_000):
                self.truths.pop(next(iter(self.truths)))
        return self.truths[key]

    def copy(self, query):
        result = subprocess.run(["psql", self.url, "-X", "-q", "-c", f"COPY ({query}) TO STDOUT"], check=True, capture_output=True, text=True)
        return result.stdout.splitlines()

    def one(self, path, values, seed, setups, parts=1):
        """One xtrackr run. Returns ({setup: tallies}, world counts).

        parts > 1: browser-switch run, `parts` input sessions in a row are one shopper."""
        windows = self.design["attribution_windows_days"]["value"]
        key = json.dumps([self.args.dataset, Path(path).name, os.path.getsize(path), seed, parts, setups, sorted(values.items())])
        if key in self.saved:
            entry = self.saved[key]
            self.xtrackr_seconds += entry["xtrackr_seconds"]
            self.scoring_seconds += entry["scoring_seconds"]
            self.runs += 1
            self.reused += 1
            scored = {}
            for setup, window, subset, tally in entry["scored"]:
                scored.setdefault(setup, {})[(window, subset)] = tally
            return scored, entry["world"]
        config = {
            "purchase_unit": self.design["purchase_unit"]["value"],
            "ts_unit": "ms",
            "windows_days": windows,
            "seeds": [seed],
            "arms": setups,
            "parameters": {name: {"value": values[name], "source": self.sources[name]} for name in PARAMETERS},
        }
        out = self.work / "run"
        out.mkdir(exist_ok=True)
        config_path = self.work / "config.json"
        config_path.write_text(json.dumps(config, indent=1))
        start = time.time()
        done = subprocess.run(
            [self.args.xtrackr, "replay", "run", "--database-url", self.url, "--config", str(config_path), "--input", str(path), "--out", str(out)],
            capture_output=True, text=True,
        )
        if done.returncode != 0:
            sys.exit(f"xtrackr failed:\n{done.stdout[-2000:]}\n{done.stderr[-2000:]}")
        xtrackr_seconds = time.time() - start
        self.xtrackr_seconds += xtrackr_seconds
        with open(out / "results.csv", newline="") as handle:
            reported = {row["arm"]: row for row in csv.DictReader(handle)}
        start = time.time()
        truth = self.truth(path, seed, values["visit_gap_minutes"], parts)
        groups = truth.groups(values)
        events, orders = {}, {}
        for line in self.copy("SELECT site, client_id, browser_id, customer_id FROM events"):
            site, rest = line.split("\t", 1)
            events.setdefault(site, []).append(rest)
        for line in self.copy("SELECT site, order_id, browser_id, customer_id FROM orders"):
            site, rest = line.split("\t", 1)
            orders.setdefault(site, []).append(rest)
        scored = {}
        for setup in setups:
            label = setup.replace("_", "-")
            store, checkout = f"{label}.replay.example.test", f"checkout-{label}.replay.example.test"
            rows = (events.get(store, []) + events.get(checkout, []), orders.get(store, []))
            tallies = score_setup(truth, groups, setup, *rows, windows, values["p_refuse_consent"])
            # Both scorers must agree on the totals over all purchases.
            for days in windows:
                window = "all" if days is None else f"{days}d"
                for theirs, ours in SAME_AS_XTRACKR.items():
                    if int(reported[setup][f"{theirs}_{window}"]) != tallies[(window, "all")][ours]:
                        sys.exit(f"scorers disagree: {path} seed {seed} {setup} {window} {theirs}: xtrackr {reported[setup][theirs + '_' + window]}, ours {tallies[(window, 'all')][ours]}")
            if parts > 1:
                # Score again with the real shopper (all browsers together) as the owner.
                tallies = score_setup(truth, groups, setup, *rows, windows, values["p_refuse_consent"], view="person")
            scored[setup] = tallies
        scoring_seconds = time.time() - start
        self.scoring_seconds += scoring_seconds
        self.runs += 1
        first = reported[setups[0]]
        world = {name: int(first[name]) for name in ("sessions", "groups", "events", "generated_orders", "shared_device_users", "shared_email_users", "shared_phone_users", "reassigned_phone_users", "forwarded_link_users", "refusing_purchases", "adblock_purchases")}
        entry = {
            "key": key, "world": world, "xtrackr_seconds": round(xtrackr_seconds, 2), "scoring_seconds": round(scoring_seconds, 2),
            "scored": [[setup, window, subset, tally] for setup, tallies in scored.items() for (window, subset), tally in tallies.items()],
        }
        with open(self.checkpoint, "a") as handle:
            handle.write(json.dumps(entry) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        return scored, world

    def clock(self):
        """Seconds of work so far, saved runs included. Wall-clock time would be wrong after a resume."""
        return self.xtrackr_seconds + self.scoring_seconds

    def all_setups(self, path, values, seed, parts=1):
        """The four xtrackr setups, plus the server-set cookie without email or phone matching."""
        scored, world = self.one(path, values, seed, XTRACKR_SETUPS, parts)
        cookie, _ = self.one(path, {**values, **COOKIE_ONLY_ZEROES}, seed, ["fpta"], parts)
        scored[COOKIE_ONLY] = cookie["fpta"]
        return scored, world


def rows_of(scored, prefix, windows=None, subsets=None):
    for setup, tallies in scored.items():
        for (window, subset), tally in tallies.items():
            if windows and window not in windows:
                continue
            if subsets and subset not in subsets:
                continue
            yield {**prefix, "setup": setup, "window": window, "purchases_included": subset, **{name: tally[name] for name in COUNTS}}


def write_csv(path, rows):
    rows = list(rows)
    if not rows:
        return
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def subsample(source, target, seed, per_million):
    """A deterministic part of an input file, chosen by the rule of `xtrackr replay sample`."""
    kept = 0
    with open(source) as reader, open(target, "w") as writer:
        for line in reader:
            session = int(line[11 : line.index(",")])
            if keep_in_sample(seed, session, per_million):
                writer.write(line)
                kept += 1
    return kept


def count_lines(path):
    with open(path, "rb") as handle:
        return sum(1 for _ in handle)


PART_FILES = ["baseline_runs.csv", "baseline_world.csv", "check_all_sessions_runs.csv", "browser_switch_runs.csv", "sensitivity_one_at_a_time_runs.csv", "sensitivity_joint_draws.csv"]
DATASETS = ["otto", "retailrocket"]


def run(args):
    """All stages for one dataset. Two of these run side by side, one per dataset."""
    started = time.time()
    dataset = args.dataset
    seeds = [int(seed) for seed in args.seeds.split(",")]
    stages = args.stages.split(",")
    values, sources, ranges, range_origin, design = load_assumptions(args.assumptions, args.extra)
    runner = Runner(args, sources, design)
    cache, parts = Path(args.cache), Path(args.work) / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    for name in PART_FILES:
        (parts / name).unlink(missing_ok=True)
    path = cache / f"{dataset}_buyers.jsonl"
    small = cache / f"{dataset}_buyers_sensitivity.jsonl"
    # A different seed than the main sample: the main sample was chosen with sample_seed,
    # so the same seed would keep all of it.
    kept = subsample(path, small, args.sample_seed + 1, args.sensitivity_per_million)
    info = {"buyers_in_main_runs": count_lines(path), "buyers_in_sensitivity_runs": kept, "stages": {}}

    def log(text):
        print(f"[{time.time() - started:7.0f} s] {dataset}: {text}", flush=True)

    if "baseline" in stages:
        stage = runner.clock()
        rows, worlds = [], []
        for seed in seeds:
            scored, world = runner.all_setups(path, values, seed)
            rows.extend(rows_of(scored, {"dataset": dataset, "seed": seed}))
            worlds.append({"dataset": dataset, "seed": seed, **world})
            log(f"baseline seed {seed}")
        write_csv(parts / "baseline_runs.csv", rows)
        write_csv(parts / "baseline_world.csv", worlds)
        info["stages"]["baseline"] = round(runner.clock() - stage)

    all_sessions = cache / f"{dataset}_all.jsonl"
    if "check" in stages and all_sessions.exists():
        stage = runner.clock()
        rows = []
        for seed in seeds:
            scored, world = runner.all_setups(all_sessions, values, seed)
            rows.extend(rows_of(scored, {"dataset": dataset + "_all_sessions", "seed": seed}))
            log(f"check with all sessions, seed {seed}")
        info["sessions_in_check_with_all_sessions"] = count_lines(all_sessions)
        write_csv(parts / "check_all_sessions_runs.csv", rows)
        info["stages"]["check"] = round(runner.clock() - stage)

    if "switch" in stages:
        stage = runner.clock()
        rows = []
        browsers = int(design["browsers_per_shopper"]["value"])
        switch = design["p_browser_switch"]
        base = cache / f"{dataset}_buyers_browser_switch.jsonl"
        info["buyers_in_browser_switch_runs"] = subsample(path, base, args.sample_seed + 2, args.switch_per_million)
        # One shopper is one group of `browsers` sessions with one email and one phone.
        # Collisions between different shoppers are off in these runs.
        switched = {**values, "p_shared_device": 0.0, "p_shared_email": 1.0, "p_shared_phone": 1.0, "p_reassigned_phone": 0.0, "p_forwarded_link": 0.0, "max_group_size": float(browsers)}
        for p_switch in sorted({0.0, float(switch["value"]), *map(float, switch["range"])}):
            for seed in seeds:
                target = Path(args.work) / f"browser_switch_{p_switch}_{seed}.jsonl"
                write_browser_switch_input(base, target, seed, p_switch, browsers, values["visit_gap_minutes"])
                scored, _ = runner.all_setups(target, switched, seed, parts=browsers)
                rows.extend(rows_of(scored, {"dataset": dataset, "p_browser_switch": p_switch, "browsers_per_shopper": browsers, "seed": seed}))
                target.unlink()
            log(f"browser switch: p = {p_switch}")
            write_csv(parts / "browser_switch_runs.csv", rows)
        info["stages"]["switch"] = round(runner.clock() - stage)

    if "oat" in stages:
        stage = runner.clock()
        rows = []
        for seed in seeds:
            scored, _ = runner.all_setups(small, values, seed)
            rows.extend(rows_of(scored, {"dataset": dataset, "assumption": "(none)", "end": "base", "value": "", "seed": seed}, windows=("28d",), subsets=("all", "returning")))
        log("one at a time: base")
        for name, (low, high) in ranges.items():
            for end, value in (("low", low), ("high", high)):
                if value == values[name]:
                    continue
                for seed in seeds:
                    scored, _ = runner.all_setups(small, {**values, name: value}, seed)
                    rows.extend(rows_of(scored, {"dataset": dataset, "assumption": name, "end": end, "value": value, "seed": seed}, windows=("28d",), subsets=("all", "returning")))
                log(f"one at a time: {name} = {value}")
                write_csv(parts / "sensitivity_one_at_a_time_runs.csv", rows)
        info["stages"]["oat"] = round(runner.clock() - stage)

    if "joint" in stages and args.joint_draws > 0:
        stage = runner.clock()
        rows = []
        names = list(ranges)
        draws = random.Random(20260)  # the same draws for both datasets
        for draw in range(args.joint_draws):
            drawn = dict(values)
            for name in names:
                low, high = ranges[name]
                drawn[name] = float(draws.randint(int(low), int(high))) if name in WHOLE_NUMBERS else round(draws.uniform(low, high), 6)
            seed = seeds[draw % len(seeds)]
            scored, _ = runner.all_setups(small, drawn, seed)
            rows.extend(rows_of(scored, {"dataset": dataset, "draw": draw, "seed": seed, **{name: drawn[name] for name in names}}, windows=("28d",), subsets=("returning",)))
            if draw % 10 == 9:
                log(f"joint: draw {draw + 1}")
                write_csv(parts / "sensitivity_joint_draws.csv", rows)
        write_csv(parts / "sensitivity_joint_draws.csv", rows)
        info["stages"]["joint"] = round(runner.clock() - stage)

    commit = subprocess.run(["git", "-C", str(Path(args.xtrackr).parents[2]), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    info.update({
        "xtrackr_runs": runner.runs,
        "seconds_total": round(runner.clock()),
        "xtrackr_runs_reused_after_an_interruption": runner.reused,
        "seconds_in_xtrackr": round(runner.xtrackr_seconds),
        "seconds_in_scoring": round(runner.scoring_seconds),
        "load_average_at_end": os.getloadavg()[0],
    })
    meta = cache / f"{dataset}_meta.json"
    if meta.exists():
        info["preparation"] = json.loads(meta.read_text())
    shared = {
        "xtrackr_commit": commit,
        "postgres": os.environ.get("Q1_POSTGRES_VERSION", ""),
        "python": platform.python_version(),
        "machine": f"{platform.machine()} {platform.system()} {platform.release()}, {os.cpu_count()} cores",
        "seeds": seeds,
        "stages_run": stages,
        "joint_draws": args.joint_draws,
        "sample_seed": args.sample_seed,
        "sensitivity_per_million": args.sensitivity_per_million,
        "scorers_agree": "yes, in every run (the script stops otherwise)",
        "purchase_unit": design["purchase_unit"]["value"],
        "browser_switch": {"browsers_per_shopper": design["browsers_per_shopper"]["value"], "p_browser_switch": design["p_browser_switch"]["value"], "range": design["p_browser_switch"]["range"], "source": design["p_browser_switch"]["source"]},
        "values_used": values,
        "ranges_used": {name: {"low": low, "high": high, "from": range_origin[name]} for name, (low, high) in ranges.items()},
        "sources": sources,
    }
    (parts / "info.json").write_text(json.dumps({"dataset": info, "shared": shared}, indent=1) + "\n")
    log("done")


def merge(args):
    """Join the files of the two datasets into results/."""
    results = Path(args.results)
    results.mkdir(parents=True, exist_ok=True)
    info = {"datasets": {}}
    for name in PART_FILES:
        rows = []
        for dataset in DATASETS:
            part = Path(args.work) / dataset / "parts" / name
            if part.exists():
                with open(part, newline="") as handle:
                    rows.extend(csv.DictReader(handle))
        if rows:
            write_csv(results / name, rows)
    for dataset in DATASETS:
        part = json.loads((Path(args.work) / dataset / "parts" / "info.json").read_text())
        info["datasets"][dataset] = part["dataset"]
        info.update(part["shared"])
    info["seconds_wall_clock"] = max(d["seconds_total"] for d in info["datasets"].values())
    info["note_on_run_time"] = "The two datasets run side by side, so the wall-clock time is the time of the slower one."
    (results / "run_info.json").write_text(json.dumps(info, indent=1) + "\n")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run")
    p.add_argument("--dataset", required=True, choices=DATASETS)
    p.add_argument("--assumptions", required=True)
    p.add_argument("--extra", required=True)
    p.add_argument("--xtrackr", required=True)
    p.add_argument("--cache", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--seeds", default="1,2,3,4,5")
    p.add_argument("--stages", default="baseline,check,switch,oat,joint")
    p.add_argument("--switch-per-million", type=int, required=True, help="part of the buyers used in the browser-switch runs")
    p.add_argument("--sensitivity-per-million", type=int, required=True, help="part of the buyers used in the sensitivity runs")
    p.add_argument("--joint-draws", type=int, required=True)
    p.add_argument("--sample-seed", type=int, required=True)
    p.set_defaults(function=run)
    p = sub.add_parser("merge")
    p.add_argument("--work", required=True)
    p.add_argument("--results", required=True)
    p.set_defaults(function=merge)
    args = parser.parse_args()
    args.function(args)


if __name__ == "__main__":
    main()
