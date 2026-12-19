"""Run every tracking setup on both datasets and write results/.

Usage: python run.py --otto-per-million N [--seeds 5]
"""
import argparse
import csv
import hashlib
import gzip
import json
import multiprocessing as mp
import os
import platform
import random
import subprocess
import time

from common import CACHE, RESULTS, keep_session, load_assumptions
from sim import COUNTERS, Setup, realise, run_setup

A, RANGES = load_assumptions()

# ---------------------------------------------------------------- assumption sets and setups

def assumption_set(name, **over):
    """'default': every value from assumptions.json; no second device (as in xtrackr).
    'cookie_loss': Safari caps the server-set cookie at the low end of its range (7 days)
    and some visits use a second device."""
    P = dict(A)
    P["p_second_device"] = 0.0
    if name == "cookie_loss":
        P["safari_server_cookie_days"] = RANGES["safari_server_cookie_days"][0]
        P["p_second_device"] = A["p_second_device"]
    P.update(over)
    return P


ACCS = (0.1, 0.3, 0.5, 1.0)
TRIGGERS = {"cart": ("cart",), "visit2": ("visit2",), "cart_or_visit2": ("cart", "visit2")}


def main_setups():
    s = [Setup("today"),  # FPTA as in xtrackr: permanent browser ID in the link
         Setup("no_link", link="none"),
         Setup("token", link="token"),
         Setup("token_every_switch", link="token", carry=1.0)]
    for t, trig in TRIGGERS.items():
        for a in ACCS:
            s.append(Setup(f"ask_{t}_{int(a * 100)}", asks=trig, acc=a))
    s.append(Setup("ask_visit1_30", asks=("visit1",), acc=0.3))
    s.append(Setup("ask_visit1_100", asks=("visit1",), acc=1.0))
    s.append(Setup("best_all", link="token", carry=1.0, asks=("visit1",), acc=1.0))
    for f in (0.0, 0.05, 0.2, 0.5, 1.0):
        s.append(Setup(f"token_fwd_{int(f * 100)}", link="token", fwd_accept=f))
    return s


def sens_setups():
    return [Setup("today"), Setup("no_link", link="none"), Setup("token", link="token"),
            Setup("ask_cart_30", asks=("cart",), acc=0.3),
            Setup("ask_visit1_100", asks=("visit1",), acc=1.0)]


# Sensitivity: change one assumption at a time to the ends of its range.
SENS = {
    # The forwarded-token chance is (unused) x (opened within lifetime); we vary the second.
    "default": ["safari_server_cookie_days", "p_inapp", "p_inapp_link_carry", "p_login",
                "p_forwarded_link", "p_refuse_consent", "switch_delay_seconds",
                "token_lifetime_minutes", "p_forwarded_open_within_lifetime"],
    "cookie_loss": ["p_safari", "p_second_device", "p_login", "p_refuse_consent",
                    "max_orders_per_shopper"],
}


def cells():
    out = [("default", "main", None, assumption_set("default"), main_setups()),
           ("cookie_loss", "main", None, assumption_set("cookie_loss"), main_setups())]
    for base, names in SENS.items():
        for n in names:
            rng = RANGES.get(n)
            if not rng:
                continue
            for v in rng:
                out.append((base, "sens", f"{n}={v}", assumption_set(base, **{n: v}), sens_setups()))
    return out


# ---------------------------------------------------------------- data and jobs

DATA = {}


OTTO_CACHE_PER_MILLION = 10000  # the cache holds 1% of OTTO sessions
OTTO_SALT = 20260


def load(path, per_million=None):
    """Read a cache. For OTTO, keep the sessions whose hash is below the run rate; this is
    a subset of the cache because the cache used the same hash and salt."""
    out = []
    with gzip.open(path, "rt") as f:
        for line in f:
            sid = int(line[1:line.index(",")])
            if per_million is not None and not keep_session(sid, OTTO_SALT, per_million):
                continue
            # Events stay as raw text until a session lands in a group with an order.
            out.append((sid, line, line.count(",2]")))
    return out


def parse(line):
    return [tuple(e) for e in json.loads(line)[1]]


def init(paths, otto_pm):
    for name, p in paths.items():
        DATA[name] = load(p, otto_pm if name == "OTTO" else None)


GROUP_MEMO = {}


