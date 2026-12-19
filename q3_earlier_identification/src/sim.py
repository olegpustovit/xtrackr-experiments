"""Simulation on recorded sessions for Question 3.

Real, from the data: which shopper (session or visitor ID) did what, and when
(page views, add-to-cart, orders). Added by rule, from the assumptions: browsers, cookies,
cookie loss, app built-in browsers, second devices, logins, email addresses, links, and
the people who share a device, an email or a forwarded link.

The model follows the simulation built into xtrackr (docs/replay.md and
crates/xtrackr/src/replay/ at the pinned commit) for the FPTA tracking setup, re-written in
Python so that we can add the three changes of Question 3:
  (a) ask for an email address before checkout (at add to cart, on a second visit, or on
      the first page of every browser), with a given acceptance rate;
  (b) carry the browser ID across a browser switch with no link, with a permanent ID in
      the link (xtrackr today), or with a one-time, short-lived signed token;
  (c) the best case of both.
Server side, as in xtrackr: an identify call joins browsers and identifiers into one
customer (several matches merge), and attaches the browser's anonymous events from the
28 days before the call (retroactive attribution). Scoring happens after all events, as in
the xtrackr simulation.
"""
import math
import random

from common import MASK, splitmix64

DAY_MS = 86_400_000
STORE, CHECKOUT = 0, 1
INF = float("inf")

GROUP_STREAM, USER_STREAM = 1, 2


def rng_for(seed, session, stream):
    return random.Random(splitmix64(splitmix64((seed * 0x9E3779B1 + stream) & MASK) ^ (session & MASK)))


# ---------------------------------------------------------------- groups and random draws

def make_groups(sessions, seed, P):
    """Cut the input into groups of people who share something, as xtrackr does.

    A session joins the open group when it draws at least one collision (shared device,
    shared email, shared phone, reassigned phone, forwarded link) and the group is not full.
    Groups with no order are dropped: they cannot change any score.
    """
    groups, open_ = [], []
    for sid, ev in sessions:
        r = rng_for(seed, sid, GROUP_STREAM)
        col = (r.random() < P["p_shared_device"], r.random() < P["p_shared_email"],
               r.random() < P["p_shared_phone"], r.random() < P["p_reassigned_phone"],
               r.random() < P["p_forwarded_link"])
        if open_ and len(open_) < P["max_group_size"] and any(col):
            open_.append((sid, ev, col))
        else:
            if open_:
                groups.append(open_)
            open_ = [(sid, ev, (False,) * 5)]
    if open_:
        groups.append(open_)
    return [g for g in groups if any(k == 2 for _, ev, _ in g for _, k in ev)]


def make_groups_fast(sessions, seed, P):
    """Same rule as make_groups, but the collision draws come from one random stream per
    seed in input order (much faster on 1.4 million RetailRocket visitors).
    sessions: (id, events, buys) where events may still be raw text."""
    r = random.Random(splitmix64(seed * 7919 + 13))
    p = (P["p_shared_device"], P["p_shared_email"], P["p_shared_phone"],
         P["p_reassigned_phone"], P["p_forwarded_link"])
    rand = r.random
    groups, open_, open_buys = [], [], False
    cap = P["max_group_size"]
    for sid, ev, buys in sessions:
        col = (rand() < p[0], rand() < p[1], rand() < p[2], rand() < p[3], rand() < p[4])
        if open_ and len(open_) < cap and (col[0] or col[1] or col[2] or col[3] or col[4]):
            open_.append((sid, ev, col))
            open_buys = open_buys or buys
        else:
            if open_buys:
                groups.append(open_)
            open_, open_buys = [(sid, ev, (False,) * 5)], buys
    if open_buys:
        groups.append(open_)
    return groups


class User:
    __slots__ = ("sid", "device", "safari", "consent", "visible", "email", "phone", "fwd_u", "events")


