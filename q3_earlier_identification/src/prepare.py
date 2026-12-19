"""Read the raw datasets once and write small caches.

Each cache line is one shopper: [id, [[ts_ms, kind], ...]] with kind 0 = page view,
1 = add to cart, 2 = order. Events are sorted by time. Orders with the same time in
one session count as one order (the rest are dropped), as in xtrackr's 'order' unit.

OTTO: the raw file is a ZIP archive. We stream it and keep a deterministic sample of
sessions (hash of the session ID). A broken last line (truncated file) is skipped.
RetailRocket: all visitors are kept; one visitor ID is treated as one shopper.
"""
import csv
import io
import gzip
import json
import os
import re
import sys
import time
import zipfile
import zlib

from common import CACHE, OTTO_MEMBER, OTTO_ZIP, RR_CSV, keep_session

KIND = {"clicks": 0, "carts": 1, "orders": 2, "view": 0, "addtocart": 1, "transaction": 2}
SESSION_RE = re.compile(rb'"session":\s*(\d+)')


def compact(events):
    """Sort by time, keep one order per timestamp."""
    events.sort(key=lambda e: e[0])
    out, last_order = [], None
    for ts, k in events:
        if k == 2:
            if ts == last_order:
                continue
            last_order = ts
        out.append([ts, k])
    return out


def otto_lines(path):
    """Yield raw lines of the OTTO jsonl, from a ZIP (complete or truncated) or a plain file."""
    with open(path, "rb") as f:
        magic = f.read(4)
    if magic != b"PK\x03\x04":
        with open(path, "rb") as f:
            yield from f
        return
    try:
        z = zipfile.ZipFile(path)
        with io.BufferedReader(z.open(OTTO_MEMBER), 1 << 22) as f:
            yield from f
        return
    except (zipfile.BadZipFile, KeyError, EOFError, zlib.error):
        pass
    # Truncated archive: read the deflate stream from the first local header.
    import struct
    with open(path, "rb") as f:
        h = f.read(30)
        nl, xl = struct.unpack("<HH", h[26:30])
        f.read(nl + xl)
        d = zlib.decompressobj(-15)
        buf = b""
        while True:
            c = f.read(1 << 22)
            if not c:
                break
            try:
                buf += d.decompress(c)
            except zlib.error:
                break
            lines = buf.split(b"\n")
            buf = lines.pop()
            yield from (ln + b"\n" for ln in lines)


def prepare_otto(per_million, salt):
    out_path = os.path.join(CACHE, f"otto_{per_million}.jsonl.gz")
    seen = kept = broken = events = 0
    t0 = time.time()
    with gzip.open(out_path + ".tmp", "wt") as out:
        for line in otto_lines(OTTO_ZIP):
            m = SESSION_RE.search(line, 0, 64)
            if not m:
                broken += 1
                continue
            seen += 1
            sid = int(m.group(1))
            if not keep_session(sid, salt, per_million):
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                broken += 1  # e.g. a cut last line
                continue
            ev = compact([[e["ts"], KIND[e["type"]]] for e in d["events"]])
            out.write(json.dumps([sid, ev], separators=(",", ":")) + "\n")
            kept += 1
            events += len(ev)
    os.replace(out_path + ".tmp", out_path)
    meta = {"dataset": "otto", "source": OTTO_ZIP, "sessions_read": seen, "sessions_kept": kept,
            "events_kept": events, "broken_lines_skipped": broken, "per_million": per_million,
            "salt": salt, "seconds": round(time.time() - t0, 1)}
    with open(os.path.join(CACHE, f"otto_{per_million}.meta.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(meta)


def prepare_rr():
    out_path = os.path.join(CACHE, "retailrocket.jsonl.gz")
    t0 = time.time()
    by_visitor = {}
    rows = 0
    with open(RR_CSV, newline="") as f:
        for row in csv.DictReader(f):
            rows += 1
            by_visitor.setdefault(int(row["visitorid"]), []).append([int(row["timestamp"]), KIND[row["event"]]])
    events = 0
    with gzip.open(out_path + ".tmp", "wt") as out:
        for vid in sorted(by_visitor):
            ev = compact(by_visitor[vid])
            events += len(ev)
            out.write(json.dumps([vid, ev], separators=(",", ":")) + "\n")
    os.replace(out_path + ".tmp", out_path)
    meta = {"dataset": "retailrocket", "source": RR_CSV, "rows_read": rows, "visitors": len(by_visitor),
            "events_kept": events, "seconds": round(time.time() - t0, 1)}
    with open(os.path.join(CACHE, "retailrocket.meta.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(meta)


if __name__ == "__main__":
    os.makedirs(CACHE, exist_ok=True)
    what = sys.argv[1]
    if what == "otto":
        prepare_otto(int(sys.argv[2]), int(sys.argv[3]))
    else:
        prepare_rr()
