"""Shared helpers: paths, deterministic hashing, assumption loading."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.dirname(HERE)
REPO = os.path.dirname(FOLDER)
DATA = os.path.join(REPO, "data")
# Both can be moved for a quick test run on fake data (see test_run.sh).
CACHE = os.environ.get("Q3_CACHE", os.path.join(DATA, "cache", "q3_earlier_identification"))
RESULTS = os.environ.get("Q3_RESULTS", os.path.join(FOLDER, "results"))

OTTO_ZIP = os.path.join(DATA, "otto", "otto-recsys-train.zip")
OTTO_MEMBER = "otto-recsys-train.jsonl"
RR_CSV = os.path.join(DATA, "retailrocket", "events.csv")

MASK = (1 << 64) - 1


def splitmix64(x):
    """One SplitMix64 step on x. Used to pick sessions and to seed random streams."""
    x = (x + 0x9E3779B97F4A7C15) & MASK
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & MASK
    return x ^ (x >> 31)


def keep_session(session, salt, per_million):
    """Deterministic sample: keep a session when its hash falls below the rate."""
    return splitmix64(splitmix64(salt) ^ (session & MASK)) % 1_000_000 < per_million


def load_assumptions():
    """Values from the shared assumptions.json, plus our extra assumptions.

    Returns (values, ranges). Names in both files would be an error.
    """
    with open(os.path.join(REPO, "assumptions.json")) as f:
        shared = json.load(f)["assumptions"]
    with open(os.path.join(FOLDER, "extra_assumptions.json")) as f:
        extra_file = json.load(f)
    extra = extra_file["assumptions"]
    assert not set(shared) & set(extra), set(shared) & set(extra)
    values, ranges = {}, {}
    for name, entry in list(shared.items()) + list(extra.items()):
        values[name] = entry["value"]
        ranges[name] = entry.get("range")
    return values, ranges
