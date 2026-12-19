"""Question 2 experiment. See ../README.md for the protocol in words.

Usage: python src/run.py main            all datasets, shop sizes and seeds at the main gap
       python src/run.py gaps            other gap lengths at one shop size
       python src/run.py smoke           one small run per dataset (a quick check)
Writes results/runs_<mode>.csv (one row per method, operating point and run) and
results/context_<mode>.csv (one row per run).
"""
import csv
import hashlib
import json
import os
import platform
import sys
import time

import numpy as np
from scipy.stats import beta
from sklearn.ensemble import HistGradientBoostingClassifier

import q2lib
from q2lib import ASSUME, CACHE, DAY, EXTRA, HERE, PARAMS, build_fragments, embedding_search, load_events, \
    reverse_best, search, tfidf

THREADS = PARAMS["threads"]
K = PARAMS["candidates_per_score"]
CAPS = PARAMS["query_caps"]
BUDGETS = PARAMS["budgets"]
DELTA = PARAMS["confidence_delta"]
HINDSIGHT = PARAMS["hindsight_right_shares"]
MAIN_GAP = float(ASSUME["safari_script_storage_days"]["value"])
P_SAFARI = float(ASSUME["p_safari"]["value"])
NEW_WEIGHTS = [float(EXTRA["q2_new_shopper_weight"]["value"]), 0.0, 1.0 / P_SAFARI]
DATASET_ID = {"otto": 1, "retailrocket": 2}

METHODS = ["random", "tfidf_nn", "jaccard_nn", "item2vec_nn", "mutual_tfidf", "mutual_gap", "strong_signal",
           "fs_nn", "classifier"]


