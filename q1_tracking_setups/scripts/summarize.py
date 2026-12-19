"""Turn the per-run result files into tables: results/*.csv and results/summary.md."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

SETUP_NAMES = {
    "pixel": "Tracking script alone",
    "conventional": "Tracking script plus the shop's order records",
    "server_cookie": "Server-set cookie without email or phone matching",
    "fpta": "FPTA",
    "fpta_no_retro": "FPTA without retroactive attribution",
}
SETUPS = list(SETUP_NAMES)
SHARES = {
    "connected_to_first_visit": "correct",
    "false_match": "false_match",
    "right_shopper_later_visit": "right_shopper_later_visit",
    "missed": "missed",
    "consent_violation": "consent_violation",
    "connected_with_other_shoppers_visits_in_history": "correct_mixed_history",
}
CAUSES = ["shared_device", "shared_email", "shared_or_reassigned_phone", "forwarded_link", "several"]
GAPS = {
    "fpta_minus_script_alone": ("fpta", "pixel"),
    "fpta_minus_script_plus_orders": ("fpta", "conventional"),
    "fpta_minus_server_cookie": ("fpta", "server_cookie"),
    "fpta_minus_fpta_without_retroactive": ("fpta", "fpta_no_retro"),
}
DATASET_NAMES = {"otto": "OTTO", "retailrocket": "RetailRocket", "otto_all_sessions": "OTTO, all sessions"}


def read(path):
    if not path.exists():
        return []
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


def write(path, rows):
    if not rows:
        return
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def stats(values):
    values = np.array(values, dtype=float)
    return {
        "mean": float(values.mean()),
        "sd": float(values.std(ddof=1)) if len(values) > 1 else 0.0,
        "min": float(values.min()),
        "max": float(values.max()),
    }


def share(row, count):
    eligible = int(row["eligible"])
    return int(row[count]) / eligible if eligible else float("nan")


def pct(value, digits=1):
    return f"{100 * value:.{digits}f}%"


def spread(s, digits=1):
    return f"{pct(s['mean'], digits)} ({pct(s['min'], digits)} to {pct(s['max'], digits)})"


def points(s, digits=1):
    return f"{100 * s['mean']:+.{digits}f} ({100 * s['min']:+.{digits}f} to {100 * s['max']:+.{digits}f})"


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def aggregate(rows, keys):
    """Mean and spread over seeds of every share, per group of `keys`."""
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[key] for key in keys)].append(row)
    out = []
    for group, members in groups.items():
        record = dict(zip(keys, group))
        record["seeds"] = len(members)
        record["eligible_purchases_mean"] = round(np.mean([int(m["eligible"]) for m in members]), 1)
        for name, count in SHARES.items():
            for stat, value in stats([share(m, count) for m in members]).items():
                record[f"{name}_{stat}"] = round(value, 5)
        for cause in CAUSES:
            record[f"false_match_{cause}_mean"] = round(float(np.mean([share(m, "false_match_" + cause) for m in members])), 5)
        out.append(record)
    return out


def baseline_tables(rows, lines, title_prefix=""):
    summary = aggregate(rows, ["dataset", "setup", "window", "purchases_included"])
    index = {(r["dataset"], r["setup"], r["window"], r["purchases_included"]): r for r in summary}
    datasets = list(dict.fromkeys(r["dataset"] for r in summary))

    def s(record, name):
        return {stat: record[f"{name}_{stat}"] for stat in ("mean", "sd", "min", "max")}

    for subset, label in (("returning", "purchases of returning shoppers"), ("all", "all purchases with an earlier page view")):
        for window, window_label in (("28d", "28-day window"), ("7d", "7-day window"), ("all", "no window limit")):
            if subset == "all" and window != "28d":
                continue  # the CSV file has the other windows
            for dataset in datasets:
                body = []
                for setup in SETUPS:
                    record = index.get((dataset, setup, window, subset))
                    if record is None:
                        continue
                    body.append([
                        SETUP_NAMES[setup], spread(s(record, "connected_to_first_visit")), spread(s(record, "false_match"), 2),
                        spread(s(record, "right_shopper_later_visit")), spread(s(record, "missed")),
                    ])
                if body:
                    count = index[(dataset, SETUPS[0], window, subset)]["eligible_purchases_mean"]
                    lines.append(f"**{title_prefix}{DATASET_NAMES[dataset]}, {label}, {window_label}** ({count:.0f} purchases per run)\n")
                    lines.append(table(["Tracking setup", "Connected to first visit", "False match", "Right shopper, later visit", "Missed match"], body))
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", required=True)
    args = parser.parse_args()
    results = Path(args.results)
    info = json.loads((results / "run_info.json").read_text())
    lines = ["# Question 1: results\n"]
    lines.append("This file is written by `scripts/summarize.py`. Do not edit it by hand. README.md explains every column.\n")
    def without_source(source):
        text = source.strip().upper()
        return text.startswith("ASSUMED") or "NOT SOURCED" in text or "PLACEHOLDER" in text or "NO SOURCE" in text

    unsourced = [name for name, source in info["sources"].items() if without_source(source)]
    placeholder_ranges = [name for name, r in info["ranges_used"].items() if "placeholder" in r["from"]]
    lines.append("## Status of the assumptions\n")
    lines.append(f"- {len(info['sources']) - len(unsourced)} of {len(info['sources'])} assumed values in `assumptions.json` cite a published source. {len(unsourced)} are marked there as assumed without a published source" + (": " + ", ".join(f"`{name}`" for name in unsourced) + "." if unsourced else "."))
    lines.append(f"- {len(placeholder_ranges)} of {len(info['ranges_used'])} ranges came from `extra_assumptions.json` (placeholders without a source)" + (": " + ", ".join(placeholder_ranges) + "." if placeholder_ranges else "."))
    lines.append(f"- The two values of the browser-switch stage (`p_browser_switch`, `browsers_per_shopper`) have no source.")
    lines.append("- The datasets hold no browsers, cookies, logins or emails. Every number below is a property of the recorded visit times combined with these assumptions. It is not a measurement of a real shop.\n")

    lines.append("## What was run\n")
    d = info["datasets"]
    run_rows = [
        ["xtrackr version", info["xtrackr_commit"]],
        ["PostgreSQL", info["postgres"]],
        ["Machine", info["machine"]],
        ["Seeds", ", ".join(str(seed) for seed in info["seeds"])],
        ["Purchase unit", info["purchase_unit"] + " (ordered products of one shopper with the same timestamp are one purchase)"],
        ["Run time", f"{info['seconds_wall_clock']} s wall clock for the simulations (the two datasets run side by side)"],
    ]
    for dataset, label in (("otto", "OTTO"), ("retailrocket", "RetailRocket")):
        part = d[dataset]
        if "preparation" in part:
            p = part["preparation"]
            if dataset == "otto":
                run_rows.append([label + " data", f"{p['sessions_read']} sessions read from the full file ({p['broken_lines_skipped']} broken lines skipped), {p['sessions_with_a_purchase']} with a purchase"])
            else:
                run_rows.append([label + " data", f"{p['visitors_read']} visitors read, {p['visitors_with_a_purchase']} with a purchase"])
        check = f"; check with all sessions: {part['sessions_in_check_with_all_sessions']} sessions" if "sessions_in_check_with_all_sessions" in part else ""
        run_rows.append([label + " samples", f"main runs: {part['buyers_in_main_runs']} buyers; sensitivity runs: {part['buyers_in_sensitivity_runs']} buyers{check}"])
        run_rows.append([label + " run time", f"{part['seconds_total']} s ({part['seconds_in_xtrackr']} s in xtrackr, {part['seconds_in_scoring']} s in scoring), {part['xtrackr_runs']} xtrackr runs; stages: " + ", ".join(f"{k} {v} s" for k, v in part["stages"].items()) + f"; load average of the machine at the end: {part['load_average_at_end']:.0f}"])
    lines.append(table(["Item", "Value"], run_rows))

    # ---- Baseline -------------------------------------------------------------------------
    baseline = read(results / "baseline_runs.csv")
    if baseline:
        lines.append("## Main result\n")
        lines.append("Every assumption at its value. Each cell is the mean over the seeds, with the lowest and highest seed in brackets. The four shares of a row add up to 100% together with consent violations (0 in every run unless stated below).\n")
        summary = baseline_tables(baseline, lines)
        write(results / "baseline.csv", summary)
        violations = sum(int(r["consent_violation"]) for r in baseline)
        lines.append(f"Consent violations (a purchase of a shopper who refused consent that was connected anyway), summed over all runs, setups and windows: **{violations}**.\n")

        lines.append("### How often does a correctly connected purchase also carry another shopper's visits?\n")
        index = {(r["dataset"], r["setup"], r["window"], r["purchases_included"]): r for r in summary}
        body = []
        for dataset in dict.fromkeys(r["dataset"] for r in summary):
            for setup in SETUPS:
                r = index.get((dataset, setup, "28d", "returning"))
                if r:
                    body.append([DATASET_NAMES[dataset], SETUP_NAMES[setup], pct(r["connected_with_other_shoppers_visits_in_history_mean"], 2), pct(r["false_match_mean"], 2)] + [pct(r[f"false_match_{cause}_mean"], 2) for cause in CAUSES])
        lines.append("Returning shoppers, 28-day window, mean over seeds. The cause columns split the false matches by what the two shoppers share.\n")
        lines.append(table(["Dataset", "Tracking setup", "Connected to first visit, but history also holds another shopper's visits", "False match", "cause: shared device", "cause: shared email", "cause: shared or reassigned phone", "cause: forwarded link", "cause: several"], body))

        lines.append("### Gap between FPTA and the other setups\n")
        lines.append("Difference in the share connected to the first visit, in percentage points, computed seed by seed (both setups see the same simulated shoppers). Returning shoppers.\n")
        gap_rows = []
        by_seed = defaultdict(dict)
        for r in baseline:
            if r["purchases_included"] == "returning":
                by_seed[(r["dataset"], r["window"], r["seed"])][r["setup"]] = share(r, "correct")
        for name, (a, b) in GAPS.items():
            for dataset in dict.fromkeys(k[0] for k in by_seed):
                for window in ("7d", "28d", "all"):
                    diffs = [v[a] - v[b] for k, v in by_seed.items() if k[0] == dataset and k[1] == window and a in v and b in v]
                    if diffs:
                        gap_rows.append({"dataset": dataset, "window": window, "gap": name, **{k: round(v, 5) for k, v in stats(diffs).items()}})
        write(results / "baseline_gaps.csv", gap_rows)
        body = []
        for name in GAPS:
            for dataset in dict.fromkeys(r["dataset"] for r in gap_rows):
                cells = [points(next(r for r in gap_rows if r["gap"] == name and r["dataset"] == dataset and r["window"] == w)) for w in ("7d", "28d", "all")]
                body.append([name.replace("_", " "), DATASET_NAMES[dataset]] + cells)
        lines.append(table(["Gap", "Dataset", "7-day window", "28-day window", "No window limit"], body))

    # ---- Check with all sessions -----------------------------------------------------------
    check = read(results / "check_all_sessions_runs.csv")
    if check and baseline:
        lines.append("## Check: does it matter that the main runs use only buyers?\n")
        lines.append("The main OTTO runs use only sessions with a purchase. This check runs a sample of all OTTO sessions, so buyers also share devices and emails with shoppers who never buy. Returning shoppers, 28-day window.\n")
        check_summary = aggregate(check, ["dataset", "setup", "window", "purchases_included"])
        write(results / "check_all_sessions.csv", check_summary)
        both = {(r["dataset"], r["setup"]): r for r in summary + check_summary if r["window"] == "28d" and r["purchases_included"] == "returning"}
        body = []
        for setup in SETUPS:
            a, b = both.get(("otto", setup)), both.get(("otto_all_sessions", setup))
            if a and b:
                def s(record, name):
                    return {stat: record[f"{name}_{stat}"] for stat in ("mean", "sd", "min", "max")}
                body.append([SETUP_NAMES[setup], spread(s(a, "connected_to_first_visit")), spread(s(b, "connected_to_first_visit")), spread(s(a, "false_match"), 2), spread(s(b, "false_match"), 2)])
        if body:
            n_a = both[("otto", "fpta")]["eligible_purchases_mean"]
            n_b = both[("otto_all_sessions", "fpta")]["eligible_purchases_mean"]
            lines.append(table(["Tracking setup", f"Connected, buyers only ({n_a:.0f} purchases)", f"Connected, all sessions ({n_b:.0f} purchases)", "False match, buyers only", "False match, all sessions"], body))

    # ---- Browser switches ------------------------------------------------------------------
    switch = read(results / "browser_switch_runs.csv")
    if switch:
        b = info["browser_switch"]
        lines.append("## Shoppers who use more than one browser\n")
        lines.append(f"In the runs above every shopper has one browser. Here every shopper has {b['browsers_per_shopper']} browsers with separate cookies and one email address and phone number. Before each visit after the first, the shopper changes to another browser with the probability in the first column. These runs have no shared devices, emails or phones between different shoppers, so they have no false matches. A part of the buyers is used (see the table at the top). Returning shoppers, 28-day window.\n")
        lines.append(f"Source of the probability and of the number of browsers: {b['source']}\n")
        switch_summary = aggregate(switch, ["dataset", "p_browser_switch", "setup", "window", "purchases_included"])
        write(results / "browser_switch.csv", switch_summary)
        index = {(r["dataset"], r["p_browser_switch"], r["setup"], r["window"], r["purchases_included"]): r for r in switch_summary}
        for dataset in dict.fromkeys(r["dataset"] for r in switch_summary):
            body = []
            for p in dict.fromkeys(r["p_browser_switch"] for r in switch_summary):
                row = [p]
                for setup in SETUPS:
                    r = index[(dataset, p, setup, "28d", "returning")]
                    row.append(spread({stat: r[f"connected_to_first_visit_{stat}"] for stat in ("mean", "sd", "min", "max")}))
                body.append(row)
            count = index[(dataset, next(iter(dict.fromkeys(r["p_browser_switch"] for r in switch_summary))), "fpta", "28d", "returning")]["eligible_purchases_mean"]
            lines.append(f"**{DATASET_NAMES[dataset]}: share of purchases connected to the first visit** ({count:.0f} purchases per run)\n")
            lines.append(table(["Probability of a browser switch"] + [SETUP_NAMES[setup] for setup in SETUPS], body))
        by_seed = defaultdict(dict)
        for r in switch:
            if r["window"] == "28d" and r["purchases_included"] == "returning":
                by_seed[(r["dataset"], r["p_browser_switch"], r["seed"])][r["setup"]] = share(r, "correct")
        gap_rows = []
        for (dataset, p) in dict.fromkeys((k[0], k[1]) for k in by_seed):
            for name, (x, y) in GAPS.items():
                diffs = [v[x] - v[y] for k, v in by_seed.items() if k[0] == dataset and k[1] == p]
                gap_rows.append({"dataset": dataset, "p_browser_switch": p, "gap": name, **{k: round(v, 5) for k, v in stats(diffs).items()}})
        write(results / "browser_switch_gaps.csv", gap_rows)
        body = [[DATASET_NAMES[r["dataset"]], r["p_browser_switch"]] + [points(next(g for g in gap_rows if g["dataset"] == r["dataset"] and g["p_browser_switch"] == r["p_browser_switch"] and g["gap"] == name)) for name in ("fpta_minus_script_alone", "fpta_minus_server_cookie")] for r in gap_rows if r["gap"] == "fpta_minus_script_alone"]
        lines.append("Gap in percentage points, computed seed by seed:\n")
        lines.append(table(["Dataset", "Probability of a browser switch", "FPTA minus tracking script alone", "FPTA minus server-set cookie without email or phone matching"], body))

    # ---- One assumption at a time ----------------------------------------------------------
    oat = read(results / "sensitivity_one_at_a_time_runs.csv")
    if oat:
        lines.append("## Sensitivity: one assumption at a time\n")
        lines.append("One assumption is set to the lowest and to the highest value of its range. All others stay at their value. Returning shoppers, 28-day window, a small part of the buyers (see the table at the top). 'Gap' is FPTA minus the tracking script alone, in percentage points of purchases connected to the first visit; mean over seeds, lowest and highest seed in brackets. The sample is small, so the levels are noisy. The changes are less noisy, because each changed run uses the same seeds and the same shoppers as the unchanged run.\n")
        per = defaultdict(dict)
        for r in oat:
            if r["window"] == "28d" and r["purchases_included"] == "returning":
                per[(r["dataset"], r["assumption"], r["end"], r["value"], r["seed"])][r["setup"]] = r
        cells = defaultdict(lambda: defaultdict(dict))  # cell -> measure -> seed -> number
        for (dataset, assumption, end, value, seed), setups in per.items():
            key = (dataset, assumption, end, value)
            for setup, r in setups.items():
                cells[key]["connected_" + setup][seed] = share(r, "correct")
                cells[key]["false_match_" + setup][seed] = share(r, "false_match")
            for name, (a, b) in GAPS.items():
                if a in setups and b in setups:
                    cells[key]["gap_" + name][seed] = share(setups[a], "correct") - share(setups[b], "correct")
        base_cell = {dataset: cells[(dataset, "(none)", "base", "")] for dataset in dict.fromkeys(k[0] for k in cells)}
        out = []
        for (dataset, assumption, end, value), measures in cells.items():
            record = {"dataset": dataset, "assumption": assumption, "end_of_range": end, "value": value, "seeds": len(measures["connected_fpta"])}
            for name, by_seed in measures.items():
                for stat, v in stats(list(by_seed.values())).items():
                    record[f"{name}_{stat}"] = round(v, 5)
            # Change against the run with every assumption at its value, seed by seed.
            for name in ("gap_fpta_minus_script_alone", "gap_fpta_minus_server_cookie", "false_match_fpta", "false_match_pixel", "connected_fpta", "connected_pixel"):
                changes = [by - base_cell[dataset][name][seed] for seed, by in measures[name].items()]
                for stat, v in stats(changes).items():
                    record[f"change_of_{name}_{stat}"] = round(v, 5)
            out.append(record)
        write(results / "sensitivity_one_at_a_time.csv", out)
        index = {(r["dataset"], r["assumption"], r["end_of_range"]): r for r in out}
        g = lambda r, name: {stat: r[f"{name}_{stat}"] for stat in ("mean", "sd", "min", "max")}
        zero = {"mean": 0.0, "sd": 0.0, "min": 0.0, "max": 0.0}
        for dataset in dict.fromkeys(r["dataset"] for r in out):
            base = index[(dataset, "(none)", "base")]
            lines.append(f"**{DATASET_NAMES[dataset]}.** With every assumption at its value: FPTA connects {spread(g(base, 'connected_fpta'))}, the tracking script alone {spread(g(base, 'connected_pixel'))}; gap {points(g(base, 'gap_fpta_minus_script_alone'))}; gap between FPTA and the server-set cookie without email or phone matching {points(g(base, 'gap_fpta_minus_server_cookie'))}; false matches FPTA {spread(g(base, 'false_match_fpta'), 2)}, tracking script alone {spread(g(base, 'false_match_pixel'), 2)}.\n")
            names = list(dict.fromkeys(r["assumption"] for r in out if r["dataset"] == dataset and r["assumption"] != "(none)"))

            def change(name, end, measure):
                record = index.get((dataset, name, end))
                return g(record, "change_of_" + measure) if record else zero

            def width(name):
                return max(abs(change(name, end, "gap_fpta_minus_script_alone")["mean"]) for end in ("low", "high"))

            body = []
            for name in sorted(names, key=width, reverse=True):
                r_info = info["ranges_used"][name]
                body.append([
                    f"`{name}`", f"{r_info['low']:g} / {info['values_used'][name]:g} / {r_info['high']:g}",
                    points(change(name, "low", "gap_fpta_minus_script_alone")), points(change(name, "high", "gap_fpta_minus_script_alone")),
                    f"{100 * change(name, 'low', 'gap_fpta_minus_server_cookie')['mean']:+.1f} / {100 * change(name, 'high', 'gap_fpta_minus_server_cookie')['mean']:+.1f}",
                    f"{100 * change(name, 'low', 'connected_fpta')['mean']:+.1f} / {100 * change(name, 'high', 'connected_fpta')['mean']:+.1f}",
                    f"{100 * change(name, 'low', 'connected_pixel')['mean']:+.1f} / {100 * change(name, 'high', 'connected_pixel')['mean']:+.1f}",
                    f"{100 * change(name, 'low', 'false_match_fpta')['mean']:+.2f} / {100 * change(name, 'high', 'false_match_fpta')['mean']:+.2f}",
                    f"{100 * change(name, 'low', 'false_match_pixel')['mean']:+.2f} / {100 * change(name, 'high', 'false_match_pixel')['mean']:+.2f}",
                ])
            lines.append("All columns after the range are changes in percentage points against the run with every assumption at its value, computed seed by seed. Where a range ends at the value itself, the change is 0. Rows are sorted by the size of the change of the gap.\n")
            lines.append(table(["Assumption", "Lowest / value / highest", "Change of the gap at the lowest value", "Change of the gap at the highest value", "Change of the gap to the server-set cookie (lowest / highest)", "Change of FPTA connected (lowest / highest)", "Change of script alone connected (lowest / highest)", "Change of FPTA false matches (lowest / highest)", "Change of script alone false matches (lowest / highest)"], body))

    # ---- Joint draws -----------------------------------------------------------------------
    joint = read(results / "sensitivity_joint_draws.csv")
    if joint:
        lines.append("## Sensitivity: all assumptions at once\n")
        names = list(info["ranges_used"])
        lines.append(f"{info['joint_draws']} random draws. In each draw every assumption that has a range gets a value drawn uniformly from its range. The draws use the seeds in turn. Returning shoppers, 28-day window. For each outcome we fit a linear regression on the standardised assumptions. The standardised regression coefficient says how many standard deviations the outcome moves when the assumption moves by one standard deviation. R² says how much of the variation the linear fit explains. Spearman is the rank correlation between the assumption and the outcome.\n")
        draws = defaultdict(dict)
        for r in joint:
            draws[(r["dataset"], r["draw"])][r["setup"]] = r
        out, dist = [], []
        for dataset in dict.fromkeys(k[0] for k in draws):
            members = [v for k, v in draws.items() if k[0] == dataset]
            x = np.array([[float(m["fpta"][name]) for name in names] for m in members])
            outcomes = {name: np.array([share(m[a], "correct") - share(m[b], "correct") for m in members]) for name, (a, b) in GAPS.items()}
            for setup in SETUPS:
                outcomes["connected_" + setup] = np.array([share(m[setup], "correct") for m in members])
                outcomes["false_match_" + setup] = np.array([share(m[setup], "false_match") for m in members])
            z = (x - x.mean(axis=0)) / x.std(axis=0)
            design = np.column_stack([np.ones(len(z)), z])
            ranks_x = np.argsort(np.argsort(x, axis=0), axis=0)
            for outcome, y in outcomes.items():
                dist.append({"dataset": dataset, "outcome": outcome, "draws": len(y), "mean": round(float(y.mean()), 5), "sd": round(float(y.std(ddof=1)), 5), "min": round(float(y.min()), 5), "p05": round(float(np.percentile(y, 5)), 5), "median": round(float(np.median(y)), 5), "p95": round(float(np.percentile(y, 95)), 5), "max": round(float(y.max()), 5), "share_of_draws_above_zero": round(float((y > 0).mean()), 4)})
                if y.std() == 0:
                    continue
                beta, *_ = np.linalg.lstsq(design, y, rcond=None)
                fitted = design @ beta
                r2 = 1 - ((y - fitted) ** 2).sum() / ((y - y.mean()) ** 2).sum()
                ranks_y = np.argsort(np.argsort(y))
                for i, name in enumerate(names):
                    out.append({"dataset": dataset, "outcome": outcome, "assumption": name, "standardised_regression_coefficient": round(float(beta[i + 1] / y.std()), 4), "spearman_rank_correlation": round(float(np.corrcoef(ranks_x[:, i], ranks_y)[0, 1]), 4), "r_squared_of_fit": round(float(r2), 4)})
        write(results / "sensitivity_joint.csv", out)
        write(results / "sensitivity_joint_outcomes.csv", dist)
        body = []
        for r in dist:
            if r["outcome"].startswith("fpta_minus") or r["outcome"] in ("false_match_fpta", "false_match_pixel", "false_match_server_cookie"):
                digits = 2 if r["outcome"].startswith("false") else 1
                unit = (lambda v: pct(v, digits)) if r["outcome"].startswith("false") else (lambda v: f"{100 * v:+.1f}")
                body.append([DATASET_NAMES[r["dataset"]], r["outcome"].replace("_", " "), unit(r["median"]), unit(r["p05"]), unit(r["p95"]), unit(r["min"]), unit(r["max"]), pct(r["share_of_draws_above_zero"], 0)])
        lines.append("Spread of the outcomes over the draws (gaps in percentage points, false matches as a share of purchases):\n")
        lines.append(table(["Dataset", "Outcome", "Median", "5th percentile", "95th percentile", "Lowest", "Highest", "Draws above zero"], body))
        for outcome, title in (("fpta_minus_script_alone", "Which assumptions decide the gap between FPTA and the tracking script alone"), ("fpta_minus_server_cookie", "Which assumptions decide the gap between FPTA and the server-set cookie without email or phone matching"), ("false_match_fpta", "Which assumptions decide the false matches of FPTA")):
            lines.append(f"**{title}** (six largest standardised regression coefficients per dataset)\n")
            body = []
            for dataset in dict.fromkeys(r["dataset"] for r in out):
                chosen = sorted((r for r in out if r["dataset"] == dataset and r["outcome"] == outcome), key=lambda r: -abs(r["standardised_regression_coefficient"]))[:6]
                for r in chosen:
                    body.append([DATASET_NAMES[dataset], f"`{r['assumption']}`", f"{r['standardised_regression_coefficient']:+.2f}", f"{r['spearman_rank_correlation']:+.2f}", f"{r['r_squared_of_fit']:.2f}"])
            lines.append(table(["Dataset", "Assumption", "Standardised regression coefficient", "Spearman", "R² of the fit"], body))

    lines.append("## Assumed values used in this run\n")
    lines.append("Read from `../assumptions.json` when the run started. Long source texts are cut here; `run_info.json` has them in full.\n")
    body = []
    for name, value in info["values_used"].items():
        r = info["ranges_used"].get(name)
        source = info["sources"][name].replace("|", "/")
        body.append([f"`{name}`", f"{value:g}", f"{r['low']:g} to {r['high']:g}" if r else "none", source if len(source) <= 160 else source[:157] + "..."])
    lines.append(table(["Assumption", "Value", "Range", "Source"], body))
    (results / "summary.md").write_text("\n".join(lines))
    print(f"wrote {results / 'summary.md'}")


if __name__ == "__main__":
    main()
