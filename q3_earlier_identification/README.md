# Question 3: collecting an exact identifier earlier

## The question

How many more purchases are connected to the shopper's first visit when the shop collects an exact identifier earlier?

We test three changes. Each one keeps **deterministic matching**: two visits are linked only when they share an exact identifier (a cookie, an email address, or a link token).

- **(a) Ask for an email address earlier.** Today the FPTA tracking setup learns the email address at checkout (or at a login). We add an ask before checkout: when the shopper adds to cart, on the second visit of a browser, or both. Acceptance rates: 10%, 30%, 50%, 100%.
- **(b) Link a browser switch that happens within seconds.** Example: a shopper taps an ad inside a social app, lands in the app's built-in browser, then taps "open in browser". We compare three tracking setups: no link, a permanent browser ID in the link (what xtrackr does today with `_xt`), and a one-time, short-lived signed token. A link can be forwarded to another person; we measure the false matches this causes.
- **(c) The ceiling.** What share of today's lost first visits each change can reach at best, and how many of the remaining losses are first-time buyers who are never identified before buying.

## What is real and what is added by rule

The datasets have no emails, no browsers, no cookies and no links. All of these are added by rule.

| Real (from the data) | Added by rule (from assumptions) |
|---|---|
| Which ID did what: page views, add-to-cart, orders | That one data ID is one person on one main device |
| Exact time of every event, so the real gaps between visits and before a purchase | Whether the device's browser is Safari, and how long its cookie lives |
| Which IDs buy, how often, and how soon after their first visit | Visits in an app's built-in browser, and whether the link carries the ID |
| | Visits on a second device (only with the cookie-loss assumptions) |
| | Logins, email and phone at checkout, consent refusal, ad blockers |
| | Whether a shopper accepts an early email ask |
| | Shared devices, shared emails and phones, forwarded links |
| | How fast the system browser opens after "open in browser", and how often a forwarded token is still valid |

All values come from `../assumptions.json` (shared by all questions). Values that Question 3 needs and that are not there are in `extra_assumptions.json`, in the same format: `p_second_device`, `ask_acceptance`, `switch_delay_seconds`, `token_lifetime_minutes`, `p_forwarded_token_unused`, `p_forwarded_open_within_lifetime`, `window_days` and `max_orders_per_shopper`. All the Question 3 values are unsourced, and so are most behaviour values in the shared file (for example `p_inapp`, `p_inapp_link_carry`, `p_login` and the shared-identifier rates). The results describe the model, not a real shop.

Note on the data IDs: an OTTO session ID and a RetailRocket visitor ID are themselves cookie-based. So "one ID = one person" is an assumption. Real people with several IDs in the data are invisible to us.

## Method, step by step

1. **Read the data** (`src/prepare.py`). OTTO: stream the ZIP archive `data/otto/otto-recsys-train.zip` (all 12,899,779 sessions are read) and keep a fixed 1% sample of sessions, chosen by a hash of the session ID (SplitMix64, salt 20260). A broken last line would be skipped and counted (there was none). The run uses a subset of this cache with the same hash at a lower rate: 2,000 per million, which gives 25,774 sessions. RetailRocket: all 1,407,580 visitors. Page view, add-to-cart and order events are kept with their times. Orders with the same time in one session count as one order.
2. **Leave out IDs with more than 20 orders** (`max_orders_per_shopper`). In RetailRocket 64 IDs have more than 20 orders (one has 526). Together they hold 4,758 of 20,362 orders, so a handful of IDs would decide every share. OTTO has none above 20 in the sample. The sensitivity table shows the result without this cap.
3. **Group people who share something** (shared device, email, phone, forwarded link), with the same rule as the simulation built into xtrackr (`docs/replay.md` in xtrackr). Groups without any order are dropped, because they cannot change a score.
4. **Draw the random events once per group and seed** (`src/sim.py`, `realise`). A visit starts after a 30-minute gap. Each visit may start in an app's built-in browser (its first page there, the rest in the system browser), may carry the ID in the link, may include a login, and with the cookie-loss assumptions may happen on a second device. Each purchase may run on a separate checkout domain. Every tracking setup runs on the same draws, so differences between setups are not noise from different draws.
5. **Run each tracking setup** (`run_setup`). All setups are FPTA as in xtrackr: a server-set cookie; a link ID is used when there is no cookie, and a cookie plus a different link ID joins the two browsers; login and checkout send an identify call; an identify call joins browsers and identifiers into one customer and attaches the browser's anonymous events from the 28 days before (retroactive attribution). The setups differ only in the three changes:
   - early email ask: when the trigger happens in a browser that is not yet identified, the shop asks once per browser and trigger; with the acceptance probability, the browser is identified with the shopper's email;
   - browser switch link: `no_link` ignores the link; `today` uses the permanent browser ID; `token` accepts the link only if the system browser opens before the token expires, and accepts a forwarded link only with probability (token not used yet) × (opened within the lifetime) = 0.5 × 0.2 = 0.1 by default. The token rides on the same links as today's ID, so the share of switches that carry it is the same (`p_inapp_link_carry` = 0.9). A best case lets every switch carry it.