def realise(group, seed, P):
    """Draw all random events for a group once. Every tracking setup then runs on the same draws.

    Returns (users, steps). A step is a tuple:
      (ts, user, kind, ctx, site, link, login, purchase, u_ask, u_carry, u_delay, visit, idx)
    ctx is ('D', owner, device_no) for a device's system browser or ('I', user, visit) for
    an app's built-in browser. link is None or (kind, source storage key).
    """
    gap = P["visit_gap_minutes"] * 60_000
    users, steps = [], []
    for ui, (sid, ev, col) in enumerate(group):
        r = rng_for(seed, sid, USER_STREAM)
        u = User()
        u.sid = sid
        u.safari = r.random() < P["p_safari"]
        u.consent = not (r.random() < P["p_refuse_consent"])
        adblock = r.random() < P["p_adblock"]
        blocks_fp = r.random() < P["p_adblock_blocks_first_party"]
        u.visible = not (adblock and blocks_fp)
        u.fwd_u = r.random()
        u.email, u.phone = ("e", sid), ("p", sid)
        if ui > 0:
            if col[1]:
                u.email = users[0].email
            if col[2] or col[3]:
                u.phone = users[0].phone
        u.device = 0 if col[0] else ui
        u.events = ev
        users.append(u)
        # visits
        visits = []
        for idx, (ts, k) in enumerate(ev):
            if idx == 0 or ts - ev[idx - 1][0] >= gap:
                visits.append([idx, idx + 1])
            else:
                visits[-1][1] = idx + 1
        for vi, (a, b) in enumerate(visits):
            in_app = r.random() < P["p_inapp"]
            u_carry = r.random()
            login = r.random() < P["p_login"]
            second = r.random() < P["p_second_device"]
            u_delay = r.random()
            dev_ctx = ("D", u.device, 1 if second else 0)
            length = b - a
            login_pos = 1 if (in_app and length > 1) else 0
            for pos in range(length):
                idx = a + pos
                ts, k = ev[idx]
                ctx = ("I", ui, vi) if (in_app and pos == 0) else dev_ctx
                link = None
                if col[4] and vi == 0 and pos == 0:
                    link = ("fwd", (("D", users[0].device, 0), STORE))
                if in_app and pos == 1:
                    link = ("inapp", (("I", ui, vi), STORE))
                site = STORE
                purchase = None
                if k == 2:
                    checkout = r.random() < P["p_checkout_domain"]
                    co_carry = r.random() < P["p_checkout_link_carry"]
                    em = r.random() < P["p_checkout_email"]
                    ph = r.random() < P["p_checkout_phone"]
                    if checkout:
                        site = CHECKOUT
                        link = ("co", (ctx, STORE)) if co_carry else None
                    purchase = (em, ph)
                u_ask = r.random()
                steps.append((ts, ui, k, ctx, site, link, login and pos == login_pos,
                              purchase, u_ask, u_carry, u_delay, (ui, vi), idx))
    steps.sort(key=lambda s: s[0])  # stable: ties keep group order, then input order
    return users, steps


# ---------------------------------------------------------------- tracking setups

class Setup:
    """One tracking setup. Every setup is FPTA (server-set cookie, identify at login and
    checkout, retroactive attribution); they differ only in the changes of Question 3."""

    def __init__(self, name, link="permanent", carry=None, asks=(), acc=0.0, fwd_accept=None):
        self.name = name
        self.link = link            # 'none', 'permanent' or 'token'
        self.carry = carry          # chance a switch carries the link; None = p_inapp_link_carry
        self.asks = tuple(asks)     # subset of ('visit1', 'cart', 'visit2')
        self.acc = acc              # acceptance of an email ask
        self.fwd_accept = fwd_accept  # token: chance a forwarded token is still accepted


# ---------------------------------------------------------------- run one tracking setup

