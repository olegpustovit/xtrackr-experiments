"""Build the input files for the simulation from the raw datasets.

Output format (one line per shopper, the format xtrackr reads):
    {"session": 7, "events": [{"aid": 12, "ts": 1661200010000, "type": "clicks"}, ...]}
`type` is clicks, carts or orders. `ts` is in milliseconds. Events are sorted by time.

Usage:
    prepare_data.py otto ZIP OUT_DIR --seed N --all-per-million N --buyers-per-million N
    prepare_data.py retailrocket EVENTS_CSV OUT_DIR --seed N --buyers-per-million N

A "buyer" is a shopper (OTTO session or RetailRocket visitor) with at least one purchase.
"""

import argparse
import csv
import io
import json
import re
import sys
import time
import zipfile
from collections import defaultdict
from pathlib import Path

from splitmix import keep_in_sample

SESSION_RE = re.compile(rb'^\{"session":(\d+),')


def otto(args):
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    start = time.time()
    read = broken = buyers_seen = 0
    kept_all = kept_buyers = 0
    first_ts = None
    last_ts = None
    with zipfile.ZipFile(args.input) as archive:
        members = [name for name in archive.namelist() if name.endswith(".jsonl")]
        if len(members) != 1:
            sys.exit(f"expected one .jsonl member in {args.input}, found {members}")
        with archive.open(members[0]) as raw, open(out / "otto_all.jsonl", "wb") as all_file, open(
            out / "otto_buyers.jsonl", "wb"
        ) as buyers_file:
            for line in io.BufferedReader(raw, 1 << 22):
                match = SESSION_RE.match(line)
                # A truncated download ends in a broken last line. Skip it and count it.
                if match is None or not line.endswith(b"}]}\n") and not line.endswith(b"}]}"):
                    broken += 1
                    continue
                read += 1
                session = int(match.group(1))
                buyer = b'"type":"orders"' in line
                buyers_seen += buyer
                if not line.endswith(b"\n"):
                    line += b"\n"
                in_all = keep_in_sample(args.seed, session, args.all_per_million)
                in_buyers = buyer and keep_in_sample(args.seed, session, args.buyers_per_million)
                if in_all or in_buyers:
                    events = json.loads(line)["events"]
                    if events:
                        first_ts = events[0]["ts"] if first_ts is None else min(first_ts, events[0]["ts"])
                        last_ts = events[-1]["ts"] if last_ts is None else max(last_ts, events[-1]["ts"])
                if in_all:
                    all_file.write(line)
                    kept_all += 1
                if in_buyers:
                    buyers_file.write(line)
                    kept_buyers += 1
    meta = {
        "dataset": "otto",
        "source_file": Path(args.input).name,
        "sessions_read": read,
        "broken_lines_skipped": broken,
        "sessions_with_a_purchase": buyers_seen,
        "sample_seed": args.seed,
        "otto_all.jsonl": {"per_million": args.all_per_million, "sessions": kept_all},
        "otto_buyers.jsonl": {"per_million": args.buyers_per_million, "sessions": kept_buyers},
        "first_event_ms_in_samples": first_ts,
        "last_event_ms_in_samples": last_ts,
        "seconds": round(time.time() - start, 1),
    }
    (out / "otto_meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(json.dumps(meta))


KIND = {"view": "clicks", "addtocart": "carts", "transaction": "orders"}
RANK = {"clicks": 0, "carts": 1, "orders": 2}


def retailrocket(args):
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    start = time.time()
    visitors = defaultdict(list)
    rows = 0
    with open(args.input, newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        if header != ["timestamp", "visitorid", "event", "itemid", "transactionid"]:
            sys.exit(f"unexpected header {header}")
        for ts, visitor, event, item, transaction in reader:
            rows += 1
            visitors[int(visitor)].append((int(ts), RANK[KIND[event]], int(item), transaction))
    buyers = buyers_seen = 0
    transactions = item_rows = 0
    lines = []
    for visitor, events in visitors.items():
        if not any(rank == 2 for _, rank, _, _ in events):
            continue
        buyers_seen += 1
        if not keep_in_sample(args.seed, visitor, args.buyers_per_million):
            continue
        buyers += 1
        # Sort by time. At the same millisecond: view, then add to cart, then purchase.
        events.sort(key=lambda event: (event[0], event[1]))
        kept = []
        seen = set()
        for ts, rank, item, transaction in events:
            if rank == 2:
                item_rows += 1
                # One purchase per transaction ID: keep its first row, drop its other items.
                if transaction in seen:
                    continue
                seen.add(transaction)
                transactions += 1
            kept.append({"aid": item, "ts": ts, "type": ("clicks", "carts", "orders")[rank]})
        lines.append((kept[0]["ts"], visitor, kept))
    # Shoppers in order of their first event, like OTTO sessions.
    lines.sort(key=lambda line: (line[0], line[1]))
    with open(out / "retailrocket_buyers.jsonl", "w") as handle:
        for _, visitor, kept in lines:
            handle.write(json.dumps({"session": visitor, "events": kept}, separators=(",", ":")) + "\n")
    meta = {
        "dataset": "retailrocket",
        "source_file": Path(args.input).name,
        "event_rows_read": rows,
        "visitors_read": len(visitors),
        "visitors_with_a_purchase": buyers_seen,
        "sample_seed": args.seed,
        "retailrocket_buyers.jsonl": {"per_million": args.buyers_per_million, "sessions": buyers},
        "purchase_item_rows_in_sample": item_rows,
        "purchases_in_sample_after_joining_items_of_one_transaction": transactions,
        "seconds": round(time.time() - start, 1),
    }
    (out / "retailrocket_meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(json.dumps(meta))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("otto")
    p.add_argument("input")
    p.add_argument("out_dir")
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--all-per-million", type=int, required=True)
    p.add_argument("--buyers-per-million", type=int, required=True)
    p.set_defaults(run=otto)
    p = sub.add_parser("retailrocket")
    p.add_argument("input")
    p.add_argument("out_dir")
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--buyers-per-million", type=int, required=True)
    p.set_defaults(run=retailrocket)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
