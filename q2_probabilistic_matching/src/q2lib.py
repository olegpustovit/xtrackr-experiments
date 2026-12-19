"""Shared code for Question 2: fragments, similarity scores, and the search for the best earlier profile.

Words used in the code:
  shopper   one true person-like id in the dataset (OTTO "session", RetailRocket "visitorid")
  fragment  everything one shopper did between two silences of at least G days. With a cookie lifetime
            limit of G days the shop sees each fragment under a different cookie, so each fragment is one
            "profile" in the shop's database.
  query     a fragment that starts at least G days after the start of the data ("returning visit" when the
            shopper has an earlier fragment, "new shopper" when not)
  candidate an earlier profile that the query could belong to: any fragment in the shop that ended at
            least G days before the query started
"""
import json
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from numba import njit, prange

HERE = Path(__file__).resolve().parent.parent
ROOT = HERE.parent
CACHE = ROOT / "data" / "cache" / "q2_probabilistic_matching"
PARAMS = json.loads((HERE / "params.json").read_text())
ASSUME = json.loads((ROOT / "assumptions.json").read_text())["assumptions"]
EXTRA = json.loads((HERE / "extra_assumptions.json").read_text())["assumptions"]
DAY = 86400


def load_events(name):
    d = np.load(CACHE / f"{name}_events.npz")
    meta = json.loads((CACHE / f"{name}_events.json").read_text())
    return {k: d[k] for k in d.files}, meta


