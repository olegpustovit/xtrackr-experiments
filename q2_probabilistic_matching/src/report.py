"""Build results/summary.csv and results/summary.md from the per-run result files."""
import csv
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RES = HERE / "results"
ASSUME = json.loads((HERE.parent / "assumptions.json").read_text())["assumptions"]
MAIN_GAP = float(ASSUME["safari_script_storage_days"]["value"])

NAMES = {
    "random": "Random guess (expected value)",
    "tfidf_nn": "1a. TF-IDF cosine, nearest neighbour",
    "jaccard_nn": "1b. Jaccard, nearest neighbour",
    "item2vec_nn": "1c. item2vec embedding cosine, nearest neighbour",
    "mutual_tfidf": "2a. Mutual best match, TF-IDF cosine",
    "mutual_gap": "2b. Mutual best match, IDF weights + time gap model",
    "strong_signal": "3. Decide only at a cart or purchase event",
    "fs_nn": "4a. Fellegi-Sunter style weight (IDF + time gap), best candidate",
    "classifier": "4b. Learned matcher (gradient boosting on pair features)",
}
DATASETS = {"otto": "OTTO", "retailrocket": "RetailRocket"}


def read(path):
    if not path.exists():
        return []
    with open(path) as f:
        return list(csv.DictReader(f))


def num(x):
    try:
        v = float(x)
        return v
    except (TypeError, ValueError):
        return float("nan")


def agg(vals):
    vals = [v for v in vals if v == v]
    if not vals:
        return dict(mean=float("nan"), sd=float("nan"), min=float("nan"), max=float("nan"), n=0)
    return dict(mean=st.fmean(vals), sd=st.stdev(vals) if len(vals) > 1 else 0.0, min=min(vals), max=max(vals), n=len(vals))


def pct(a, digits=1):
    if a["n"] == 0:
        return "n/a"
    return f"{100*a['mean']:.{digits}f} ({100*a['min']:.{digits}f}–{100*a['max']:.{digits}f})"


def fmt_n(n):
    return f"{int(n):,}"


METRICS = ["right_share", "false_share", "unmatched_share", "new_false_share", "precision", "false_match_rate",
           "right_share_purchase_visits"]


def summarise(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["dataset"], num(r["gap_days"]), int(r["shop_size"]), num(r["new_weight"]), r["method"], r["point"])].append(r)
    out = {}
    for k, rs in groups.items():
        d = {m: agg([num(r.get(m)) for r in rs]) for m in METRICS}
        d["seeds"] = len(rs)
        # runs in which nothing was accepted have no precision; count them
        d["runs_with_accepted"] = sum(1 for r in rs if num(r.get("precision")) == num(r.get("precision")))
        out[k] = d
    return out


