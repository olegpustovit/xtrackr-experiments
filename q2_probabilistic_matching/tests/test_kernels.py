"""Check the fast search code against a slow, obvious version on small random data.
Run: uv run python tests/test_kernels.py"""
import sys
from pathlib import Path

import numpy as np
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import q2lib  # noqa: E402
from q2lib import DAY, embedding_search, reverse_best, search, tfidf  # noqa: E402


def one_case(seed):
    rng = np.random.default_rng(seed)
    nf, ni, G, K = 400, 60, 7 * DAY, 3
    X = sp.random(nf, ni, density=0.06, random_state=seed, format="csr", dtype=np.float32)
    X.data[:] = rng.integers(1, 4, len(X.data))
    X = X[np.diff(X.indptr) > 0]
    nf = X.shape[0]
    S = X.copy(); S.data[:] = (rng.random(len(S.data)) < 0.2); S.eliminate_zeros()
    start = rng.integers(0, 40 * DAY, nf).astype(np.int64)
    end = start + rng.integers(0, 3 * DAY, nf)
    shopper = rng.integers(0, nf // 2, nf).astype(np.int32)
    W, idf = tfidf(X)
    nitems = np.diff(W.indptr).astype(np.int32)
    llr = rng.normal(size=60).astype(np.float32)
    oe = np.argsort(end, kind="stable")
    c_end = end[oe]
    qf = np.flatnonzero(start >= G)
    bound = np.searchsorted(c_end, start[qf] - G, side="right").astype(np.int64)
    Wc = W[oe].tocsc(); Wc.sort_indices()
    Bc = X[oe].copy(); Bc.data[:] = 1.0
    bc = (Bc + S[oe]).tocsc(); bc.sort_indices()
    c_strong = (bc.data > 1.5).astype(np.uint8)
    Wq = W[qf]; Wq.sort_indices()
    Bq = X[qf].copy(); Bq.data[:] = 1.0
    both = (Bq + S[qf]).tocsr(); both.sort_indices()
    q_strong = (both.data > 1.5).astype(np.uint8)
    E = rng.normal(size=(ni, 8)).astype(np.float32)
    Fe = np.asarray(W @ E, dtype=np.float32); Fe /= np.linalg.norm(Fe, axis=1, keepdims=True)
    emb_i, emb_s = embedding_search(Fe[qf], Fe[oe], bound, chunk_cells=5000)
    out_c, out_f, diag, top_i, top_s = search(
        Wq.indptr.astype(np.int64), Wq.indices.astype(np.int64), Wq.data, q_strong, bound, start[qf],
        shopper[qf], nitems[qf], Wc.indptr.astype(np.int64), Wc.indices.astype(np.int64), Wc.data, c_strong,
        idf, c_end, shopper[oe], nitems[oe], llr, emb_i, K, 2)

    # slow version with dense matrices
    Xb = (X.toarray() > 0).astype(np.float64)
    Wd = W.toarray().astype(np.float64)
    Sd = S.toarray() > 0
    cand = oe
    cos = Wd[qf] @ Wd[cand].T
    inter = Xb[qf] @ Xb[cand].T
    jac = inter / (Xb[qf].sum(1)[:, None] + Xb[cand].sum(1)[None, :] - inter)
    idfsum = (Xb[qf] * idf[None, :]) @ Xb[cand].T
    gapbin = np.minimum((start[qf][:, None] - c_end[None, :]) // DAY, len(llr) - 1)
    fs = idfsum + llr[np.clip(gapbin, 0, None)]
    strong = ((Xb[qf] * Sd[qf]) * idf[None, :]) @ Xb[cand].T
    cstrong = (Xb[qf] * idf[None, :]) @ (Xb[cand] * Sd[cand]).T
    emb = Fe[qf].astype(np.float64) @ Fe[cand].astype(np.float64).T
    allowed = np.arange(nf)[None, :] < bound[:, None]
    shares = allowed & (inter > 0)
    for a, M in enumerate((cos, jac, fs, strong)):
        ok = shares & (strong > 0) if a == 3 else shares
        for q in range(len(qf)):
            idx = np.flatnonzero(ok[q])
            if len(idx) == 0:
                assert top_i[q, a, 0] == -1
                continue
            got = top_i[q, a, 0]
            assert got >= 0 and ok[q, got], (a, q)
            # the returned candidate has the best score (ties are allowed to differ in the last digits)
            assert M[q, got] >= M[q, idx].max() - 1e-4, (a, q, M[q, got], M[q, idx].max())
            assert abs(top_s[q, a, 0] - M[q, got]) < 1e-4
    for q in range(len(qf)):
        assert diag[q, 0] == bound[q] and diag[q, 1] == shares[q].sum()
        true = shares[q] & (shopper[cand] == shopper[qf[q]])
        assert diag[q, 3] == int(true.any())
        assert diag[q, 7] == (shares[q] & (strong[q] > 0)).sum()
        if true.any():
            better = (cos[q][shares[q]] > cos[q][true].max() + 1e-5).sum()
            assert abs(diag[q, 4] - better) <= (np.abs(cos[q][shares[q]] - cos[q][true].max()) <= 1e-5).sum()
        for j in range(out_c.shape[1]):
            c = out_c[q, j]
            if c < 0:
                continue
            assert allowed[q, c]
            want = (cos[q, c], jac[q, c], inter[q, c], idfsum[q, c], strong[q, c], cstrong[q, c])
            assert np.allclose(out_f[q, j], want, atol=1e-4), (q, j, out_f[q, j], want)
        idx = np.flatnonzero(allowed[q])
        if len(idx) and emb[q, idx].max() > 0:
            assert abs(emb[q, emb_i[q, 0]] - emb[q, idx].max()) < 1e-5
        else:
            assert emb_i[q, 0] == -1

    # mutual best match: best later fragment of each profile
    os_ = np.argsort(start, kind="stable")
    Wst = W[os_].tocsc(); Wst.sort_indices()
    prof = np.arange(nf)
    lower = np.searchsorted(start[os_], end[prof] + G, side="left").astype(np.int64)
    Wp = W[prof]
    rev = reverse_best(Wp.indptr.astype(np.int64), Wp.indices.astype(np.int64), Wp.data, lower, end[prof],
                       Wst.indptr.astype(np.int64), Wst.indices.astype(np.int64), Wst.data, idf, start[os_], llr, 2)
    cos2 = Wd @ Wd[os_].T
    inter2 = Xb @ Xb[os_].T
    gb2 = np.minimum((start[os_][None, :] - end[:, None]) // DAY, len(llr) - 1)
    fs2 = (Xb * idf[None, :]) @ Xb[os_].T + llr[np.clip(gb2, 0, None)]
    ok2 = (np.arange(nf)[None, :] >= lower[:, None]) & (inter2 > 0)
    for p in range(nf):
        idx = np.flatnonzero(ok2[p])
        for col, M in ((0, cos2), (1, fs2)):
            if len(idx) == 0:
                assert rev[p, col] == -1
            else:
                assert ok2[p, rev[p, col]] and M[p, rev[p, col]] >= M[p, idx].max() - 1e-4
    return len(qf)


if __name__ == "__main__":
    total = sum(one_case(s) for s in range(5))
    print(f"ok: fast and slow search agree on {total} queries in 5 random cases")