6. **Score after all events**, as xtrackr's simulation does. For each purchase, the target is the buyer's first real event in the 28 days before the purchase. The purchase is **connected** when the earliest event in the history the server links to the order is that target. It is a **false match** when that earliest event belongs to another person. It is a **missed match** when a shopper who consented has no linked history, or only a later event of their own. Purchases of shoppers who refused consent are counted apart: no tracking setup may connect them. The four shares add up to 100%. We also count purchases whose linked history contains any event of another person ("mixed").
7. **Ceiling.** For every missed match we record whether the buyer was a first-time buyer who was never identified (login, accepted ask, checkout) before the purchase, and whether the browser that holds the first visit was ever identified.
8. **Repeat** for 5 seeds (1000 to 1004) and both datasets, with two assumption sets. **Default assumptions**: every value from `assumptions.json`, and no second device, as in the xtrackr simulation. **Cookie-loss assumptions**: the same, but Safari caps the server-set cookie at 7 days (the low end of the shared range of `safari_server_cookie_days`) and 15% of visits use a second device. Then change one assumption at a time to both ends of its range (**sensitivity**): 28 extra cells, each with 5 tracking setups.

## Command

~~~sh
cd q3_earlier_identification
make            # rebuilds the caches if missing, runs the tests, then the experiment
~~~

Options: `make OTTO_RUN_PER_MILLION=2000 SEEDS=5 PROCESSES=2`. Needs `uv` and Python 3.13. No third-party packages.

Finished jobs are saved in a checkpoint file. Its name depends on the code, the assumption values, the job list and the data, so a changed setup always starts fresh, and an interrupted run continues where it stopped. To recompute every job from the raw data: `make clean-cache && make`. To recompute only the experiment: `make clean-checkpoint && make`.

## Expected run time

- Data caches (first run only): about 12 minutes for RetailRocket and 16 minutes for OTTO here, but only about 1.5 and 1.6 minutes of CPU time. The machine was heavily shared.
- Experiment: 300 jobs (2 datasets × 30 cells × 5 seeds). On this machine, shared with other jobs at load averages between 30 and 360 on 8 cores, the sum of job wall times was 114 minutes. The run was interrupted three times by the tool environment. It continued from a checkpoint file (`data/cache/q3_earlier_identification/checkpoint_*.jsonl`), which is keyed by the code, the assumptions, the jobs and the data. The jobs were rerun on a quieter machine (load average 8.18 23.01 49.43): 5 seconds for an OTTO main job, 10 seconds for a RetailRocket main job, and 2 to 4 seconds for a sensitivity job. The new numbers were identical to the checkpoint. From these job times, we estimate a full run on an unloaded 8-core M1 at about 10 minutes with 2 processes, plus the caches. This is an estimate, not a measured full run.
- Faster options: `make SEEDS=5 OTTO_RUN_PER_MILLION=1000`, or `cd src && uv run --project .. python run.py --otto-per-million 2000 --only main` (main tables only).

## Result files

- `results/summary.md`: all tables (mean and [min–max] over seeds).
- `results/summary_table.csv`: the same numbers, one row per dataset, assumption set, sensitivity cell and tracking setup.
- `results/main_by_seed.csv`, `results/sensitivity_by_seed.csv`: raw counts per seed.
- `results/run_info.json`: run time, hardware, number of sessions read and used, IDs left out by the order cap.
- `src/test_sim.py`: small hand-made cases that check the model (run by `make`).

## Results

Mean over 5 seeds, [min–max] over seeds. OTTO / RetailRocket. Full tables: `results/summary.md`.

**Where purchases are lost today.** With the default assumptions, FPTA today connects 82.4% [81.6–83.0] / 84.6% [84.1–85.1] of purchases to the right first visit. The rest: refused consent 12.2% / 12.5% (by design, never connected), false matches 2.72% / 0.68%, missed matches 2.7% / 2.2%. So under the default assumptions little is left for earlier identification to fix. With the cookie-loss assumptions, FPTA today connects 75.6% [74.7–76.1] / 78.4% [78.0–78.7], and missed matches grow to 9.8% / 8.6%.

