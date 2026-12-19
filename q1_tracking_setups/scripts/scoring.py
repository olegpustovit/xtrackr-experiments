"""Score one finished simulation run purchase by purchase.

xtrackr scores every run itself and writes totals per tracking setup. Those totals mix
two kinds of purchases: purchases made in the shopper's first visit, and purchases made
when the shopper came back. Question 1 is about the second kind. xtrackr does not write
a result per purchase, so this module reads the rows that the simulation left in the
database and scores each purchase again, with the same rules as xtrackr
(crates/xtrackr/src/replay/score.rs). The totals over all purchases must be equal to the
totals that xtrackr reports. run_experiments.py checks this for every run and stops if
they differ.

To find a purchase in the database we need the order ID and the event IDs that the
simulation gave to the input events. They are random, but they depend only on the seed,
the session ID and the position of the event. `Truth` rebuilds them.
"""

import json
import uuid
from bisect import bisect_left

from splitmix import GROUP_STREAM, ID_STREAM, USER_STREAM, SplitMix64

BROWSER_STREAM = 100  # our own stream for the browser-switch runs; xtrackr uses 0 to 7

SETUPS = ["pixel", "conventional", "fpta", "fpta_no_retro"]  # order as in xtrackr (config.rs)
COLLISIONS = ["p_shared_device", "p_shared_email", "p_shared_phone", "p_reassigned_phone", "p_forwarded_link"]
OUTCOMES = ["correct", "correct_mixed_history", "false_match", "right_shopper_later_visit", "missed", "consent_violation"]
CAUSES = ["shared_device", "shared_email", "shared_or_reassigned_phone", "forwarded_link", "several"]
DAY_MS = 86_400_000