def build_fragments(ev, gap_days):
    """Cut every shopper's history at each silence of at least gap_days. Returns a dict of per-fragment
    arrays and two sparse matrices (fragment x product): view/cart/purchase counts, and a 0/1 matrix of
    products that were put in the cart or bought in the fragment."""
    sh, ts, item, kind = ev["shopper"], ev["ts"], ev["item"], ev["kind"]
    gap = int(round(gap_days * DAY))
    newu = np.r_[True, sh[1:] != sh[:-1]]
    newf = newu | np.r_[False, (ts[1:] - ts[:-1]) >= gap]
    f = np.cumsum(newf) - 1
    fi = np.flatnonzero(newf)
    n_f = len(fi)
    last = np.r_[fi[1:] - 1, len(sh) - 1]
    n_items = int(item.max()) + 1
    key, cnt = np.unique(f.astype(np.int64) * n_items + item, return_counts=True)
    X = sp.csr_matrix((cnt.astype(np.float32), ((key // n_items).astype(np.int64), (key % n_items).astype(np.int64))),
                      shape=(n_f, n_items))
    strong = kind >= 1
    keys = np.unique(f[strong].astype(np.int64) * n_items + item[strong])
    S = sp.csr_matrix((np.ones(len(keys), np.float32), ((keys // n_items).astype(np.int64), (keys % n_items).astype(np.int64))),
                      shape=(n_f, n_items))
    first_of_shopper = newu[fi]
    # rank of the fragment inside its shopper: 0 for the first fragment, 1 for the second, ...
    idx = np.arange(n_f)
    rank = idx - np.maximum.accumulate(np.where(first_of_shopper, idx, 0))
    fr = dict(shopper=sh[fi].astype(np.int32), start=ts[fi].astype(np.int64), end=ts[last].astype(np.int64),
              rank=rank.astype(np.int32), n_events=np.diff(np.r_[fi, len(sh)]).astype(np.int32),
              has_cart=np.bincount(f, weights=(kind == 1), minlength=n_f) > 0,
              has_order=np.bincount(f, weights=(kind == 2), minlength=n_f) > 0)
    return fr, X, S


def tfidf(X):
    """TF-IDF with sublinear term frequency and smoothed IDF (the scikit-learn defaults for these options),
    rows scaled to length 1. Returns the weighted matrix and the plain log(n/df) weights per product."""
    n = X.shape[0]
    df = np.bincount(X.indices, minlength=X.shape[1]).astype(np.float64)
    idf_smooth = np.log((1.0 + n) / (1.0 + df)) + 1.0
    W = X.copy().astype(np.float32)
    W.data = ((1.0 + np.log(W.data)) * idf_smooth[W.indices]).astype(np.float32)
    norm = np.sqrt(np.asarray(W.multiply(W).sum(1)).ravel())
    W.data /= np.repeat(np.maximum(norm, 1e-12), np.diff(W.indptr)).astype(np.float32)
    idf_plain = np.where(df > 0, np.log(n / np.maximum(df, 1.0)), 0.0).astype(np.float32)
    return W, idf_plain


# features kept per candidate: cosine, jaccard, shared products, sum of idf of shared products,
# strong-signal score (idf of shared products that the QUERY put in the cart or bought),
# idf of shared products that the PROFILE had put in the cart or bought
NF = 6


@njit(cache=True)
def _better(s, i, s2, i2):
    """True when (score s, candidate i) beats (s2, i2). Ties go to the candidate with the later end time."""
    return s > s2 or (s == s2 and i > i2)


@njit(parallel=True, cache=True)
def search(q_indptr, q_items, q_w, q_strong, q_bound, q_start, q_shopper, q_nitems,
           inv_indptr, inv_cand, inv_w, inv_strong, idf, c_end, c_shopper, c_nitems, gap_llr, emb_top, K, n_threads):
    """For every query, score all earlier profiles that share at least one product, and keep the best K
    under each of four scores: TF-IDF cosine, Jaccard, sum of IDF weights plus the time gap term, and the
    strong-signal score (IDF weights of products the query put in the cart or bought). The profiles
    proposed by the embedding search (emb_top) are added to the kept list.

    Candidates are numbered by end time, so "ended at least G days before the query started" is the
    prefix [0, q_bound). Posting lists are sorted, so the loop stops at the bound."""
    nq = len(q_bound)
    nc = len(c_end)
    M = 4 * K + emb_top.shape[1]
    out_c = np.full((nq, M), -1, np.int32)
    out_f = np.zeros((nq, M, NF), np.float32)
    # diag: 0 eligible candidates, 1 candidates sharing a product, 2 eligible true earlier profiles,
    # 3 true profile shares a product (0/1), 4..6 rank of best true profile under cosine/jaccard/fs
    # (0 = best, -1 = true profile shares no product), 7 candidates holding a strong-signal product
    diag = np.full((nq, 8), -1, np.int32)
    # best two candidates and their scores under each of the four scores
    top2_i = np.full((nq, 4, 2), -1, np.int32)
    top2_s = np.zeros((nq, 4, 2), np.float32)
    n_bins = len(gap_llr)
    for t in prange(n_threads):
        cos = np.zeros(nc, np.float32)
        idfsum = np.zeros(nc, np.float32)
        strong = np.zeros(nc, np.float32)
        cstrong = np.zeros(nc, np.float32)
        nsh = np.zeros(nc, np.int32)
        touched = np.empty(nc, np.int32)
        top_s = np.empty((4, K), np.float32)
        top_i = np.empty((4, K), np.int32)
        sc = np.empty(4, np.float32)
        best_true = np.empty(3, np.float32)
        best_true_i = np.empty(3, np.int32)
        for q in range(t, nq, n_threads):
            bound = q_bound[q]
            nt = 0
            for p in range(q_indptr[q], q_indptr[q + 1]):
                it = q_items[p]
                w = q_w[p]
                st = q_strong[p]
                wi = idf[it]
                for r in range(inv_indptr[it], inv_indptr[it + 1]):
                    c = inv_cand[r]
                    if c >= bound:
                        break
                    if nsh[c] == 0:
                        touched[nt] = c
                        nt += 1
                    nsh[c] += 1
                    cos[c] += w * inv_w[r]
                    idfsum[c] += wi
                    if st:
                        strong[c] += wi
                    if inv_strong[r]:
                        cstrong[c] += wi
            for a in range(4):
                for k in range(K):
                    top_s[a, k] = -np.inf
                    top_i[a, k] = -1
            n_true = 0  # true earlier profiles (same shopper) that share a product with the query
            for a in range(3):
                best_true[a] = -np.inf
                best_true_i[a] = -1
            n_strong = 0
            for j in range(nt):
                c = touched[j]
                n = nsh[c]
                gb = (q_start[q] - c_end[c]) // 86400
                if gb >= n_bins:
                    gb = n_bins - 1
                sc[0] = cos[c]
                sc[1] = n / (q_nitems[q] + c_nitems[c] - n)
                sc[2] = idfsum[c] + gap_llr[gb]
                sc[3] = strong[c]
                if strong[c] > 0:
                    n_strong += 1
                for a in range(4):
                    if a == 3 and sc[3] <= 0:
                        continue
                    s = sc[a]
                    if _better(s, c, top_s[a, K - 1], top_i[a, K - 1]):
                        k = K - 1
                        while k > 0 and _better(s, c, top_s[a, k - 1], top_i[a, k - 1]):
                            top_s[a, k] = top_s[a, k - 1]
                            top_i[a, k] = top_i[a, k - 1]
                            k -= 1
                        top_s[a, k] = s
                        top_i[a, k] = c
                if c_shopper[c] == q_shopper[q]:
                    n_true += 1
                    for a in range(3):
                        if _better(sc[a], c, best_true[a], best_true_i[a]):
                            best_true[a] = sc[a]
                            best_true_i[a] = c
            diag[q, 0] = bound
            diag[q, 1] = nt
            diag[q, 3] = 1 if n_true > 0 else 0
            diag[q, 7] = n_strong
            if n_true > 0:
                for a in range(3):
                    rk = 0
                    for j in range(nt):
                        c = touched[j]
                        n = nsh[c]
                        if a == 0:
                            s = cos[c]
                        elif a == 1:
                            s = n / (q_nitems[q] + c_nitems[c] - n)
                        else:
                            gb = (q_start[q] - c_end[c]) // 86400
                            if gb >= n_bins:
                                gb = n_bins - 1
                            s = idfsum[c] + gap_llr[gb]
                        if _better(np.float32(s), c, best_true[a], best_true_i[a]):
                            rk += 1
                    diag[q, 4 + a] = rk
            for a in range(4):
                for k in range(2):
                    if k < K and top_i[a, k] >= 0:
                        top2_i[q, a, k] = top_i[a, k]
                        top2_s[q, a, k] = top_s[a, k]
            # write the kept candidates (no duplicates)
            m = 0
            for a in range(5):
                width = K if a < 4 else emb_top.shape[1]
                for k in range(width):
                    c = top_i[a, k] if a < 4 else emb_top[q, k]
                    if c < 0:
                        continue
                    dup = False
                    for j in range(m):
                        if out_c[q, j] == c:
                            dup = True
                            break
                    if dup:
                        continue
                    out_c[q, m] = c
                    n = nsh[c]
                    out_f[q, m, 0] = cos[c]
                    out_f[q, m, 1] = n / (q_nitems[q] + c_nitems[c] - n)
                    out_f[q, m, 2] = n
                    out_f[q, m, 3] = idfsum[c]
                    out_f[q, m, 4] = strong[c]
                    out_f[q, m, 5] = cstrong[c]
                    m += 1
            for j in range(nt):
                c = touched[j]
                cos[c] = 0.0
                idfsum[c] = 0.0
                strong[c] = 0.0
                cstrong[c] = 0.0
                nsh[c] = 0
    return out_c, out_f, diag, top2_i, top2_s


@njit(parallel=True, cache=True)
def reverse_best(p_indptr, p_items, p_w, p_lower, p_end,
                 inv_indptr, inv_frag, inv_w, idf, f_start, gap_llr, n_threads):
    """For every given profile, find its best LATER fragment (among all fragments of the shop that start
    at least G days after the profile ended) under TF-IDF cosine and under the IDF-plus-time-gap score.
    Fragments are numbered by start time, so the eligible ones are the suffix [p_lower, n).
    Ties go to the fragment that starts first. Returns two arrays of fragment numbers (-1 = none)."""
    npf = len(p_lower)
    nf = len(f_start)
    best = np.full((npf, 2), -1, np.int32)
    n_bins = len(gap_llr)
    for t in prange(n_threads):
        cos = np.zeros(nf, np.float32)
        idfsum = np.zeros(nf, np.float32)
        seen = np.zeros(nf, np.uint8)
        touched = np.empty(nf, np.int32)
        for p in range(t, npf, n_threads):
            lower = p_lower[p]
            nt = 0
            for x in range(p_indptr[p], p_indptr[p + 1]):
                it = p_items[x]
                w = p_w[x]
                wi = idf[it]
                r = inv_indptr[it + 1] - 1
                r0 = inv_indptr[it]
                while r >= r0:
                    fq = inv_frag[r]
                    if fq < lower:
                        break
                    if seen[fq] == 0:
                        seen[fq] = 1
                        touched[nt] = fq
                        nt += 1
                    cos[fq] += w * inv_w[r]
                    idfsum[fq] += wi
                    r -= 1
            b0 = -np.inf
            b1 = -np.inf
            i0 = -1
            i1 = -1
            for j in range(nt):
                fq = touched[j]
                gb = (f_start[fq] - p_end[p]) // 86400
                if gb >= n_bins:
                    gb = n_bins - 1
                s0 = cos[fq]
                s1 = idfsum[fq] + gap_llr[gb]
                if s0 > b0 or (s0 == b0 and fq < i0):
                    b0 = s0
                    i0 = fq
                if s1 > b1 or (s1 == b1 and fq < i1):
                    b1 = s1
                    i1 = fq
                cos[fq] = 0.0
                idfsum[fq] = 0.0
                seen[fq] = 0
            best[p, 0] = i0
            best[p, 1] = i1
    return best


@njit(parallel=True, cache=True)
def _top_prefix(S, bounds, out_i, out_s, row0):
    """Best two columns of each row of S, looking only at columns [0, bound). Ties go to the later column."""
    for r in prange(S.shape[0]):
        b = bounds[row0 + r]
        s1 = -np.inf
        s2 = -np.inf
        i1 = -1
        i2 = -1
        for c in range(b):
            s = S[r, c]
            if s >= s1:
                s2 = s1
                i2 = i1
                s1 = s
                i1 = c
            elif s >= s2:
                s2 = s
                i2 = c
        out_i[row0 + r, 0] = i1
        out_i[row0 + r, 1] = i2
        out_s[row0 + r, 0] = s1
        out_s[row0 + r, 1] = s2


def embedding_search(Qe, Ce, bounds, chunk_cells=48_000_000):
    """Exact nearest-neighbour search on dense fragment vectors (cosine, vectors have length 1 or 0).
    Returns the best two eligible candidates per query (-1 when the query has no vector or no candidate)."""
    nq = Qe.shape[0]
    out_i = np.full((nq, 2), -1, np.int32)
    out_s = np.full((nq, 2), -np.inf, np.float32)
    step = max(1, chunk_cells // max(1, Ce.shape[0]))
    CeT = np.ascontiguousarray(Ce.T)
    for a in range(0, nq, step):
        S = Qe[a:a + step] @ CeT
        _top_prefix(S, bounds, out_i, out_s, a)
    no_vec = ~Qe.any(axis=1)
    out_i[no_vec] = -1
    # candidates with a zero vector score 0; a best score of 0 or less carries no information
    out_i[out_s <= 0] = -1
    return out_i, out_s
