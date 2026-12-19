"""Read the raw datasets and write compact event tables to the cache folder.

Output per dataset (data/cache/q2_probabilistic_matching/<name>_events.npz):
  shopper  int32  shopper number 0..n-1 (one OTTO "session" or one RetailRocket "visitorid")
  ts       int32  seconds since the first event in the dataset
  item     int32  product number 0..m-1
  kind     int8   0 = product view, 1 = add to cart, 2 = purchase
Rows are sorted by (shopper, ts). A small JSON file next to it records what was read.
"""
import csv
import json
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
from numba import njit

HERE = Path(__file__).resolve().parent.parent
ROOT = HERE.parent
CACHE = ROOT / "data" / "cache" / "q2_probabilistic_matching"
PARAMS = json.loads((HERE / "params.json").read_text())


@njit(cache=True)
def parse_chunk(buf, one_in, sid_out, aid_out, ts_out, kind_out):
    """Parse complete OTTO JSON lines held in a byte array. No JSON library: the file has one fixed layout,
    {"session":S,"events":[{"aid":A,"ts":T,"type":"clicks"},...]}
    A session is kept when a fixed hash of its id falls in the first 1/one_in (a deterministic sample).
    Returns (lines seen, lines kept, events written, error flag)."""
    n = len(buf)
    i = 0
    n_lines = 0
    n_kept = 0
    m = 0
    while i < n:
        while i < n and (buf[i] < 48 or buf[i] > 57):
            if buf[i] == 10:
                break
            i += 1
        if i >= n:
            break
        if buf[i] == 10:  # empty line
            i += 1
            continue
        sid = 0
        while i < n and 48 <= buf[i] <= 57:
            sid = sid * 10 + (buf[i] - 48)
            i += 1
        n_lines += 1
        keep = ((np.uint64(sid) * np.uint64(2654435761)) % np.uint64(4294967296)) % np.uint64(one_in) == 0
        if not keep:
            while i < n and buf[i] != 10:
                i += 1
            i += 1
            continue
        n_kept += 1
        while True:
            while i < n and buf[i] != 10 and (buf[i] < 48 or buf[i] > 57):
                i += 1
            if i >= n or buf[i] == 10:
                i += 1
                break
            aid = 0
            while 48 <= buf[i] <= 57:
                aid = aid * 10 + (buf[i] - 48)
                i += 1
            while buf[i] < 48 or buf[i] > 57:
                i += 1
            ts = 0
            while 48 <= buf[i] <= 57:
                ts = ts * 10 + (buf[i] - 48)
                i += 1
            while buf[i] != 58:  # the ':' after "type"
                i += 1
            c1 = buf[i + 2]
            c2 = buf[i + 3]
            if c1 == 99 and c2 == 108:    # "cl"icks
                k = 0
            elif c1 == 99 and c2 == 97:   # "ca"rts
                k = 1
            elif c1 == 111:               # "o"rders
                k = 2
            else:
                return n_lines, n_kept, m, 1
            i += 4
            sid_out[m] = sid
            aid_out[m] = aid
            ts_out[m] = ts // 1000
            kind_out[m] = k
            m += 1
    return n_lines, n_kept, m, 0


def otto_chunks(path: Path, member: str):
    """Yield byte blocks that end at a line break. Works for a ZIP archive or a plain text file.
    If the file is cut in the middle (a broken last line), that line is dropped and reported."""
    with open(path, "rb") as f:
        magic = f.read(4)
    raw = zipfile.ZipFile(path).open(member) if magic == b"PK\x03\x04" else open(path, "rb")
    tail = b""
    broken = 0
    try:
        while True:
            try:
                chunk = raw.read(32 << 20)
            except Exception as e:  # a cut archive ends with a decompression error
                print("warning: read stopped early:", repr(e), flush=True)
                chunk = b""
            if not chunk:
                break
            data = tail + chunk
            cut = data.rfind(b"\n") + 1
            tail = data[cut:]
            if cut:
                yield data[:cut], 0
        if tail.strip():
            if tail.rstrip().endswith(b"]}"):
                yield tail + b"\n", 0
            else:
                broken = 1
        yield b"", broken
    finally:
        raw.close()