def main():
    runs = read(RES / "runs_main.csv") + read(RES / "runs_gaps.csv")
    ctx = read(RES / "context_main.csv") + read(RES / "context_gaps.csv")
    S = summarise(runs)
    with open(RES / "summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "gap_days", "shop_size", "new_weight", "method", "point", "seeds", "runs_with_accepted"] +
                   [f"{m}_{s}" for m in METRICS for s in ("mean", "sd", "min", "max")])
        for k in sorted(S):
            d = S[k]
            w.writerow(list(k) + [d["seeds"], d["runs_with_accepted"]] +
                       [f"{d[m][s]:.6g}" for m in METRICS for s in ("mean", "sd", "min", "max")])

    cg = defaultdict(list)
    for c in ctx:
        cg[(c["dataset"], num(c["gap_days"]), int(c["shop_size"]))].append(c)
    L = []
    A = L.append
    A("# Question 2: summary of results\n")
    A("Built by `src/report.py` from `runs_main.csv`, `runs_gaps.csv`, `context_main.csv` and `context_gaps.csv`. "
      "Every cell is the mean over seeds, with the lowest and highest seed in brackets. All shares are in percent.\n")
    info = {}
    for mode in ("main", "gaps"):
        p = RES / f"run_info_{mode}.json"
        if p.exists():
            info[mode] = json.loads(p.read_text())
    if "main" in info:
        A("## Data used\n")
        A("| Dataset | Shoppers used | Products | Events | Days covered | Note |")
        A("|---|---|---|---|---|---|")
        for n, m in info["main"]["datasets"].items():
            note = (f"deterministic sample, 1 in {m['sample_one_in']} of {fmt_n(m['sessions_in_file'])} sessions in the file"
                    if m.get("sample_one_in", 1) > 1 else "all visitors")
            A(f"| {DATASETS[n]} | {fmt_n(m['shoppers'])} | {fmt_n(m['products'])} | {fmt_n(m['events'])} | {m['span_days']} | {note} |")
        A("")

    def ctx_table(keys, title):
        A(f"## {title}\n")
        A("| Dataset | Gap (days) | Shop size | Seeds | Returning visits among queries | Returning visits tested per seed | New shoppers tested per seed | "
          "Allowed earlier profiles per query | Upper bound: returning visits that share a product with their earlier profile | "
          "True profile is the best / in the best 5 / in the best 10 by TF-IDF cosine | Random guess right |")
        A("|---|---|---|---|---|---|---|---|---|---|---|")
        for k in keys:
            cs = cg[k]
            a = lambda name: agg([num(c[name]) for c in cs])
            rnd = S.get((k[0], k[1], k[2], 1.0, "random", "default"))
            A(f"| {DATASETS[k[0]]} | {k[1]:g} | {fmt_n(k[2])} | {len(cs)} | {pct(a('returning_share_of_queries'))} | "
              f"{a('test_returning')['mean']:,.0f} | {a('test_new')['mean']:,.0f} | {a('mean_allowed_candidates')['mean']:,.0f} | "
              f"{pct(a('upper_bound_overlap'))} | {pct(a('tfidf_top1'))} / {pct(a('tfidf_top5'))} / {pct(a('tfidf_top10'))} | "
              f"{pct(rnd['right_share'], 3) if rnd else 'n/a'} |")
        A("")

    main_keys = sorted(k for k in cg if k[1] == MAIN_GAP)
    gap_keys = sorted(k for k in cg if k[1] != MAIN_GAP)
    ctx_table(main_keys, f"Table 1. Setting and reference points, gap of {MAIN_GAP:g} days")

    def method_table(k, w=1.0):
        A("| Method | Right shopper | False match | Left unmatched | New shoppers given a (false) match | Precision of accepted matches |")
        A("|---|---|---|---|---|---|")
        for m, label in NAMES.items():
            d = S.get((k[0], k[1], k[2], w, m, "default"))
            if not d:
                continue
            A(f"| {label} | {pct(d['right_share'])} | {pct(d['false_share'])} | {pct(d['unmatched_share'])} | "
              f"{pct(d['new_false_share'])} | {pct(d['precision'])} |")
        A("")

    A(f"## Table 2. Each method at its own decision rule, gap of {MAIN_GAP:g} days\n")
    A("The first three columns are shares of the returning visits in the test part and add up to 100. "
      "Precision counts false matches of returning visits and of new shoppers, in the ratio recorded in the data.\n")
    for k in main_keys:
        A(f"### {DATASETS[k[0]]}, shop size {fmt_n(k[2])}\n")
        method_table(k)

    def budget_table(k, w=1.0):
        A("| Method | Rule | 1% budget: returning visits matched right | 1%: false match rate found on test | 1%: seeds with any match | "
          "5% budget: returning visits matched right | 5%: false match rate found on test | 5%: seeds with any match |")
        A("|---|---|---|---|---|---|---|---|")
        for m, label in NAMES.items():
            if m == "random":
                continue
            for rule, rl in (("plain", "observed rate"), ("bound", "confidence bound")):
                cells = []
                for alpha in ("0.01", "0.05"):
                    d = S.get((k[0], k[1], k[2], w, m, f"budget_{alpha}_{rule}"))
                    if not d:
                        cells += ["n/a"] * 3
                        continue
                    cells += [pct(d["right_share"], 2), pct(d["false_match_rate"]), f"{d['runs_with_accepted']}/{d['seeds']}"]
                A(f"| {label} | {rl} | " + " | ".join(cells) + " |")
        A("")

    A(f"## Table 3. Accepted matches under a false match budget, gap of {MAIN_GAP:g} days\n")
    A("The threshold is chosen on the calibration part and applied to the test part. "
      "\"Returning visits matched right\" is the share of all returning visits in the test part. "
      "\"False match rate found on test\" is the share of accepted matches that are wrong (0 when nothing is accepted). "
      "\"Observed rate\" picks the loosest threshold whose calibration false match rate is within the budget. "
      "\"Confidence bound\" asks that the upper end of a 90% one-sided Clopper-Pearson interval is within the budget.\n")
    for k in main_keys:
        A(f"### {DATASETS[k[0]]}, shop size {fmt_n(k[2])}\n")
        budget_table(k)

    A("## Table 3b. Precision when the threshold is picked with hindsight\n")
    A("Here the threshold is picked on the test part itself, as the strictest one at which 1% (or 5%) of the returning visits "
      "are matched right. No real system can do this; it shows the best a threshold on this score could give. "
      "\"Seeds\" counts the seeds in which the method reaches that share at all.\n")
    for k in main_keys:
        A(f"### {DATASETS[k[0]]}, shop size {fmt_n(k[2])}\n")
        A("| Method | Precision with 1% of returning visits matched right | Seeds | Precision with 5% matched right | Seeds |")
        A("|---|---|---|---|---|")
        n_seeds = len(cg[k])
        for m, label in NAMES.items():
            if m == "random":
                continue
            cells = []
            for t in ("0.01", "0.05"):
                d = S.get((k[0], k[1], k[2], 1.0, m, f"hindsight_{t}"))
                cells += [pct(d["precision"]), f"{d['seeds']}/{n_seeds}"] if d else ["not reached", f"0/{n_seeds}"]
            A(f"| {label} | " + " | ".join(cells) + " |")
        A("")

    A("## Table 4. Other ratios of new shoppers to returning visits (learned matcher 4b and TF-IDF 1a)\n")
    A("Weight 0: no new shoppers at all. Weight 1: as recorded. The largest weight is 1/p_safari from assumptions.json.\n")
    A("| Dataset | Shop size | New shopper weight | 1a precision when always answering | 4b right at 5% budget (observed rate) | 4b false match rate on test | 4b right at 1% budget (observed rate) | 4b false match rate on test |")
    A("|---|---|---|---|---|---|---|---|")
    weights = sorted({k[3] for k in S})
    for k in main_keys:
        for w in weights:
            a = S.get((k[0], k[1], k[2], w, "tfidf_nn", "default"))
            b5 = S.get((k[0], k[1], k[2], w, "classifier", "budget_0.05_plain"))
            b1 = S.get((k[0], k[1], k[2], w, "classifier", "budget_0.01_plain"))
            if a and b5 and b1:
                A(f"| {DATASETS[k[0]]} | {fmt_n(k[2])} | {w:g} | {pct(a['precision'])} | {pct(b5['right_share'], 2)} | "
                  f"{pct(b5['false_match_rate'])} | {pct(b1['right_share'], 2)} | {pct(b1['false_match_rate'])} |")
    A("")

    if gap_keys:
        ctx_table(sorted(gap_keys + [k for k in main_keys if k[2] == gap_keys[0][2]]),
                  "Table 5. Other gap lengths: setting and reference points")
        A("## Table 6. Other gap lengths: methods\n")
        A("| Dataset | Gap (days) | Shop size | 1a TF-IDF: right / false (always answers) | 2b mutual + gap: right / false | "
          "4b learned, own rule: right / false | 4b right at 5% budget | 4b right at 1% budget |")
        A("|---|---|---|---|---|---|---|---|")
        for k in sorted(gap_keys + [k for k in main_keys if k[2] == gap_keys[0][2]]):
            g = lambda m, p: S.get((k[0], k[1], k[2], 1.0, m, p))
            rf = lambda d: f"{pct(d['right_share'])} / {pct(d['false_share'])}" if d else "n/a"
            b5, b1 = g("classifier", "budget_0.05_plain"), g("classifier", "budget_0.01_plain")
            A(f"| {DATASETS[k[0]]} | {k[1]:g} | {fmt_n(k[2])} | {rf(g('tfidf_nn', 'default'))} | {rf(g('mutual_gap', 'default'))} | "
              f"{rf(g('classifier', 'default'))} | {pct(b5['right_share'], 2) if b5 else 'n/a'} | {pct(b1['right_share'], 2) if b1 else 'n/a'} |")
        A("")

    extra = RES / "extra_checks.md"
    if extra.exists():
        A(extra.read_text())

    A("## Run time and hardware\n")
    for mode, i in info.items():
        A(f"- `{mode}`: {i['seconds']:.0f} s, {i['threads']} threads, {i['machine']} ({i['cpu_count']} cores, {i['ram_gb']} GB RAM), "
          f"{i['system']}, Python {i['python']}. Load average of the machine at the end of the run: {i['load_average']}.")
    for n in DATASETS:
        p = HERE.parent / "data" / "cache" / "q2_probabilistic_matching"
        for fn, what in ((f"{n}_events.json", "reading the raw data"), (f"{n}_item2vec.json", "training the product embedding")):
            if (p / fn).exists():
                m = json.loads((p / fn).read_text())
                A(f"- {DATASETS[n]}, {what}: {m.get('prep_seconds', m.get('seconds'))} s.")
    A("")
    (RES / "summary.md").write_text("\n".join(L))
    print("wrote", RES / "summary.md")


if __name__ == "__main__":
    main()