def gap_model(q_start, q_weight, q_true_gaps, c_end_sorted, gap_days, n_bins):
    """Log-likelihood ratio of the time gap, in whole days, between the end of a profile and the start of
    a query. Numerator: true pairs of the training shoppers. Denominator: all allowed (query, profile)
    pairs of the training queries. One is added to every count (Laplace smoothing)."""
    G = int(round(gap_days * DAY))
    m = np.bincount(np.minimum(q_true_gaps // DAY, n_bins - 1), minlength=n_bins).astype(np.float64)
    # number of candidates that ended at or before (start - b days), for b = 0..n_bins
    edges = q_start[:, None] - np.arange(n_bins + 1)[None, :] * DAY
    edges = np.minimum(edges, q_start[:, None] - G)          # only profiles that ended at least G before
    below = np.searchsorted(c_end_sorted, edges.ravel(), side="right").reshape(edges.shape)
    u = ((below[:, :-1] - below[:, 1:]) * q_weight[:, None]).sum(0).astype(np.float64)
    u[-1] += (below[:, -1] * q_weight).sum()
    llr = np.log((m + 1.0) / (m.sum() + n_bins)) - np.log((u + 1.0) / (u.sum() + n_bins))
    return llr.astype(np.float32)


def choose_threshold(score, is_false, weight, alpha, rule):
    """Pick the lowest score threshold on calibration queries for which the false match rate among
    accepted matches stays within the budget alpha.
    rule "plain": the observed rate is at most alpha.
    rule "bound": the upper end of a one-sided Clopper-Pearson interval (level 1 - delta) is at most alpha.
    Returns +inf when no threshold qualifies."""
    ok = np.isfinite(score) & (weight > 0)
    if not ok.any():
        return np.inf
    s, f, w = score[ok], is_false[ok], weight[ok]
    o = np.argsort(-s, kind="stable")
    s, f, w = s[o], f[o], w[o]
    acc = np.cumsum(w)
    fal = np.cumsum(w * f)
    last = np.r_[s[1:] != s[:-1], True]        # a threshold can only sit where the score changes
    if rule == "plain":
        good = fal / acc <= alpha
    else:
        ucb = np.where(fal >= acc, 1.0, beta.ppf(1.0 - DELTA, fal + 1.0, np.maximum(acc - fal, 1e-9)))
        good = ucb <= alpha
    idx = np.flatnonzero(good & last)
    return float(s[idx[-1]]) if len(idx) else np.inf


def metrics(accept, correct, returning, has_purchase, w_new):
    """Shares over the returning visits of the test part, and precision over all accepted matches."""
    R = int(returning.sum())
    n_new = int((~returning).sum())
    right = int((accept & correct).sum())
    false_ret = int((accept & returning & ~correct).sum())
    false_new = int((accept & ~returning).sum())
    acc_w = right + false_ret + w_new * false_new
    rp = returning & has_purchase
    return dict(
        n_returning=R, n_new=n_new, n_right=right, n_false_returning=false_ret, n_false_new=false_new,
        right_share=right / R if R else np.nan,
        false_share=false_ret / R if R else np.nan,
        unmatched_share=1 - (right + false_ret) / R if R else np.nan,
        new_false_share=false_new / n_new if n_new else np.nan,
        precision=right / acc_w if acc_w > 0 else np.nan,
        false_match_rate=(false_ret + w_new * false_new) / acc_w if acc_w > 0 else 0.0,
        right_share_purchase_visits=(accept & correct & rp).sum() / rp.sum() if rp.any() else np.nan,
        n_returning_with_purchase=int(rp.sum()))


def run_one(name, fr, X, S, E, gap_days, shop_size, seed):
    t0 = time.time()
    c0 = time.process_time()
    G = int(round(gap_days * DAY))
    rng = np.random.default_rng([seed, shop_size, int(gap_days * 10), DATASET_ID[name]])
    n_shoppers = int(fr["shopper"].max()) + 1
    in_shop = np.zeros(n_shoppers, bool)
    in_shop[rng.choice(n_shoppers, size=shop_size, replace=False)] = True
    rows = np.flatnonzero(in_shop[fr["shopper"]])
    f_shopper, f_start, f_end = fr["shopper"][rows], fr["start"][rows], fr["end"][rows]
    f_rank, f_nev = fr["rank"][rows], fr["n_events"][rows]
    f_cart, f_order = fr["has_cart"][rows], fr["has_order"][rows]
    Xs, Ss = X[rows], S[rows]
    nf = len(rows)
    W, idf = tfidf(Xs)
    f_nitems = np.diff(W.indptr).astype(np.int32)
    Fe = np.asarray(W @ E, dtype=np.float32)
    norm = np.linalg.norm(Fe, axis=1, keepdims=True)
    Fe = np.where(norm > 0, Fe / np.maximum(norm, 1e-12), 0).astype(np.float32)

    # roles: every shopper is in the training, calibration or test part
    u = rng.random(n_shoppers)
    sp_tr, sp_ca = PARAMS["split"]["train"], PARAMS["split"]["calibration"]
    part_of_shopper = np.where(u < sp_tr, 0, np.where(u < sp_tr + sp_ca, 1, 2)).astype(np.int8)
    qa = np.flatnonzero(f_start >= G)            # all queries; time 0 is the first event of the dataset
    n_queries_all = len(qa)
    part_a = part_of_shopper[f_shopper[qa]]
    ret_a = f_rank[qa] > 0
    returning_share_all = float(ret_a.mean())
    # Large shops have too many queries to score all of them. Test and calibration queries are a plain
    # random subset (so the ratio of new shoppers to returning visits stays as recorded). Training queries
    # are drawn separately for returning visits and new shoppers, and weighted back to the recorded ratio.
    r_shopper = rng.random(n_shoppers)           # one number per shopper keeps a shopper's queries together
    w_a = np.ones(len(qa))
    keep = np.zeros(len(qa), bool)
    for mask, cap in (((part_a == 2), CAPS["test"]), ((part_a == 1), CAPS["calibration"]),
                      ((part_a == 0) & ret_a, CAPS["train_returning"]), ((part_a == 0) & ~ret_a, CAPS["train_new"])):
        idx = np.flatnonzero(mask)
        if len(idx) > cap:
            sel = idx[r_shopper[f_shopper[qa[idx]]] < cap / len(idx)]
            w_a[sel] = len(idx) / max(len(sel), 1)
        else:
            sel = idx
        keep[sel] = True
    qf = qa[keep]                                # query -> fragment number inside the shop
    nq = len(qf)
    q_part = part_a[keep]
    q_ret = ret_a[keep]
    q_tw = w_a[keep]                             # training weight (1 for calibration and test queries)
    q_start = f_start[qf]

    # candidates in order of end time
    oe = np.argsort(f_end, kind="stable")
    pos_in_oe = np.empty(nf, np.int64); pos_in_oe[oe] = np.arange(nf)
    c_end = f_end[oe]
    q_bound = np.searchsorted(c_end, q_start - G, side="right").astype(np.int64)
    Wc = W[oe].tocsc(); Wc.sort_indices()
    # flag per posting: the profile had this product in the cart or bought it
    Bc = Xs[oe].copy(); Bc.data[:] = 1.0
    bc = (Bc + Ss[oe]).tocsc(); bc.sort_indices()
    assert np.array_equal(bc.indices, Wc.indices)
    c_strong = (bc.data > 1.5).astype(np.uint8)
    del Bc, bc

    # time gap model from the training part: true pairs = (returning query, each earlier fragment)
    tr = np.flatnonzero((q_part == 0) & q_ret)
    gaps = []
    for back in range(1, int(f_rank.max()) + 1):
        sel = tr[f_rank[qf[tr]] >= back]
        gaps.append(f_start[qf[sel]] - f_end[qf[sel] - back])   # fragments of one shopper are adjacent rows
    true_gaps = np.concatenate(gaps) if gaps else np.zeros(0, np.int64)
    n_bins = int(np.ceil(float(f_start.max()) / DAY)) + 1
    trq = np.flatnonzero(q_part == 0)
    llr = gap_model(q_start[trq], q_tw[trq], true_gaps, c_end, gap_days, n_bins)

    # query matrix and the flag "this product was put in the cart or bought in the query"
    Wq = W[qf]; Wq.sort_indices()
    Bq = Xs[qf].copy(); Bq.data[:] = 1.0
    both = (Bq + Ss[qf]).tocsr(); both.sort_indices()
    assert np.array_equal(both.indices, Wq.indices)
    q_strong = (both.data > 1.5).astype(np.uint8)

    emb_i, emb_s = embedding_search(Fe[qf], Fe[oe], q_bound)
    out_c, out_f, diag, top_i, top_s = search(
        Wq.indptr.astype(np.int64), Wq.indices.astype(np.int64), Wq.data, q_strong, q_bound, q_start,
        f_shopper[qf], f_nitems[qf], Wc.indptr.astype(np.int64), Wc.indices.astype(np.int64), Wc.data,
        c_strong, idf, c_end, f_shopper[oe], f_nitems[oe], llr, emb_i, K, THREADS)

    # mutual best match: the best LATER fragment of each profile that is some query's best candidate
    os_ = np.argsort(f_start, kind="stable")
    pos_in_os = np.empty(nf, np.int64); pos_in_os[os_] = np.arange(nf)
    Wst = W[os_].tocsc(); Wst.sort_indices()
    prof = np.unique(np.r_[top_i[:, 0, 0], top_i[:, 2, 0]]); prof = prof[prof >= 0]
    prof_f = oe[prof]
    Wp = W[prof_f]
    rev = reverse_best(Wp.indptr.astype(np.int64), Wp.indices.astype(np.int64), Wp.data,
                       np.searchsorted(f_start[os_], f_end[prof_f] + G, side="left").astype(np.int64),
                       f_end[prof_f], Wst.indptr.astype(np.int64), Wst.indices.astype(np.int64), Wst.data,
                       idf, f_start[os_], llr, THREADS)
    rev_of = np.full((nf, 2), -1, np.int64)       # indexed by candidate number (end order)
    rev_of[prof] = rev
    q_pos_start = pos_in_os[qf]

    def mutual(a, col):
        c = top_i[:, a, 0]
        return (c >= 0) & (rev_of[np.maximum(c, 0), col] == q_pos_start)
    mut_cos, mut_fs = mutual(0, 0), mutual(2, 1)

    # ---- pair table for the learned matcher
    valid = out_c >= 0
    qi, slot = np.nonzero(valid)
    pc = out_c[qi, slot].astype(np.int64)          # candidate number (end order)
    pf = oe[pc]                                    # fragment number in shop
    cosv, jac, nsh, idfs, strg, cstrg = (out_f[qi, slot, j] for j in range(6))
    gap_s = (q_start[qi] - c_end[pc]).astype(np.float64)
    gllr = llr[np.minimum(gap_s.astype(np.int64) // DAY, n_bins - 1)]
    embc = np.einsum("ij,ij->i", Fe[qf[qi]], Fe[pf])
    fs = idfs + gllr
    label = f_shopper[pf] == f_shopper[qf[qi]]

    def margin(v):
        """v minus the best value among the other kept candidates of the same query (0 if there is none)."""
        o = np.lexsort((v, qi)); qs = qi[o]; vs = v[o]
        il = np.flatnonzero(np.r_[qs[1:] != qs[:-1], True])      # position of the largest value per query
        m1 = np.full(nq, -np.inf); m2 = np.full(nq, -np.inf)
        m1[qs[il]] = vs[il]
        has2 = (il > 0) & (qs[np.maximum(il - 1, 0)] == qs[il])
        m2[qs[il[has2]]] = vs[il[has2] - 1]
        is_max = np.zeros(len(v), bool); is_max[o[il]] = True
        other = np.where(is_max, m2[qi], m1[qi])
        return v - np.where(np.isfinite(other), other, 0.0)

    hod = np.abs((q_start[qi] - f_start[pf]) % DAY); hod = np.minimum(hod, DAY - hod) / 3600.0
    is_top = lambda a: (top_i[qi, a, 0] == pc)
    feats = np.column_stack([
        cosv, jac, nsh, idfs, strg, cstrg, embc, gap_s / DAY, gllr, fs,
        margin(cosv), margin(fs), margin(embc), margin(strg),
        f_nitems[qf[qi]], f_nitems[pf], f_nev[qf[qi]], f_nev[pf],
        f_cart[qf[qi]], f_order[qf[qi]], f_cart[pf], f_order[pf],
        np.log1p(diag[qi, 0]), np.log1p(diag[qi, 1]), diag[qi, 7], hod,
        is_top(0), is_top(1), is_top(2), is_top(3), emb_i[qi, 0] == pc,
        is_top(0) & mut_cos[qi], is_top(2) & mut_fs[qi],
    ]).astype(np.float32)
    trp = q_part[qi] == 0
    p_pair = np.zeros(len(qi))
    clf_ok = trp.any() and label[trp].any() and (~label[trp]).any()
    if clf_ok:
        clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, max_leaf_nodes=31,
                                             l2_regularization=1.0, early_stopping=False, random_state=seed)
        clf.fit(feats[trp], label[trp], sample_weight=q_tw[qi[trp]])
        p_pair = clf.predict_proba(feats)[:, 1]
    best_p = np.full(nq, -np.inf); best_c = np.full(nq, -1, np.int64)
    o = np.lexsort((p_pair, qi))
    last = np.r_[qi[o][1:] != qi[o][:-1], True]
    best_p[qi[o][last]] = p_pair[o][last]; best_c[qi[o][last]] = pc[o][last]

    # ---- each method: chosen candidate, confidence score, and its own accept rule
    NEG = -np.inf
    def pack(c, score, accept):
        c = c.astype(np.int64)
        has = c >= 0
        return dict(c=c, score=np.where(has, score, NEG), accept=accept & has,
                    correct=has & (f_shopper[oe[np.maximum(c, 0)]] == f_shopper[qf]) & q_ret)
    T = lambda a: top_i[:, a, 0]
    all_true = np.ones(nq, bool)
    M = {
        "tfidf_nn": pack(T(0), top_s[:, 0, 0], all_true),
        "jaccard_nn": pack(T(1), top_s[:, 1, 0], all_true),
        "item2vec_nn": pack(emb_i[:, 0], emb_s[:, 0], all_true),
        "mutual_tfidf": pack(np.where(mut_cos, T(0), -1), top_s[:, 0, 0], all_true),
        "mutual_gap": pack(np.where(mut_fs, T(2), -1), top_s[:, 2, 0], all_true),
        "strong_signal": pack(T(3), top_s[:, 3, 0] - top_s[:, 3, 1], diag[:, 7] == 1),
        "fs_nn": pack(T(2), top_s[:, 2, 0], all_true),
        "classifier": pack(best_c, best_p, best_p >= 0.5),
    }

    te, ca = q_part == 2, q_part == 1
    ret_te = q_ret[te]
    purch = f_order[qf]
    out_rows = []
    base = dict(dataset=name, gap_days=gap_days, shop_size=shop_size, seed=seed)
    # reference: random guess among allowed candidates (expected value; a returning visit has
    # f_rank true profiles among q_bound allowed ones)
    p_rand = np.where(q_bound > 0, f_rank[qf] / np.maximum(q_bound, 1), 0.0)
    for w in NEW_WEIGHTS:
        R = int(ret_te.sum()); n_new = int((~ret_te).sum())
        right = float(p_rand[te][ret_te].sum())
        answered_ret = float((q_bound[te][ret_te] > 0).sum())
        answered_new = float((q_bound[te][~ret_te] > 0).sum())
        acc = answered_ret + w * answered_new
        out_rows.append(dict(base, new_weight=w, method="random", point="default", n_returning=R, n_new=n_new,
                             right_share=right / R if R else np.nan,
                             false_share=(answered_ret - right) / R if R else np.nan,
                             unmatched_share=1 - answered_ret / R if R else np.nan,
                             new_false_share=answered_new / n_new if n_new else np.nan,
                             precision=right / acc if acc else np.nan,
                             false_match_rate=1 - right / acc if acc else 0.0))
        wq = np.where(q_ret, 1.0, w)
        for mname, m in M.items():
            out_rows.append(dict(base, new_weight=w, method=mname, point="default",
                                 **metrics(m["accept"][te], m["correct"][te], ret_te, purch[te], w)))
            for alpha in BUDGETS:
                for rule in ("plain", "bound"):
                    thr = choose_threshold(m["score"][ca], ~m["correct"][ca], wq[ca], alpha, rule)
                    acc_mask = m["score"] >= thr
                    out_rows.append(dict(base, new_weight=w, method=mname, point=f"budget_{alpha:g}_{rule}",
                                         threshold=thr,
                                         **metrics(acc_mask[te], m["correct"][te], ret_te, purch[te], w)))
            # with hindsight: the strictest threshold, picked on the TEST part itself, at which at least
            # 1% (5%) of the returning visits are matched right. This favours the method.
            sc_te, ok_te = m["score"][te], m["correct"][te]
            right_scores = np.sort(sc_te[ok_te & np.isfinite(sc_te)])[::-1]
            for target in HINDSIGHT:
                need = int(np.ceil(target * ret_te.sum()))
                if 0 < need <= len(right_scores):
                    thr = right_scores[need - 1]
                    out_rows.append(dict(base, new_weight=w, method=mname, point=f"hindsight_{target:g}", threshold=thr,
                                         **metrics(sc_te >= thr, ok_te, ret_te, purch[te], w)))

    rk = diag[:, 4][te][ret_te]
    # the same two numbers split by the size of the returning visit (number of different products)
    size = f_nitems[qf][te][ret_te]
    ov = diag[:, 3][te][ret_te] == 1
    by_size = {}
    for lo, hi, lab in ((1, 1, "1"), (2, 4, "2_4"), (5, 19, "5_19"), (20, 10**9, "20plus")):
        mk = (size >= lo) & (size <= hi)
        by_size[f"n_size_{lab}"] = int(mk.sum())
        by_size[f"overlap_size_{lab}"] = float(ov[mk].mean()) if mk.any() else np.nan
        by_size[f"tfidf_top1_size_{lab}"] = float((rk[mk] == 0).mean()) if mk.any() else np.nan
    ctx = dict(base, shoppers_in_dataset=n_shoppers, fragments_in_shop=nf, queries_in_shop=n_queries_all,
               returning_share_of_queries=returning_share_all, queries_scored=nq,
               test_returning=int(ret_te.sum()), test_new=int((~ret_te).sum()),
               calibration_returning=int(q_ret[ca].sum()), calibration_new=int((~q_ret[ca]).sum()),
               training_returning=int(q_ret[q_part == 0].sum()), training_new=int((~q_ret[q_part == 0]).sum()),
               training_pairs_true=int(label[trp].sum()),
               mean_allowed_candidates=float(q_bound[te].mean()) if te.any() else np.nan,
               mean_candidates_sharing_product=float(diag[:, 1][te].mean()) if te.any() else np.nan,
               upper_bound_overlap=float((diag[:, 3][te][ret_te] == 1).mean()) if ret_te.any() else np.nan,
               tfidf_top1=float((rk == 0).mean()) if ret_te.any() else np.nan,
               tfidf_top5=float(((rk >= 0) & (rk < 5)).mean()) if ret_te.any() else np.nan,
               tfidf_top10=float(((rk >= 0) & (rk < 10)).mean()) if ret_te.any() else np.nan,
               returning_with_cart_or_purchase=float((f_cart[qf] | f_order[qf])[te][ret_te].mean()) if ret_te.any() else np.nan,
               returning_with_purchase=float(purch[te][ret_te].mean()) if ret_te.any() else np.nan,
               queries_with_vector=float(Fe[qf].any(axis=1).mean()) if nq else np.nan,
               classifier_trained=bool(clf_ok), pairs=int(len(qi)), **by_size,
               seconds=round(time.time() - t0, 1), cpu_seconds=round(time.process_time() - c0, 1))
    return out_rows, ctx


def get_fragments(name, gap_days):
    """Profiles of a dataset for one gap length. Kept on disk, so a restarted job does not rebuild them."""
    import scipy.sparse as sp
    meta = json.loads((CACHE / f"{name}_events.json").read_text())
    meta.pop("prep_seconds", None)
    key = hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    path = CACHE / f"{name}_profiles_g{gap_days:g}_{key}.npz"
    if path.exists():
        d = np.load(path)
        shape = tuple(d["shape"])
        fr = {k[3:]: d[k] for k in d.files if k.startswith("fr_")}
        X = sp.csr_matrix((d["x_data"], d["x_indices"], d["x_indptr"]), shape=shape)
        S = sp.csr_matrix((np.ones(len(d["s_indices"]), np.float32), d["s_indices"], d["s_indptr"]), shape=shape)
        return fr, X, S
    ev, _ = load_events(name)
    fr, X, S = build_fragments(ev, gap_days)
    del ev
    X.sort_indices(); S.sort_indices()
    np.savez(path, shape=np.array(X.shape), x_data=X.data, x_indices=X.indices, x_indptr=X.indptr,
             s_indices=S.indices, s_indptr=S.indptr, **{f"fr_{k}": v for k, v in fr.items()})
    return fr, X, S


def code_key(name):
    """Hash of the code, the settings and the dataset files. A finished run is reused only if none changed."""
    h = hashlib.sha256()
    for p in sorted((HERE / "src").glob("*.py")) + [HERE / "params.json", HERE / "extra_assumptions.json",
                                                    HERE.parent / "assumptions.json"]:
        if p.name not in ("report.py",):
            h.update(p.read_bytes())
    for p in (CACHE / f"{name}_events.json", CACHE / f"{name}_item2vec.json"):
        d = json.loads(p.read_text())
        d.pop("prep_seconds", None); d.pop("seconds", None)
        h.update(json.dumps(d, sort_keys=True).encode())
    return h.hexdigest()[:16]


def write_csv(path, rows):
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})


def main(mode):
    t_all = time.time()
    seeds = PARAMS["seeds"]
    gaps_extra = [float(g) for g in EXTRA["q2_gap_days"]["range"] if float(g) != MAIN_GAP]
    all_rows, all_ctx, data_meta = [], [], {}
    # finished runs are kept here, so that an interrupted job can continue ("make" starts from zero)
    names = sys.argv[2:] or ["retailrocket", "otto"]
    for name in names:
        run_cache = CACHE / "runs" / code_key(name)
        run_cache.mkdir(parents=True, exist_ok=True)
        meta = json.loads((CACHE / f"{name}_events.json").read_text())
        data_meta[name] = meta
        n_shoppers, span_days = meta["shoppers"], meta["span_days"]
        if mode == "main":
            plan = [(MAIN_GAP, n, s) for n in PARAMS["shop_sizes"]
                    for s in PARAMS.get("seeds_by_shop_size", {}).get(str(n), seeds)]
        elif mode == "gaps":
            # a gap is only tested when the data covers at least twice its length
            plan = [(g, PARAMS["gap_sensitivity_shop_size"], s) for g in gaps_extra for s in seeds
                    if g * 2 < span_days]
        else:
            plan = [(MAIN_GAP, 10000, 1)]
        E = fr = None
        cur_gap = None
        for gap_days, n, seed in plan:
            if n > n_shoppers:
                print(f"skip {name} shop size {n}: only {n_shoppers} shoppers", flush=True)
                continue
            cfile = run_cache / f"{name}_g{gap_days:g}_n{n}_s{seed}.json"
            if cfile.exists() and mode != "smoke":
                saved = json.loads(cfile.read_text())
                rows, ctx = saved["rows"], saved["ctx"]
            else:
                if E is None:
                    E = np.load(CACHE / f"{name}_item2vec.npy")
                if gap_days != cur_gap:
                    fr = X = S = None
                    fr, X, S = get_fragments(name, gap_days)
                    cur_gap = gap_days
                    print(f"{name} gap {gap_days:g} d: {len(fr['shopper']):,} fragments, "
                          f"{int((fr['rank'] > 0).sum()):,} returning", flush=True)
                rows, ctx = run_one(name, fr, X, S, E, gap_days, n, seed)
                if mode != "smoke":
                    cfile.write_text(json.dumps(dict(rows=rows, ctx=ctx), default=float))
            all_rows += rows
            all_ctx.append(ctx)
            d = {r["method"]: r for r in rows if r["point"] == "default" and r["new_weight"] == NEW_WEIGHTS[0]}
            print(f"  {name} gap={gap_days:g} N={n} seed={seed} {ctx['seconds']}s cpu={ctx['cpu_seconds']}s test returning={ctx['test_returning']} "
                  f"overlap={ctx['upper_bound_overlap']:.3f} " +
                  " ".join(f"{k}={v['right_share']:.3f}/{v['false_share']:.3f}" for k, v in d.items()), flush=True)
        del fr, E
    res = HERE / "results"
    res.mkdir(exist_ok=True)
    if mode != "smoke":
        write_csv(res / f"runs_{mode}.csv", all_rows)
        write_csv(res / f"context_{mode}.csv", all_ctx)
        info = dict(mode=mode, seconds_this_call=round(time.time() - t_all, 1),
                    seconds=round(sum(c["seconds"] for c in all_ctx), 1),
                    cpu_seconds=round(sum(c["cpu_seconds"] for c in all_ctx), 1), runs=len(all_ctx), machine=platform.machine(),
                    processor=platform.processor(), system=platform.platform(), cpu_count=os.cpu_count(),
                    ram_gb=round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1),
                    load_average=[round(x, 1) for x in os.getloadavg()], threads=THREADS,
                    python=platform.python_version(), datasets=data_meta,
                    embeddings={n: json.loads((CACHE / f"{n}_item2vec.json").read_text()) for n in data_meta})
        (res / f"run_info_{mode}.json").write_text(json.dumps(info, indent=2) + "\n")
    print(f"done {mode} in {time.time() - t_all:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "main")