def prep_otto():
    t0 = time.time()
    path = ROOT / PARAMS["otto_zip"]
    one_in = PARAMS["otto_sample_one_in"]
    n_lines = n_kept = n_broken = 0
    parts = []
    for j, (data, broken) in enumerate(otto_chunks(path, PARAMS["otto_member"])):
        n_broken += broken
        if not data:
            continue
        cap = data.count(b'"aid"')
        s = np.empty(cap, np.int32); a = np.empty(cap, np.int32); t = np.empty(cap, np.int64); k = np.empty(cap, np.int8)
        nl, nk, m, err = parse_chunk(np.frombuffer(data, np.uint8), one_in, s, a, t, k)
        assert err == 0, "unexpected OTTO line format"
        n_lines += nl; n_kept += nk
        parts.append((s[:m].copy(), a[:m].copy(), t[:m].copy(), k[:m].copy()))
        if j % 40 == 0:
            print(f"  otto: {n_lines:,} sessions read, {n_kept:,} kept, {time.time()-t0:.0f}s", flush=True)
    sid = np.concatenate([p[0] for p in parts])
    aid = np.concatenate([p[1] for p in parts])
    ts = np.concatenate([p[2] for p in parts])
    kind = np.concatenate([p[3] for p in parts])
    del parts
    meta = dict(dataset="otto", source=str(path.relative_to(ROOT)), source_bytes=path.stat().st_size,
                sessions_in_file=n_lines, broken_last_lines=n_broken, sample_one_in=one_in,
                sessions_used=n_kept)
    finish("otto", sid, ts, aid, kind, meta, t0)


def prep_retailrocket():
    t0 = time.time()
    path = ROOT / PARAMS["retailrocket_csv"]
    kinds = {"view": 0, "addtocart": 1, "transaction": 2}
    ts, vid, kind, item = [], [], [], []
    with open(path, newline="") as f:
        rd = csv.reader(f)
        header = next(rd)
        assert header[:4] == ["timestamp", "visitorid", "event", "itemid"], header
        for row in rd:
            ts.append(int(row[0])); vid.append(int(row[1])); kind.append(kinds[row[2]]); item.append(int(row[3]))
    meta = dict(dataset="retailrocket", source=str(path.relative_to(ROOT)), source_bytes=path.stat().st_size,
                sample_one_in=1)
    finish("retailrocket", np.array(vid, np.int64), np.array(ts, np.int64) // 1000, np.array(item, np.int64),
           np.array(kind, np.int8), meta, t0)


def finish(name, sid, ts, item, kind, meta, t0):
    o = np.lexsort((ts, sid))
    sid, ts, item, kind = sid[o], ts[o], item[o], kind[o]
    _, shopper = np.unique(sid, return_inverse=True)
    _, item_idx = np.unique(item, return_inverse=True)
    tmin = int(ts.min())
    meta.update(shoppers=int(shopper.max()) + 1, products=int(item_idx.max()) + 1, events=int(len(ts)),
                first_event_unix=tmin, span_days=round(float(ts.max() - tmin) / 86400, 2),
                views=int((kind == 0).sum()), carts=int((kind == 1).sum()), purchases=int((kind == 2).sum()),
                prep_seconds=round(time.time() - t0, 1))
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez(CACHE / f"{name}_events.npz", shopper=shopper.astype(np.int32), ts=(ts - tmin).astype(np.int32),
             item=item_idx.astype(np.int32), kind=kind)
    (CACHE / f"{name}_events.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps(meta), flush=True)


def already_done(name, path, one_in):
    """True when the cache already holds this dataset, read from the same file with the same sample."""
    meta = CACHE / f"{name}_events.json"
    if not (meta.exists() and (CACHE / f"{name}_events.npz").exists()):
        return False
    m = json.loads(meta.read_text())
    return m.get("source_bytes") == path.stat().st_size and m.get("sample_one_in") == one_in


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("retailrocket", "all"):
        if already_done("retailrocket", ROOT / PARAMS["retailrocket_csv"], 1):
            print("retailrocket: already in the cache")
        else:
            prep_retailrocket()
    if which in ("otto", "all"):
        if already_done("otto", ROOT / PARAMS["otto_zip"], PARAMS["otto_sample_one_in"]):
            print("otto: already in the cache")
        else:
            prep_otto()
