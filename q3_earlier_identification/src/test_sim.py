"""Small hand-made cases that check the simulation logic. Run: python test_sim.py"""
from common import load_assumptions
from sim import COUNTERS, Setup, make_groups, make_groups_fast, realise, run_setup

A, _ = load_assumptions()
DAY = 86_400_000


def base(**over):
    P = dict(A)
    P["p_second_device"] = 0.0
    for k in ("p_inapp", "p_login", "p_refuse_consent", "p_adblock", "p_checkout_domain",
              "p_shared_device", "p_shared_email", "p_shared_phone", "p_reassigned_phone",
              "p_forwarded_link", "p_safari"):
        P[k] = 0.0
    P.update(over)
    return P


def score(sessions, P, setup, seed=1):
    out = dict.fromkeys(COUNTERS, 0)
    for g in make_groups(sessions, seed, P):
        users, steps = realise(g, seed, P)
        run_setup(users, steps, setup, P, out)
    return out


# One shopper: visit with a cart on day 0, comes back on day 8 and buys.
S = [(1, [[0, 0], [60_000, 1], [8 * DAY, 0], [8 * DAY + 60_000, 2]])]


def test_cookie_kept():
    o = score(S, base(), Setup("today"))
    assert o["eligible"] == 1 and o["correct"] == 1, o


def test_safari_cap_loses_first_visit_and_cart_ask_recovers_it():
    P = base(p_safari=1.0, safari_server_cookie_days=7)
    o = score(S, P, Setup("today"))
    assert o["truncated"] == 1, o
    assert o["missed"] == 1 and o["missed_new_unidentified"] == 1, o
    assert o["missed_target_browser_never_identified"] == 1, o
    o = score(S, P, Setup("ask", asks=("cart",), acc=1.0))
    assert o["correct"] == 1, o
    o = score(S, P, Setup("ask", asks=("cart",), acc=0.0))
    assert o["truncated"] == 1, o
    # Second-visit ask cannot help: the browser of day 8 is new, so it is its first visit.
    o = score(S, P, Setup("ask", asks=("visit2",), acc=1.0))
    assert o["truncated"] == 1, o
    o = score(S, P, Setup("ask", asks=("visit1",), acc=1.0))
    assert o["correct"] == 1, o


def test_old_events_outside_retroactive_window():
    # First visit 40 days before identification: outside the 28-day window anyway.
    S2 = [(1, [[0, 0], [40 * DAY, 2]])]
    o = score(S2, base(), Setup("today"))
    assert o["no_prior"] == 1, o


def test_inapp_switch_links():
    # Every visit starts in an app's built-in browser; the second page is in the system browser.
    # (The purchase is in the same visit: with p_inapp = 1 a new visit would start in a new
    # built-in browser.)
    S3 = [(1, [[0, 0], [5_000, 0], [60_000, 2]])]
    P = base(p_inapp=1.0, p_inapp_link_carry=1.0)
    assert score(S3, P, Setup("today"))["correct"] == 1
    assert score(S3, P, Setup("token", link="token"))["correct"] == 1
    o = score(S3, P, Setup("none", link="none"))
    assert o["truncated"] == 1, o
    # Token that expires before the system browser opens.
    P2 = dict(P, token_lifetime_minutes=1e-9)
    assert score(S3, P2, Setup("token", link="token"))["truncated"] == 1


def test_forwarded_link_false_match():
    # Shopper 2 opens a link forwarded by shopper 1. Shopper 1 viewed earlier.
    S4 = [(1, [[0, 0]]), (2, [[DAY, 0], [2 * DAY, 2]])]
    P = base(p_forwarded_link=1.0)
    o = score(S4, P, Setup("today"))
    assert o["false_match"] == 1 and o["missed"] == 0, o
    assert score(S4, P, Setup("none", link="none"))["correct"] == 1
    assert score(S4, P, Setup("token", link="token", fwd_accept=0.0))["correct"] == 1
    assert score(S4, P, Setup("token", link="token", fwd_accept=1.0))["false_match"] == 1


def test_refused_consent_never_linked():
    o = score(S, base(p_refuse_consent=1.0), Setup("ask", asks=("visit1",), acc=1.0))
    assert o["unlinked"] == 1 and o["consent_violation"] == 0 and o["loss_consent"] == 1, o


def test_fast_groups_same_rule():
    P = base(p_shared_email=1.0, max_group_size=2)
    sess = [(i, [[0, 2]], True) for i in range(5)]
    g = make_groups_fast(sess, 1, P)
    assert [len(x) for x in g] == [2, 2, 1], g


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
