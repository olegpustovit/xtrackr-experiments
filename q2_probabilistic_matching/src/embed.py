"""Train product embeddings (item2vec: word2vec skip-gram with negative sampling on product sequences;
Barkan and Koenigstein 2016) on visits. A visit is a run of events of one shopper with no silence of
visit_gap_minutes or more, so a training sequence never crosses a cookie gap.

Training runs one pass at a time and saves the model after each pass, so an interrupted job continues
where it stopped. The learning rate falls in a straight line over all passes, as in one long call.

Output: data/cache/q2_probabilistic_matching/<name>_item2vec.npy  (products x dim, zero rows = no vector)
"""
import hashlib
import json
import sys
import time

import numpy as np
from gensim.models import Word2Vec

from q2lib import ASSUME, CACHE, PARAMS, load_events

ALPHA_START, ALPHA_END = 0.025, 0.0001   # the gensim defaults


class Visits:
    def __init__(self, tokens, bounds):
        self.tokens, self.bounds = tokens, bounds

    def __iter__(self):
        tk, b = self.tokens, self.bounds
        for i in range(len(b) - 1):
            yield tk[b[i]:b[i + 1]].tolist()


def train(corpus, cfg, epochs, ckpt, key, stop_after=None, log=print):
    """Train for `epochs` passes, saving after each. Returns the model, or None when stop_after passes
    were done in this call (used by the test to imitate an interrupted job)."""
    meta_path = ckpt.with_suffix(".json")
    done = 0
    model = None
    if ckpt.exists() and meta_path.exists():
        m = json.loads(meta_path.read_text())
        if m.get("key") == key:
            model, done = Word2Vec.load(str(ckpt)), int(m["passes_done"])
            log(f"  continuing after pass {done}")
    if model is None:
        # one worker thread, so that the result is the same on every run
        model = Word2Vec(vector_size=cfg["dim"], window=cfg["window"], min_count=cfg["min_count"], sg=1,
                         negative=cfg["negative"], workers=1, seed=cfg["seed"])
        model.build_vocab(corpus)
    t0 = time.time()
    step = (ALPHA_START - ALPHA_END) / epochs
    for e in range(done, epochs):
        model.train(corpus, total_examples=model.corpus_count, epochs=1,
                    start_alpha=ALPHA_START - step * e, end_alpha=ALPHA_START - step * (e + 1))
        model.save(str(ckpt))
        meta_path.write_text(json.dumps(dict(key=key, passes_done=e + 1)))
        log(f"  pass {e + 1} of {epochs} done, {time.time() - t0:.0f}s in this call")
        if stop_after is not None and e + 1 - done >= stop_after:
            return None
    return model


def main(name):
    t0 = time.time()
    cfg = PARAMS["embedding"]
    ev, meta_ev = load_events(name)
    sh, ts, item = ev["shopper"], ev["ts"], ev["item"]
    vgap = int(ASSUME["visit_gap_minutes"]["value"]) * 60
    new_visit = np.r_[True, (sh[1:] != sh[:-1]) | ((ts[1:] - ts[:-1]) >= vgap)]
    # drop a product repeated right after itself inside a visit
    keep = new_visit | np.r_[True, item[1:] != item[:-1]]
    visit = np.cumsum(new_visit)[keep] - 1
    tokens = item[keep]
    sizes = np.bincount(visit)
    long_enough = sizes[visit] >= 2            # a visit with one product has no context to learn from
    tokens, visit = tokens[long_enough], visit[long_enough]
    # optional cap on training size: keep every k-th visit
    k = int(np.ceil(len(tokens) / cfg["max_tokens"])) if cfg.get("max_tokens") else 1
    if k > 1:
        sel = (visit % k) == 0
        tokens, visit = tokens[sel], visit[sel]
    bounds = np.r_[0, np.flatnonzero(visit[1:] != visit[:-1]) + 1, len(visit)]
    # number of passes over the data: a fixed total amount of training, within limits
    epochs = int(min(cfg["max_epochs"], max(cfg["min_epochs"], round(cfg["token_steps"] / len(tokens)))))
    print(f"{name}: {len(tokens):,} tokens in {len(bounds)-1:,} visits (every {k}. visit), {epochs} passes", flush=True)
    key = hashlib.sha256(json.dumps([cfg, vgap, epochs, len(tokens), meta_ev["events"], meta_ev["shoppers"]],
                                    sort_keys=True).encode()).hexdigest()[:16]
    done = CACHE / f"{name}_item2vec.json"
    if done.exists() and (CACHE / f"{name}_item2vec.npy").exists() and json.loads(done.read_text()).get("key") == key:
        print(f"{name}: embedding already in the cache", flush=True)
        return
    ckpt = CACHE / f"{name}_item2vec_checkpoint.model"
    model = train(Visits(tokens, bounds), cfg, epochs, ckpt, key, log=lambda s: print(s, flush=True))
    n_items = int(item.max()) + 1
    E = np.zeros((n_items, cfg["dim"]), np.float32)
    keys = np.fromiter(model.wv.key_to_index.keys(), dtype=np.int64, count=len(model.wv.key_to_index))
    E[keys] = model.wv.vectors
    np.save(CACHE / f"{name}_item2vec.npy", E)
    meta = dict(dataset=name, training_tokens=int(len(tokens)), training_visits=int(len(bounds) - 1),
                every_kth_visit=k, products_with_vector=int(len(keys)), products=n_items,
                events_on_products_with_vector=float(np.isin(item, keys).mean()),
                epochs=epochs, key=key, seconds=round(time.time() - t0, 1), **cfg)
    (CACHE / f"{name}_item2vec.json").write_text(json.dumps(meta, indent=2) + "\n")
    for p in CACHE.glob(f"{name}_item2vec_checkpoint.*"):
        p.unlink()
    print(json.dumps(meta), flush=True)


if __name__ == "__main__":
    for n in (sys.argv[1:] or ["retailrocket", "otto"]):
        main(n)