def groups_for(dataset, seed, P):
    """Groups of people who share something. Collision draws come from one stream per
    dataset and seed, in input order, so a different rate keeps the same draws."""
    from sim import make_groups_fast
    key = (dataset, seed) + tuple(P[k] for k in ("p_shared_device", "p_shared_email",
                                                 "p_shared_phone", "p_reassigned_phone",
                                                 "p_forwarded_link", "max_group_size", "max_orders_per_shopper"))
    if key not in GROUP_MEMO:
        if len(GROUP_MEMO) > 4:
            GROUP_MEMO.clear()
        cap = P["max_orders_per_shopper"]
        sessions = [(sid, line, n > 0) for sid, line, n in DATA[dataset] if n <= cap]
        groups = make_groups_fast(sessions, seed, P)
        GROUP_MEMO[key] = [[(sid, parse(line), col) for sid, line, col in g] for g in groups]
    return GROUP_MEMO[key]


def job_keyed(item):
    key, args = item
    rows, sec = job(args)
    return key, rows, sec


def job(args):
    dataset, base, kind, cell, P, setups, seed = args
    t0 = time.time()
    groups = groups_for(dataset, seed, P)
    totals = {s.name: dict.fromkeys(COUNTERS, 0) for s in setups}
    for g in groups:
        users, steps = realise(g, seed, P)
        for s in setups:
            run_setup(users, steps, s, P, totals[s.name])
    rows = []
    for s in setups:
        r = {"dataset": dataset, "world": base, "kind": kind, "cell": cell or "", "setup": s.name,
             "seed": seed, "groups": len(groups)}
        r.update(totals[s.name])
        rows.append(r)
    return rows, time.time() - t0


# ---------------------------------------------------------------- summaries

def share(r, k):
    return r[k] / r["eligible"] if r["eligible"] else 0.0


def stats(xs):
    m = sum(xs) / len(xs)
    return m, min(xs), max(xs)


def fmt(xs, pct=True, digits=1):
    m, lo, hi = stats(xs)
    f = 100 if pct else 1
    return f"{m * f:.{digits}f} [{lo * f:.{digits}f}–{hi * f:.{digits}f}]"


def derived(rows):
    """Per row: shares, and gains against 'today' of the same dataset, cell and seed."""
    base = {(r["dataset"], r["world"], r["kind"], r["cell"], r["seed"]): r
            for r in rows if r["setup"] == "today"}
    for r in rows:
        b = base[(r["dataset"], r["world"], r["kind"], r["cell"], r["seed"])]
        r["connected"] = share(r, "correct")
        r["false_match_share"] = share(r, "false_match")
        r["mixed_share"] = share(r, "mixed_history")
        r["missed_share"] = share(r, "missed")
        r["consent_share"] = share(r, "loss_consent")
        r["gain_points"] = share(r, "correct") - share(b, "correct")
        # Share of today's missed matches (consenting shoppers) that the change recovers.
        r["reached_of_missed"] = (b["missed"] - r["missed"]) / b["missed"] if b["missed"] else 0.0
        m = r["missed"]
        r["missed_new_unidentified_share"] = r["missed_new_unidentified"] / m if m else 0.0
        r["missed_target_browser_never_identified_share"] = r["missed_target_browser_never_identified"] / m if m else 0.0
    return rows


def group_rows(rows, **match):
    out = {}
    for r in rows:
        if all(r[k] == v for k, v in match.items()):
            out.setdefault(r["setup"], []).append(r)
    return out


LABEL = {
    "today": "FPTA today (permanent ID in link, email at checkout)",
    "no_link": "No link at browser switch",
    "token": "One-time token at browser switch",
    "token_every_switch": "One-time token, every switch carries it (best case)",
    "ask_visit1_30": "Ask on first page of every browser, 30%",
    "ask_visit1_100": "Ask on first page of every browser, 100% (ceiling)",
    "best_all": "Ask on first page 100% + token on every switch",
}


WLABEL = {"default": "default assumptions", "cookie_loss": "cookie-loss assumptions"}


def reached_fmt(rs):
    xs = [r["reached_of_missed"] for r in rs]
    if sum(xs) / len(xs) < 0:
        return "worse: more missed"
    return fmt(xs)