**(a) Ask for an email address earlier.**

| Tracking setup (cookie-loss assumptions) | Connected % OTTO | Connected % RetailRocket | False match % OTTO | False match % RetailRocket |
|---|---|---|---|---|
| FPTA today | 75.6 [74.7–76.1] | 78.4 [78.0–78.7] | 2.44 | 0.49 |
| Ask at add to cart, 10% | 76.0 | 78.6 | 2.45 | 0.49 |
| Ask at add to cart, 30% | 76.5 [75.6–76.9] | 79.1 [78.6–79.4] | 2.48 | 0.49 |
| Ask at add to cart, 50% | 77.1 | 79.6 | 2.49 | 0.49 |
| Ask at add to cart, 100% | 78.7 [78.3–79.0] | 80.8 [80.1–81.2] | 2.56 | 0.51 |
| Ask at add to cart or second visit, 30% | 77.2 [76.3–77.8] | 79.7 [79.2–79.9] | 2.65 | 0.51 |
| Ask at add to cart or second visit, 100% | 80.0 [79.6–80.7] | 82.0 [81.5–82.4] | 2.95 | 0.56 |
| Ask on the first page of every browser, 100% (ceiling) | 84.3 [84.0–84.8] | 86.4 [85.8–87.1] | 3.40 | 1.00 |

With the default assumptions the same asks add only 0.1 point at 30% acceptance (82.5 / 84.7), and at most 1.8 / 1.7 points in the ceiling. Earlier asks raise false matches a little. Reason: a shopper who shares an email address with another person now identifies browsers that would never have reached checkout, so more of the other person's events join the same customer. With the default assumptions on OTTO, asking on a second visit at 100% even lowers the connected share (82.0 against 82.4), because the added false matches outweigh the recovered first visits.

**(b) Browser switch from an app's built-in browser.**

| Tracking setup (default assumptions) | Connected % OTTO | Connected % RetailRocket | False match % OTTO | False match % RetailRocket |
|---|---|---|---|---|
| No link | 72.0 [71.4–72.6] | 69.7 [69.1–70.7] | 2.12 | 0.48 |
| Permanent ID in the link (FPTA today) | 82.4 [81.6–83.0] | 84.6 [84.1–85.1] | 2.72 [2.44–3.07] | 0.68 [0.53–0.85] |
| One-time token | 82.9 [82.1–83.5] | 84.7 [84.3–85.1] | 2.23 [1.91–2.64] | 0.55 [0.43–0.72] |
| One-time token, every switch carries it (best case) | 83.6 [82.6–84.2] | 85.4 [85.0–85.9] | 2.22 | 0.55 |

The link matters a lot: without it, 10.4 / 14.9 points are lost. A one-time token connects the same switches as the permanent ID. Its gain comes from fewer false matches through forwarded links: 2.72% → 2.23% (OTTO) and 0.68% → 0.55% (RetailRocket). The size of this gain depends on how many forwarded tokens are still valid. If all are (100%), the token is no better than the permanent ID. If 0% are, false matches are 2.18% / 0.55%. With 5% of sessions arriving through a forwarded link (top of its range), false matches today rise to 5.43% / 1.22%, while the token keeps them at 2.44% / 0.60%. The token lifetime (0.5 to 60 minutes) and the switch delay (2 to 60 seconds) made almost no difference, because a switch takes seconds by assumption. These two values have no data behind them.

**(c) Ceiling.** Share of today's missed matches that each change removes at best (100% acceptance or every switch carrying the token):

| Change | Default: OTTO | Default: RetailRocket | Cookie loss: OTTO | Cookie loss: RetailRocket |
|---|---|---|---|---|
| Ask at add to cart | 12% [7–16] | 15% [14–18] | 32% [25–36] | 28% [24–29] |
| Ask at add to cart or second visit | 13% [10–18] | 17% [15–19] | 50% [44–55] | 42% [40–44] |
| Token on every switch | 25% [16–30] | 32% [30–33] | 6.5% [4–8] | 8% [7.5–8.6] |
| Ask on the first page of every browser | 99% | 100% | 99% | 100% |

Of today's missed matches, 46% [42–50] / 68% [65–70] (default) and 55% [52–57] / 64% [62–66] (cookie loss) are first-time buyers who were never identified before buying. In 94% to 99.5% of missed matches, the first visit sits in a browser that is never identified at all. Only an ask on the very first page of a new browser reaches these, and that is the most intrusive ask. Its 100% case is a bound, not a realistic rate.

