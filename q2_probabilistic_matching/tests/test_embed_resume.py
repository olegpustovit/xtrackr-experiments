"""Check that embedding training gives the same vectors when it is interrupted and continued.
Run: uv run python tests/test_embed_resume.py"""
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from embed import Visits, train  # noqa: E402

rng = np.random.default_rng(0)
tokens = (rng.zipf(1.3, 60000) % 500).astype(np.int64)
bounds = np.r_[0, np.sort(rng.choice(np.arange(1, 60000), 9000, replace=False)), 60000]
corpus = Visits(tokens, bounds)
cfg = dict(dim=16, window=5, negative=5, min_count=3, seed=1)
with tempfile.TemporaryDirectory() as d:
    full = train(corpus, cfg, 4, Path(d) / "a.model", "k", log=lambda s: None)
    again = train(corpus, cfg, 4, Path(d) / "b.model", "k", log=lambda s: None)
    assert train(corpus, cfg, 4, Path(d) / "c.model", "k", stop_after=1, log=lambda s: None) is None
    assert train(corpus, cfg, 4, Path(d) / "c.model", "k", stop_after=2, log=lambda s: None) is None
    resumed = train(corpus, cfg, 4, Path(d) / "c.model", "k", log=lambda s: None)
assert np.array_equal(full.wv.vectors, again.wv.vectors), "two full trainings differ"
assert np.array_equal(full.wv.vectors, resumed.wv.vectors), "interrupted training differs from full training"
print("ok: full, repeated and interrupted training give identical vectors")