def run_setup(users, steps, setup, P, out):
    window = P["window_days"] * DAY_MS
    life_default = P["server_cookie_days"] * DAY_MS
    life_safari = min(P["safari_server_cookie_days"], P["server_cookie_days"]) * DAY_MS
    carry = P["p_inapp_link_carry"] if setup.carry is None else setup.carry
    mode = setup.link
    token_life_ms = P["token_lifetime_minutes"] * 60_000
    delay_mean_ms = P["switch_delay_seconds"] * 1000
    if setup.fwd_accept is None:
        fwd_accept = P["p_forwarded_token_unused"] * P["p_forwarded_open_within_lifetime"]
    else:
        fwd_accept = setup.fwd_accept
    asks, acc = setup.asks, setup.acc

    storage = {}
    parent = {}
    ident = {}
    bcust = {}
    unattached = {}
    bvisits = {}
    asked = set()
    ev_browser, ev_cust, ev_ts, ev_user, ev_idx = [], [], [], [], []
    first_id = {}
    orders = []
    n_browsers = [0]
    n_cust = [0]

    def find(c):
        while parent[c] != c:
            parent[c] = parent[parent[c]]
            c = parent[c]
        return c

    def identify(browsers, idents, at):
        matches = set()
        for i in idents:
            c = ident.get(i)
            if c is not None:
                matches.add(find(c))
        for b in browsers:
            c = bcust.get(b)
            if c is not None:
                matches.add(find(c))
        if matches:
            c = min(matches)
            for m in matches:
                if m != c:
                    parent[m] = c
        else:
            n_cust[0] += 1
            c = n_cust[0]
            parent[c] = c
        for i in idents:
            ident[i] = c
        lo = at - 28 * DAY_MS
        for b in browsers:
            bcust[b] = c
            pend = unattached.pop(b, None)
            if pend:
                for e in pend:
                    if ev_cust[e] is None and lo <= ev_ts[e] <= at:
                        ev_cust[e] = c
        return c

    for (ts, ui, k, ctx, site, link, login, purchase, u_ask, u_carry, u_delay, vkey, idx) in steps:
        u = users[ui]
        browser = None
        if u.visible:
            key = (ctx, site)
            if u.consent:
                safari = ctx[0] == "D" and users[ctx[1]].safari
                life = life_safari if safari else life_default
                st = storage.get(key)
                cookie = st[0] if (st is not None and ts - st[1] < life) else None
                lid = None
                if link is not None and mode != "none":
                    lk, src = link
                    if lk == "inapp":
                        ok = u_carry < carry
                        if ok and mode == "token":
                            delay = -delay_mean_ms * math.log(1.0 - u_delay)
                            ok = delay < token_life_ms
                    elif lk == "fwd":
                        ok = mode == "permanent" or u.fwd_u < fwd_accept
                    else:  # link to the checkout domain, made at the click
                        ok = True
                    if ok:
                        sst = storage.get(src)
                        if sst is not None:
                            lid = sst[0]
                bid = cookie or lid
                if bid is None:
                    n_browsers[0] += 1
                    bid = n_browsers[0]
                storage[key] = (bid, ts)
                browser = bid
                e = len(ev_ts)
                c = bcust.get(bid)
                ev_browser.append(bid); ev_cust.append(c); ev_ts.append(ts)
                ev_user.append(ui); ev_idx.append(idx)
                if c is None:
                    unattached.setdefault(bid, []).append(e)
                if cookie is not None and lid is not None and cookie != lid:
                    identify([cookie, lid], (), ts)
                if login:
                    identify([bid], (u.email,), ts)
                    first_id.setdefault(ui, ts)
                # Visits seen by this browser (for 'second visit' asks).
                bv = bvisits.get(bid)
                new_visit = False
                if bv is None:
                    bv = bvisits[bid] = [1, vkey]
                    new_visit = True
                elif bv[1] != vkey:
                    bv[0] += 1
                    bv[1] = vkey
                    new_visit = True
                if asks and bid not in bcust:
                    for trig in asks:
                        if trig == "cart":
                            fire = k == 1
                        elif trig == "visit2":
                            fire = new_visit and bv[0] == 2
                        else:
                            fire = new_visit and bv[0] == 1
                        if fire and (bid, trig) not in asked:
                            asked.add((bid, trig))
                            if u_ask < acc:
                                identify([bid], (u.email,), ts)
                                first_id.setdefault(ui, ts)
                            break
            else:
                storage.pop(key, None)
                ev_browser.append(None); ev_cust.append(None); ev_ts.append(ts)
                ev_user.append(ui); ev_idx.append(idx)
        if purchase is None:
            continue
        idents = ()
        if u.consent:
            idents = tuple(x for x, on in ((u.email, purchase[0]), (u.phone, purchase[1])) if on)
        if browser is not None and idents:
            identify([browser], idents, ts)
        if idents:
            first_id.setdefault(ui, ts)
            cust = identify([], idents, ts)
        else:
            cust = None
        orders.append((ts, ui, idx, cust, browser))

    # ------------------------------------------------------------ scoring
    by_root = {}
    by_browser = {}
    for e in range(len(ev_ts)):
        c = ev_cust[e]
        if c is not None:
            by_root.setdefault(find(c), []).append(e)
        b = ev_browser[e]
        if b is not None:
            by_browser.setdefault(b, []).append(e)
    roots_of_browser = {b: find(c) for b, c in bcust.items()}
    ev_key = list(zip(ev_user, ev_idx))
    stored_browser_of = {}
    for e in range(len(ev_ts)):
        stored_browser_of[ev_key[e]] = ev_browser[e]
    bought_before = set()
    for ts, ui, idx, cust, browser in orders:
        u = users[ui]
        evs = u.events
        first_time = ui not in bought_before
        bought_before.add(ui)
        # target: the buyer's first real event in [t - W, t)
        lo = ts - window
        j = _bisect_events(evs, lo)
        if j >= len(evs) or evs[j][0] >= ts:
            out["no_prior"] += 1
            continue
        target = (ui, j)
        out["eligible"] += 1
        if cust is not None:
            cand = by_root.get(find(cust), ())
        elif browser is not None:
            cand = by_browser.get(browser, ())
        else:
            cand = ()
        first = None
        mixed = False
        for e in cand:
            t = ev_ts[e]
            if t < lo:
                continue
            if t >= ts:
                break
            if first is None:
                first = e
            if ev_user[e] != ui:
                mixed = True
        if not u.consent:
            if first is not None:
                out["consent_violation"] += 1
            out["unlinked"] += 1
            outcome = "lost"
        elif first is None:
            out["unlinked"] += 1
            outcome = "lost"
        elif ev_key[first] == target:
            out["correct"] += 1
            if mixed:
                out["correct_mixed"] += 1
            outcome = "ok"
        elif ev_user[first] != ui:
            out["false_match"] += 1
            outcome = "lost"
        else:
            out["truncated"] += 1
            outcome = "lost"
        if mixed:
            out["mixed_history"] += 1
        if outcome == "lost":
            if not u.consent:
                out["loss_consent"] += 1
            elif first is None or ev_user[first] == ui:
                # A missed match of a shopper who consented. Why? (ceiling analysis)
                out["missed"] += 1
                if first_time and first_id.get(ui, INF) >= ts:
                    out["missed_new_unidentified"] += 1
                tb = stored_browser_of.get(target)
                if tb is None:
                    out["missed_target_not_stored"] += 1
                elif tb not in roots_of_browser:
                    out["missed_target_browser_never_identified"] += 1
                else:
                    out["missed_target_browser_identified"] += 1
    return out


def _bisect_events(evs, lo):
    a, b = 0, len(evs)
    while a < b:
        m = (a + b) // 2
        if evs[m][0] < lo:
            a = m + 1
        else:
            b = m
    return a


COUNTERS = ("eligible", "no_prior", "correct", "correct_mixed", "false_match", "truncated",
            "unlinked", "mixed_history", "consent_violation", "loss_consent", "missed",
            "missed_new_unidentified", "missed_target_not_stored",
            "missed_target_browser_never_identified", "missed_target_browser_identified")