**Sensitivity** (`results/summary.md`, last table per dataset). The gain from early asks depends mostly on how often a shopper changes browser or device. With no second device and 7-day Safari cookies, the add-to-cart ask at 30% gains 0.2 points. With 30% of visits on a second device it gains 1.3 / 1.0 points, and the ceiling rises to 11.6 / 11.2 points. A higher login rate (0.4) halves the gain. The Safari share (0.15 to 0.35) changes little. Consent refusal scales everything: at 80% refusal, FPTA today connects only 19% of purchases. Without the order cap, RetailRocket results move by about 1 to 2 points (79.8 against 78.4 for FPTA today, cookie-loss assumptions).

## Privacy note on the signed one-time link

Browsers limit identifiers carried in links on purpose. For example, Safari removes known tracking parameters from links in some contexts, and caps cookies set by scripts. A one-time signed token is still an identifier in a link. It does not carry the browser ID, an email address or any personal data in readable form: it is a random value, signed by the shop's server, that the server can map back to one browser for a short time and only once. What it does: it lets the shop's own server join the two browsers of one shopper who switched from an app's built-in browser to the system browser within seconds. What it does not do: it does not let other sites read or join anything, it does not work after it has expired or been used, and it does not change what the shopper agreed to (the simulation sends no ID at all for a shopper who refused consent, in every tracking setup). Whether such a token is acceptable is a choice for the shop and its users; this experiment only measures how often it connects the right purchase and how often it causes false matches.

## Checks against the pilots

The pilot numbers named in the task come from `~/xtrackr-paper-research/xt-adv2`. Note: the 73.4% → 76.2% result and the 35% bound are in `f-security`. The 96.6% / 0.01% result is in `a-tracking`.

- **f-security, "73.4% → 76.2% at 30% acceptance" (ask at add to cart): did not reproduce in size.** We find +0.9 (OTTO) and +0.7 (RetailRocket) points with the cookie-loss assumptions, and +0.1 with the default assumptions. The pilot had more cookie loss and no other losses. Its Safari 7-day expiry hit the FPTA cookie for 35% of users. It made every in-app visit a whole new browser with no link. It had no consent refusal and no shared devices or emails, so it had no false matches. It counted a link only if the browser was identified before the order, and ignored retroactive attribution after the order. It used one seed and every 4th session of the first 794k lines of the file, so only early sessions.
- **f-security, "at most 35% of lost first visits reachable through cart-tied asks": reproduced with the cookie-loss assumptions** (32% OTTO, 28% RetailRocket at 100% acceptance). It did not reproduce with the default assumptions (12% / 15%).
- **c-systems, "73–78% of remaining losses are first-time buyers never identified": partly reproduced.** We find 64–68% on RetailRocket (the pilot's dataset) and 46–55% on OTTO. The pilot's model was different: 3 browsers per user, cookie clearing, no false matches, and 3 seeds.
- **a-tracking, "96.6% joined, 0.01% wrong" for switches within seconds: not rerun.** That pilot joined two browsers by matching the same product page within 60 seconds, under an assumed page reload. It used no shared identifier, so it is probabilistic matching (Question 2), not deterministic matching. Its numbers are not comparable with the token results here.

## Limitations

- Almost every assumed value is unsourced. The results describe the model, not a real shop.
- One data ID is treated as one person. OTTO covers 4 weeks and RetailRocket about 4.5 months, so long journeys are cut.
- The second device, cookie loss on Safari, the switch delay and the forwarded-token rates have no public data. The sensitivity tables show how much each matters.
- The email ask is the same for every shopper: one acceptance draw per ask, no fatigue, no effect of the ask on buying. A real ask may change who buys.
- The model is a Python re-implementation of the simulation built into xtrackr, for the FPTA tracking setup. It was checked by reading the Rust code and by small hand-made tests (`src/test_sim.py`), not by running the Rust simulation on the same draws. Random draws differ from xtrackr's, so numbers can agree only in distribution. Question 1 runs the Rust simulation; once its FPTA numbers exist, they should be compared with our "FPTA today, default assumptions" row. Differences to expect: our order cap and our sample.
- Earlier asks are modelled only as extra identify calls. The model does not include losses from the ask itself, such as shoppers who leave because of a pop-up.
- The cookie-loss assumptions are a stress case. The second-device share has no source, and the 7-day Safari cap on server-set cookies applies only to some shop setups.
- The run was resumed from a checkpoint after interruptions. Five jobs were rerun from scratch and matched exactly. The code changes made between calls touched only names, comments and the summary tables.
- The spread over seeds shows the effect of the random draws only. The data sample is fixed.