class Truth:
    """What really happened: which shopper made which event and which purchase."""

    def __init__(self, path, seed, visit_gap_minutes, parts_per_person=1):
        """parts_per_person: 1 in the normal runs, where one input session is one shopper.
        In the browser-switch runs one shopper is written as several input sessions in a
        row, one per browser; then this is the number of browsers."""
        gap_ms = int(visit_gap_minutes * 60_000)
        self.sessions = []  # session IDs in file order
        self.refuse_draw = []  # per shopper: number in [0,1); refuses consent if below p_refuse_consent
        self.collision_draws = []  # per shopper: five numbers in [0,1), one per kind of collision
        self.ev_user = []  # per event: index of the shopper
        self.ev_ts = []
        self.ev_visit = []  # per event: number of the visit inside the shopper's history
        self.ev_id = []  # per event: event ID before the per-setup change (128-bit integer)
        self.user_first_event = []  # per shopper: index of the first event
        self.purchases = []  # (order ID, shopper index, event index)
        with open(path) as handle:
            for line in handle:
                record = json.loads(line)
                session = record["session"]
                user = len(self.sessions)
                self.sessions.append(session)
                group = SplitMix64.keyed(seed, session, GROUP_STREAM)
                self.collision_draws.append([group.uniform() for _ in range(5)])
                rng = SplitMix64.keyed(seed, session, USER_STREAM)
                rng.next()  # Safari draw, not needed here
                self.refuse_draw.append(rng.uniform())
                ids = SplitMix64.keyed(seed, session, ID_STREAM)
                ids.next()  # email
                ids.next()  # phone
                self.user_first_event.append(len(self.ev_ts))
                last_order = None
                last_ts = None
                visit = -1
                for event in record["events"]:
                    ts = event["ts"]
                    is_order = event["type"] == "orders"
                    if is_order:
                        # Purchase unit "order": order events of one shopper with the same
                        # timestamp are one purchase. xtrackr keeps the first and drops the rest.
                        if last_order == ts:
                            continue
                        last_order = ts
                    if last_ts is None or ts - last_ts >= gap_ms:
                        visit += 1
                        ids.next()  # visit ID (two draws)
                        ids.next()
                    last_ts = ts
                    index = len(self.ev_ts)
                    if is_order:
                        self.purchases.append((str(uuid.UUID(int=ids.uuid_int())), user, index))
                    self.ev_user.append(user)
                    self.ev_ts.append(ts)
                    self.ev_visit.append(visit)
                    self.ev_id.append(ids.uuid_int())
        self.user_first_event.append(len(self.ev_ts))
        self.by_id = {value: index for index, value in enumerate(self.ev_id)}
        # Time order over all shoppers. Ties: file order of the shopper, then input order.
        self.time_order = sorted(range(len(self.ev_ts)), key=lambda i: (self.ev_ts[i], i))
        # Two ways to say who owns an event. "session": the input session, as xtrackr sees it.
        # "person": the real shopper. They differ only in the browser-switch runs.
        session_events = [range(self.user_first_event[u], self.user_first_event[u + 1]) for u in range(len(self.sessions))]
        self.views = {"session": (self.ev_user, session_events, self.ev_visit)}
        if parts_per_person == 1:
            self.views["person"] = self.views["session"]
        else:
            ev_owner = [user // parts_per_person for user in self.ev_user]
            owner_events = []
            ev_visit = [0] * len(self.ev_ts)
            for person in range(len(self.sessions) // parts_per_person):
                first = self.user_first_event[person * parts_per_person]
                end = self.user_first_event[(person + 1) * parts_per_person]
                own = sorted(range(first, end), key=lambda i: (self.ev_ts[i], i))
                visit, last = -1, None
                for index in own:
                    # A change of browser also starts a new visit.
                    if last is None or self.ev_ts[index] - self.ev_ts[last] >= gap_ms or self.ev_user[index] != self.ev_user[last]:
                        visit += 1
                    ev_visit[index] = visit
                    last = index
                owner_events.append(own)
            self.views["person"] = (ev_owner, owner_events, ev_visit)

    def groups(self, values):
        """Shoppers that share something, formed as in world.rs (Grouper).

        Returns per shopper: (group number, set of what the shopper shares with the first
        shopper of the group)."""
        probabilities = [values[name] for name in COLLISIONS]
        result = []
        group = -1
        size = 0
        for draws in self.collision_draws:
            flags = frozenset(i for i in range(5) if draws[i] < probabilities[i])
            if size > 0 and size < values["max_group_size"] and flags:
                size += 1
                result.append((group, flags))
            else:
                group += 1
                size = 1
                result.append((group, frozenset()))
        return result


NULL = "\\N"  # how PostgreSQL COPY writes an empty value


def cause_of(flags):
    kinds = set()
    for flag in flags:
        kinds.add({0: "shared_device", 1: "shared_email", 2: "shared_or_reassigned_phone", 3: "shared_or_reassigned_phone", 4: "forwarded_link"}[flag])
    return kinds.pop() if len(kinds) == 1 else "several"


def score_setup(truth, groups, setup, event_rows, order_rows, windows_days, p_refuse_consent, view="session"):
    """Score one tracking setup.

    view: "session" scores as xtrackr does (one input session is one shopper). "person" is
    for the browser-switch runs, where several input sessions belong to one shopper.

    event_rows: lines "event_id<TAB>browser_id<TAB>customer_id" from the events table.
    order_rows: lines "order_id<TAB>browser_id<TAB>customer_id" from the orders table.
    Returns {(window, subset): {count name: number}}; subset is all, returning or same_visit.
    """
    mask = SETUPS.index(setup) + 1  # xtrackr gives each setup its own copy of the event IDs
    # A stored event can carry a browser ID, a customer ID, both or none.
    seen = {}
    for line in event_rows:
        event_id, browser, customer = line.rstrip("\n").split("\t")
        if browser != NULL or customer != NULL:
            index = truth.by_id.get(int(event_id.replace("-", ""), 16) ^ mask)
            if index is not None:
                seen[index] = (browser, customer)
    # The server's key for a purchase: the customer when the order row has one, else the browser.
    key_of_order = {}
    for line in order_rows:
        order_id, browser, customer = line.rstrip("\n").split("\t")
        if customer != NULL:
            key_of_order[order_id] = "c" + customer
        elif browser != NULL:
            key_of_order[order_id] = "b" + browser
    # The linked history of a key: all stored events with that customer (or that browser), in time order.
    linked = {}
    for index in truth.time_order:
        row = seen.get(index)
        if row is not None:
            if row[0] != NULL:
                linked.setdefault("b" + row[0], []).append(index)
            if row[1] != NULL:
                linked.setdefault("c" + row[1], []).append(index)
    linked_ts = {key: [truth.ev_ts[i] for i in indices] for key, indices in linked.items()}

    names = ["purchases", "no_prior", "eligible"] + OUTCOMES + ["false_match_" + cause for cause in CAUSES]
    labels = ["all" if days is None else f"{days}d" for days in windows_days]
    tallies = {(label, subset): dict.fromkeys(names, 0) for label in labels for subset in ("all", "returning", "same_visit")}
    ev_ts, ev_user = truth.ev_ts, truth.ev_user
    ev_owner, owner_events, ev_visit = truth.views[view]
    for order_id, user, purchase_event in truth.purchases:
        t = ev_ts[purchase_event]
        owner = ev_owner[purchase_event]
        own = owner_events[owner]
        for days, label in zip(windows_days, labels):
            since = -(1 << 62) if days is None else t - days * DAY_MS
            # The target: the shopper's first event in the window before the purchase.
            target = None
            for index in own:
                if ev_ts[index] >= since:
                    target = index
                    break
            if target is None or ev_ts[target] >= t:
                tallies[(label, "all")]["purchases"] += 1
                tallies[(label, "all")]["no_prior"] += 1
                continue
            subset = "returning" if ev_visit[target] < ev_visit[purchase_event] else "same_visit"
            outcome = "missed"
            mixed = False
            cause = None
            key = key_of_order.get(order_id)
            if key is not None and key in linked:
                indices, stamps = linked[key], linked_ts[key]
                position = bisect_left(stamps, since)
                if position < len(indices) and stamps[position] < t:
                    found = indices[position]
                    if truth.refuse_draw[user] < p_refuse_consent:
                        outcome = "consent_violation"
                    elif found == target:
                        outcome = "correct"
                        position += 1
                        while position < len(indices) and stamps[position] < t:
                            if ev_owner[indices[position]] != owner:
                                mixed = True
                                break
                            position += 1
                    elif ev_owner[found] != owner:
                        outcome = "false_match"
                        other = ev_user[found]
                        if groups[other][0] != groups[user][0]:
                            raise RuntimeError("a purchase is linked to a shopper outside its group")
                        cause = cause_of(groups[user][1] | groups[other][1])
                    else:
                        outcome = "right_shopper_later_visit"
            for name in ("all", subset):
                tally = tallies[(label, name)]
                tally["purchases"] += 1
                tally["eligible"] += 1
                tally[outcome] += 1
                if mixed:
                    tally["correct_mixed_history"] += 1
                if cause:
                    tally["false_match_" + cause] += 1
    return tallies


def write_browser_switch_input(source, target, seed, p_switch, browsers, visit_gap_minutes):
    """Give every shopper several browsers and write one input session per browser.

    The recorded visits of a shopper stay as they are. The first visit happens in browser 0.
    Before each later visit the shopper changes to another browser with probability p_switch.
    The browsers of one shopper are written as `browsers` sessions in a row (some may be
    empty). The run then sets p_shared_email = p_shared_phone = 1 and max_group_size =
    browsers, so xtrackr puts exactly these sessions in one group and gives them one email
    and one phone number, but separate devices and cookies.
    """
    gap_ms = int(visit_gap_minutes * 60_000)
    with open(source) as reader, open(target, "w") as writer:
        for line in reader:
            record = json.loads(line)
            rng = SplitMix64.keyed(seed, record["session"], BROWSER_STREAM)
            parts = [[] for _ in range(browsers)]
            browser = 0
            last_ts = None
            for event in record["events"]:
                if last_ts is not None and event["ts"] - last_ts >= gap_ms:
                    # Both numbers are always drawn, so runs with a different p_switch
                    # use the same random numbers.
                    switch, step = rng.uniform() < p_switch, rng.next() % (browsers - 1)
                    if switch:
                        browser = (browser + 1 + step) % browsers
                last_ts = event["ts"]
                parts[browser].append(event)
            for index, events in enumerate(parts):
                writer.write(json.dumps({"session": record["session"] * browsers + index, "events": events}, separators=(",", ":")) + "\n")