def label(name):
    if name in LABEL:
        return LABEL[name]
    if name.startswith("ask_"):
        t, a = name[4:].rsplit("_", 1)
        t = {"cart": "Ask at add to cart", "visit2": "Ask on second visit",
             "cart_or_visit2": "Ask at add to cart or second visit"}[t]
        return f"{t}, {a}% accept"
    if name.startswith("token_fwd_"):
        return f"One-time token, {name[10:]}% of forwarded tokens still accepted"
    return name


def write_summary(rows, info):
    L = ["# Question 3: results", "",
         "All numbers come from a simulation on recorded sessions. Behaviour, timing and orders are real;",
         "browsers, cookies, cookie loss, emails, links and shared devices are added by rule (see README.md).",
         f"Each number is the mean over {info['seeds']} seeds, with [min–max] over seeds.",
         "All shares are of purchases that have an earlier visit in the 28 days before the purchase.",
         "'Connected' = connected to the right shopper's first visit. 'False match' = connected to another person's first visit.",
         "'Missed' = missed match of a shopper who consented (no earlier visit linked, or only a later visit of the same shopper).",
         "'Refused' = the shopper refused consent; no tracking setup may connect these, by design.",
         "Connected + false match + missed + refused = 100%. 'Mixed' = the linked history contains any event of another person.",
         "'Reached' = share of today's missed matches that the change removes.", ""]
    L.append("## Headline")
    L.append("")
    L.append("Connected % and false match % (mean [min–max] over seeds) for the main tracking setups.")
    L.append("")
    L.append("| Dataset | Assumption set | Tracking setup | Connected % | False match % | Missed % |")
    L.append("|---|---|---|---|---|---|")
    for ds in info["datasets"]:
        for w in ("default", "cookie_loss"):
            g = group_rows(rows, dataset=ds, world=w, kind="main")
            for n in ("today", "ask_cart_30", "ask_cart_or_visit2_30", "ask_cart_or_visit2_100",
                      "ask_visit1_100", "no_link", "token", "token_every_switch"):
                rs = g[n]
                L.append(f"| {ds} | {WLABEL[w]} | {label(n)} | {fmt([r['connected'] for r in rs])} | "
                         f"{fmt([r['false_match_share'] for r in rs], digits=2)} | {fmt([r['missed_share'] for r in rs])} |")
    L.append("")
    for ds in info["datasets"]:
        meta = info["datasets"][ds]
        L.append(f"## {ds}")
        L.append("")
        L.append(f"Shoppers used: {meta['sessions_used']:,}. Groups with an order: {meta['groups']:,}. "
                 f"Purchases with an earlier visit (mean per seed): {meta['eligible_mean']:,.0f}.")
        L.append("")
        for w in ("default", "cookie_loss"):
            g = group_rows(rows, dataset=ds, world=w, kind="main")
            L.append(f"### {ds}, {WLABEL[w]}")
            L.append("")
            L.append("| Tracking setup | Connected % | False match % | Missed % | Refused % | Mixed % | Reached % of today's missed |")
            L.append("|---|---|---|---|---|---|---|")
            for s in main_setups():
                rs = g[s.name]
                L.append(f"| {label(s.name)} | {fmt([r['connected'] for r in rs])} | "
                         f"{fmt([r['false_match_share'] for r in rs], digits=2)} | "
                         f"{fmt([r['missed_share'] for r in rs])} | "
                         f"{fmt([r['consent_share'] for r in rs])} | "
                         f"{fmt([r['mixed_share'] for r in rs], digits=2)} | "
                         f"{reached_fmt(rs)} |")
            L.append("")
            L.append("Remaining missed matches: share that are first-time buyers never identified before the purchase, "
                     "and share whose first visit sits in a browser that was never identified.")
            L.append("")
            L.append("| Tracking setup | Missed % of purchases | First-time buyer, never identified before buying (% of missed) | First visit in a never-identified browser (% of missed) |")
            L.append("|---|---|---|---|")
            for n in ("today", "ask_cart_100", "ask_cart_or_visit2_100", "token_every_switch", "ask_visit1_100", "best_all"):
                rs = g[n]
                if sum(r["missed_share"] for r in rs) / len(rs) < 0.002:
                    L.append(f"| {label(n)} | {fmt([r['missed_share'] for r in rs])} | too few missed matches | too few missed matches |")
                    continue
                L.append(f"| {label(n)} | {fmt([r['missed_share'] for r in rs])} | "
                         f"{fmt([r['missed_new_unidentified_share'] for r in rs])} | "
                         f"{fmt([r['missed_target_browser_never_identified_share'] for r in rs])} |")
            L.append("")
        L.append(f"### {ds}, sensitivity (one assumption changed at a time)")
        L.append("")
        L.append("Gain = connected % of the setup minus connected % of FPTA today, in points. False match % is for the setup.")
        L.append("")
        L.append("| Assumption set | Changed assumption | Today: connected % | Today: false match % | Ask at cart 30%: gain | First page 100%: gain | No link: gain | Token: gain | Token: false match % |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        cellnames = []
        for r in rows:
            if r["dataset"] == ds and r["kind"] == "sens" and (r["world"], r["cell"]) not in cellnames:
                cellnames.append((r["world"], r["cell"]))
        for w, c in [(w, "") for w in ("default", "cookie_loss")] + cellnames:
            kind = "main" if c == "" else "sens"
            g = group_rows(rows, dataset=ds, world=w, kind=kind, cell=c)
            gp = lambda n: fmt([r["gain_points"] for r in g[n]])
            L.append(f"| {WLABEL[w]} | {c or '(base values)'} | {fmt([r['connected'] for r in g['today']])} | "
                     f"{fmt([r['false_match_share'] for r in g['today']], digits=2)} | {gp('ask_cart_30')} | "
                     f"{gp('ask_visit1_100')} | {gp('no_link')} | {gp('token')} | "
                     f"{fmt([r['false_match_share'] for r in g['token']], digits=2)} |")
        L.append("")
    L.append("## Run")
    L.append("")
    L.append(f"Wall time of the last call: {info['seconds'] / 60:.1f} minutes (finished jobs are read from the checkpoint). "
             f"Sum of the wall times of all {info['jobs']} jobs: {info['job_seconds_sum'] / 60:.1f} minutes "
             f"with {info['processes']} processes on {info['hardware']}. "
             f"Python {info['python']}. OTTO sample: {info['otto_per_million']} per million sessions.")
    L.append("")
    with open(os.path.join(RESULTS, "summary.md"), "w") as f:
        f.write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--otto-per-million", type=int, required=True)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--processes", type=int, default=2)
    ap.add_argument("--only", default=None, help="run only the main cells (for a quick test)")
    args = ap.parse_args()
    t0 = time.time()
    assert args.otto_per_million <= OTTO_CACHE_PER_MILLION
    paths = {"OTTO": os.path.join(CACHE, f"otto_{OTTO_CACHE_PER_MILLION}.jsonl.gz"),
             "RetailRocket": os.path.join(CACHE, "retailrocket.jsonl.gz")}
    metas = {"OTTO": json.load(open(os.path.join(CACHE, f"otto_{OTTO_CACHE_PER_MILLION}.meta.json"))),
             "RetailRocket": json.load(open(os.path.join(CACHE, "retailrocket.meta.json")))}
    cap = A["max_orders_per_shopper"]
    for ds, pm in (("OTTO", args.otto_per_million), ("RetailRocket", None)):
        d = load(paths[ds], pm)
        metas[ds]["sessions_used_in_run"] = len(d)
        metas[ds]["ids_above_order_cap"] = sum(1 for _, _, n in d if n > cap)
        metas[ds]["orders_of_ids_above_order_cap"] = sum(n for _, _, n in d if n > cap)
        metas[ds]["orders_total"] = sum(n for _, _, n in d)
        del d
    seeds = [1000 + i for i in range(args.seeds)]
    jobs = []
    for ds in paths:
        for base, kind, cell, P, setups in cells():
            if args.only and kind != "main":
                continue
            for seed in seeds:
                jobs.append((ds, base, kind, cell, P, setups, seed))
    # Checkpoint: finished jobs are kept in a file whose name depends on the code, the
    # assumptions and the options, so an interrupted run can continue and a changed run
    # starts fresh.
    # The key covers everything that decides the numbers: simulation code, assumptions,
    # options, data files and the full list of jobs (every value and every setup).
    h = hashlib.sha256()
    for p in ("sim.py", "common.py"):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), p), "rb") as f:
            h.update(f.read())
    h.update(json.dumps([A, RANGES], sort_keys=True).encode())  # values and ranges, not descriptions
    h.update(f"{args.otto_per_million} {args.seeds}".encode())
    for p in paths.values():
        h.update(f"{p} {os.path.getsize(p)}".encode())
    for j in jobs:
        h.update(repr((j[:4], sorted(j[4].items()), [vars(x) for x in j[5]], j[6])).encode())
    ckpt = os.path.join(CACHE, f"checkpoint_v3_{h.hexdigest()[:16]}.jsonl")
    log = open(os.path.join(CACHE, "run.log"), "a")
    done = {}
    if os.path.exists(ckpt):
        with open(ckpt) as f:
            for line in f:
                try:
                    d = json.loads(line)
                except json.JSONDecodeError:
                    continue  # a line cut by an interrupted run
                done[d["key"]] = d
    def jkey(j):
        return f"{j[0]}|{j[1]}|{j[2]}|{j[3]}|{j[6]}"
    todo = [j for j in jobs if jkey(j) not in done]
    print(f"{len(jobs)} jobs, {len(jobs) - len(todo)} already done (checkpoint {ckpt})", file=log, flush=True)
    cpu_prev = sum(d["seconds"] for d in done.values())
    with open(ckpt, "a") as out, mp.Pool(args.processes, initializer=init, initargs=(paths, args.otto_per_million)) as pool:
        for i, (key, rs, sec) in enumerate(pool.imap_unordered(job_keyed, [(jkey(j), j) for j in todo])):
            d = {"key": key, "rows": rs, "seconds": sec}
            done[key] = d
            out.write(json.dumps(d) + "\n")
            out.flush()
            print(f"{time.strftime('%H:%M:%S')} {len(done)}/{len(jobs)} jobs, last {sec:.1f}s ({key})", file=log, flush=True)
    rows = [r for j in jobs for r in done[jkey(j)]["rows"]]
    job_seconds = sum(d["seconds"] for d in done.values())
    rows = derived(rows)
    os.makedirs(RESULTS, exist_ok=True)
    keys = ["assumption_set" if k == "world" else k for k in rows[0].keys()]
    for kind, fname in (("main", "main_by_seed.csv"), ("sens", "sensitivity_by_seed.csv")):
        with open(os.path.join(RESULTS, fname), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            for r in rows:
                if r["kind"] == kind:
                    w.writerow({("assumption_set" if k == "world" else k): (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})
    # Mean and spread per dataset, assumption set, cell, setup.
    agg = {}
    for r in rows:
        agg.setdefault((r["dataset"], r["world"], r["kind"], r["cell"], r["setup"]), []).append(r)
    with open(os.path.join(RESULTS, "summary_table.csv"), "w", newline="") as f:
        w = csv.writer(f)
        mets = ["connected", "false_match_share", "missed_share", "consent_share", "mixed_share",
                "gain_points", "reached_of_missed", "missed_new_unidentified_share",
                "missed_target_browser_never_identified_share"]
        w.writerow(["dataset", "assumption_set", "kind", "cell", "setup", "eligible_mean"] +
                   [f"{m}_{s}" for m in mets for s in ("mean", "min", "max")])
        for k, rs in agg.items():
            line = list(k) + [round(sum(r["eligible"] for r in rs) / len(rs), 1)]
            for m in mets:
                line += [round(x, 6) for x in stats([r[m] for r in rs])]
            w.writerow(line)
    try:
        hw = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
    except OSError:
        hw = platform.processor()
    info = {"seconds": round(time.time() - t0, 1), "job_seconds_sum": round(job_seconds, 1),
            "processes": args.processes, "seeds": len(seeds), "jobs": len(jobs),
            "hardware": f"{hw}, {os.cpu_count()} cores, {platform.system()} (machine shared with other jobs)",
            "python": platform.python_version(), "otto_per_million": args.otto_per_million, "datasets": {}}
    for ds in paths:
        main_today = [r for r in rows if r["dataset"] == ds and r["kind"] == "main" and r["world"] == "default" and r["setup"] == "today"]
        info["datasets"][ds] = {"source_meta": metas[ds],
                                "sessions_used": metas[ds]["sessions_used_in_run"],
                                "groups": main_today[0]["groups"],
                                "eligible_mean": sum(r["eligible"] for r in main_today) / len(main_today)}
    with open(os.path.join(RESULTS, "run_info.json"), "w") as f:
        json.dump(info, f, indent=1)
    write_summary(rows, info)
    print(f"done in {info['seconds']}s")


if __name__ == "__main__":
    main()
