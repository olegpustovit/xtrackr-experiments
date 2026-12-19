# Question 1: When a shopper comes back and buys, how often is the purchase connected to that shopper's first visit?

**Example.** Anna looks at a jacket in a web shop on Monday. Eight days later she comes back and buys it. The shop wants to connect the purchase to Monday's visit, because that visit shows what brought her to the shop. This fails if her browser deleted the cookie in between, if an ad blocker stopped the tracking script, or if she paid on a separate checkout domain. It goes wrong in another way if the purchase is connected to the visit of another person, for example her brother, who uses the same laptop.

We compare five tracking setups on the same recorded shoppers and count, for each setup, how many purchases end up in each of these four groups.

RESULTS_PLACEHOLDER

## The tracking setups

| # | Tracking setup | How a returning browser is recognised | What else is used | Name in the xtrackr config |
|---|---|---|---|---|
| 1 | Tracking script alone | A script on the page (often called a "pixel") stores an ID in the browser. Safari deletes IDs stored by a script after some days without a visit (a cookie lifetime limit). Ad blockers stop the script. | Nothing. The script also reports the purchase. | `pixel` |
| 2 | Tracking script plus the shop's order records | As 1. | The shop's server also reports every order with its order number, so no order is lost. This report carries no browser ID. | `conventional` |
| 3 | Server-set cookie without email or phone matching | The shop's own server sets the cookie. The Safari limit for script storage does not apply, and an ad blocker stops it only with probability `p_adblock_blocks_first_party`. Links from an in-app browser and to the checkout domain carry the ID. | The shop's order records, without email or phone. | `fpta`, run a second time with `p_login`, `p_checkout_email` and `p_checkout_phone` set to 0 |
| 4 | FPTA | As 3. | Deterministic matching: a login or a checkout gives an email address, and sometimes a phone number. Browsers and orders with the same email or phone are joined to one customer. Retroactive attribution: when a browser is identified, its anonymous page views of the 28 days before are given to that customer. | `fpta` |
| 5 | FPTA without retroactive attribution | As 4. | As 4, but page views from before the identification are not given to the customer. | `fpta_no_retro` |

Setup 3 was added to have a fairer comparison than setup 1. It needs no change to xtrackr: with the three probabilities at 0, the FPTA code never sees an email or a phone number, so only the server-set cookie and the links are left. The random draws for all other things stay the same, so setup 3 sees the same simulated shoppers as the other setups.

## Method, step by step

1. **Build xtrackr.** The Makefile clones xtrackr into `../build/xtrackr`, checks out the version in `../XTRACKR_VERSION` and builds it with `cargo build --release`. No file of xtrackr is changed.
2. **Start PostgreSQL.** `scripts/with_postgres.sh` starts a private PostgreSQL server (data directory `../build/pg/q1_tracking_setups`, a free port, one database per dataset) and stops it at the end. The tools come from PATH, or from `nix shell nixpkgs#postgresql` if they are not installed.
3. **Prepare the data** (`scripts/prepare_data.py`).
   - OTTO: the full training file is read once as a stream from the ZIP archive (12,899,779 sessions). A broken last line would be skipped and counted. We keep only sessions with at least one purchase ("buyers", 1,626,338 sessions) and take a deterministic sample of them. A session is kept when `SplitMix64(seed, session id) mod 1,000,000` is below a limit. This is the rule of `xtrackr replay sample`.
   - RetailRocket: `view`, `addtocart` and `transaction` become `clicks`, `carts` and `orders`. One visitor ID is one shopper. Events are sorted by time. All rows of one transaction ID become one purchase. We keep only visitors with at least one purchase (11,719) and take a deterministic sample of them with the same rule.
   - Why only buyers: only purchases are scored. A shopper who never buys matters only as somebody a buyer can share a device or an email with. The check in step 7 shows that the results stay the same when shoppers who never buy are included.
4. **Write the simulation config.** On every run, `scripts/run_experiments.py` reads `../assumptions.json` and writes the config file for xtrackr from it. No assumed value is stored in this folder, except the few in `extra_assumptions.json` (see below).
5. **Run the simulation on recorded sessions** (`xtrackr replay run`, described in `docs/replay.md` of xtrackr). For every shopper it draws, by the rules in the next section, what browser they use, whether they refuse consent, and so on. Then it sends the page views, logins and orders of each tracking setup through the real xtrackr code (event intake, order recording, identity matching) into PostgreSQL. All setups get the same draws. A seed fixes the draws. We use 5 seeds.
6. **Score every purchase** (`scripts/scoring.py`). For a purchase at time *t* and a window of *W* days, the *first visit* is the shopper's first recorded event between *t − W* and *t*. Purchases with no such event are left out. The setup's answer is the earliest stored event that has the same customer as the order row (or the same browser ID, if the order row has no customer). Each purchase falls in one group:
   - **connected to first visit**: the setup's answer is exactly the first visit;
   - **false match**: the answer is an event of another person;
   - **right shopper, later visit**: the answer is an event of the right person, but a later one, so the true first visit is lost;
   - **missed match**: the purchase is not connected to any earlier event.

   xtrackr scores each run itself with these rules, but it only writes totals over all purchases. Question 1 asks about shoppers who *come back*, so we score each purchase again from the database rows and split the purchases in two: **returning** (the first visit is an earlier visit than the one with the purchase; a new visit starts after `visit_gap_minutes` without an event) and **same visit**. For every run the script checks that our totals over all purchases are equal to the totals of xtrackr, and stops if they are not. They were equal in every run.
7. **Stages.**
   - *Main result*: every assumption at its value, 5 seeds, windows of 7 days, 28 days and no limit.
   - *Check with all sessions* (OTTO only): the same on a sample of all OTTO sessions, buyers or not.
   - *Shoppers with more than one browser*: see the section "Browser switches" below.
   - *Sensitivity, one assumption at a time*: each assumption is set to the lowest and to the highest value of its range in `assumptions.json`, the others stay at their value; 5 seeds each.
   - *Sensitivity, all assumptions at once*: 200 random draws; in each draw every assumption gets a value drawn uniformly from its range. A linear regression on the standardised assumptions (standardised regression coefficients) and the Spearman rank correlation show which assumptions decide the outcome.
8. **Write the tables** (`scripts/summarize.py`): means over seeds with the lowest and highest seed, and the standard deviation in the CSV files.

## What is real and what is added by rule

| Real: taken from the recorded data | Added by rule: drawn at random from the assumptions |
|---|---|
| Which shopper (visitor ID) made each event | Whether the shopper's browser is Safari (`p_safari`) |
| The time of every page view, add-to-cart and purchase, and so also the gaps between visits | How long a cookie lives (`safari_script_storage_days`, `server_cookie_days`, `safari_server_cookie_days`) |
| The product of every event | Whether the shopper refuses consent (`p_refuse_consent`) or uses an ad blocker (`p_adblock`, `p_adblock_blocks_first_party`) |
| Which events are purchases | Whether a visit starts in an in-app browser and whether the link to the normal browser carries the ID (`p_inapp`, `p_inapp_link_carry`) |
| | Whether the shopper logs in during a visit (`p_login`) |
| | The email address and the phone number of every shopper (random strings), and whether the checkout captures them (`p_checkout_email`, `p_checkout_phone`) |
| | Whether the checkout runs on a separate domain and whether the link to it carries the ID (`p_checkout_domain`, `p_checkout_link_carry`) |
| | How often the shop's server repeats an order report (`webhook_retries`) |
| | Which shoppers share a device, an email or a phone number, got a reused phone number, or opened a forwarded link (`p_shared_device`, `p_shared_email`, `p_shared_phone`, `p_reassigned_phone`, `p_forwarded_link`, `max_group_size`). Only shoppers next to each other in the input file can share. |
| | In the browser-switch runs only: which of the shopper's browsers each visit uses |

Also set by us, not measured: a new visit starts after `visit_gap_minutes` without an event; a purchase is all ordered products of one shopper with the same timestamp (OTTO) or one transaction ID (RetailRocket).

The datasets contain no browsers, no cookies, no logins, no emails and no devices. So every number in the results is a property of the recorded visit times combined with the assumptions. It is not a measurement of a real shop.

## Browser switches

In the simulation at the pinned xtrackr version every shopper has exactly one device with one browser, apart from short in-app browser visits. A shopper never moves from a phone to a laptop. This is the main case where an email address can connect visits that a cookie cannot, so without it the benefit of deterministic matching cannot show.

We can express this case without changing xtrackr. The simulation lets shoppers who are next to each other in the input file share an email address and a phone number. For this stage we write each recorded shopper as `browsers_per_shopper` input sessions in a row, one per browser. The first visit goes to browser 0. Before each later visit the shopper changes to another browser with probability `p_browser_switch`. The run sets `p_shared_email = p_shared_phone = 1`, `max_group_size = browsers_per_shopper` and all other sharing to 0. Then xtrackr puts exactly the sessions of one shopper in one group, with one email and one phone number, but with separate cookies. Our scorer treats the sessions of one shopper as one person. The totals of xtrackr itself are not usable for these runs, because xtrackr counts each browser as a different person; we still check them against our per-session totals in every run.

Two things differ from the main runs: there is no sharing between different people (so no false matches), and Safari, consent refusal and ad blocker are drawn for each browser, not for each person. The two values for this stage are not in `../assumptions.json`. They are in `extra_assumptions.json` and come from the pilot script, without a source.

## Run it

```sh
make            # build xtrackr, prepare data, run every stage, write results/
```

Needs: `cargo` (Rust, version from xtrackr's `rust-toolchain.toml`), `uv`, PostgreSQL tools on PATH or `nix`, the datasets in `../data` (`make data` in the repository root).

Parts can be run alone: `make build`, `make data`, `make run`, `make summary`. `make run STAGES=baseline,check` runs only some stages. Sample sizes are variables at the top of the Makefile.

RUNTIME_PLACEHOLDER

## Result files

All files are in `results/`. `summary.md` has the tables in readable form.

| File | Content |
|---|---|
| `summary.md` | All tables. |
| `run_info.json` | xtrackr version, PostgreSQL version, machine, seeds, sample sizes, run times, and every assumed value, range and source that was used. |
| `baseline_runs.csv` | Main result, one row per dataset, seed, setup, window and purchase group. Counts. |
| `baseline.csv` | The same as shares, with mean, standard deviation, lowest and highest seed. |
| `baseline_gaps.csv` | Differences between FPTA and each other setup. |
| `baseline_world.csv` | What the simulation drew in each main run (how many shoppers share a device and so on). |
| `check_all_sessions_runs.csv`, `check_all_sessions.csv` | The check with all OTTO sessions; same columns as the two baseline files. |
| `browser_switch_runs.csv`, `browser_switch.csv`, `browser_switch_gaps.csv` | Shoppers with more than one browser; same columns, plus `p_browser_switch` and `browsers_per_shopper`. |
| `sensitivity_one_at_a_time_runs.csv` | One assumption at a time: counts per run. |
| `sensitivity_one_at_a_time.csv` | One assumption at a time: shares, gaps and their change per assumption and end of range. |
| `sensitivity_joint_draws.csv` | All assumptions at once: the drawn values and the counts of every draw. |
| `sensitivity_joint.csv` | All assumptions at once: regression coefficient and rank correlation per assumption and outcome. |
| `sensitivity_joint_outcomes.csv` | All assumptions at once: how each outcome is spread over the draws. |

### Columns of the `*_runs.csv` files (counts)

| Column | Meaning |
|---|---|
| `dataset` | `otto`, `retailrocket`, or `otto_all_sessions` (the check). |
| `seed` | The seed of the random draws. |
| `setup` | `pixel` = tracking script alone; `conventional` = tracking script plus the shop's order records; `server_cookie` = server-set cookie without email or phone matching; `fpta` = FPTA; `fpta_no_retro` = FPTA without retroactive attribution. |
| `window` | How far back we look for the first visit: `7d`, `28d`, or `all` (no limit). |
| `purchases_included` | `returning`: the first visit is an earlier visit than the one with the purchase. `same_visit`: the first visit is the visit with the purchase. `all`: both together. |
| `purchases` | Number of purchases (only filled for `all`). |
| `no_prior` | Purchases with no earlier event of the shopper in the window. They are not scored (only filled for `all`). |
| `eligible` | Purchases that are scored. Every share uses this number as 100%. |
| `correct` | Purchases connected to the shopper's first visit. |
| `correct_mixed_history` | Part of `correct`: the first visit is right, but the visits connected to the purchase also include visits of another person. |
| `false_match` | Purchases connected to a visit of another person. |
| `right_shopper_later_visit` | Purchases connected to the right person, but to a later event than the first visit. |
| `missed` | Purchases not connected to any earlier event. This includes the purchases of shoppers who refused consent, in every setup. |
| `consent_violation` | Purchases of a shopper who refused consent that were connected anyway. Should be 0. |
| `false_match_shared_device`, `..._shared_email`, `..._shared_or_reassigned_phone`, `..._forwarded_link`, `..._several` | The false matches split by what the two people share. `several`: more than one of these. |
| `assumption`, `end`, `value` | (one at a time) The assumption that was changed, whether to the `low` or `high` end of its range, and the value. `(none)`, `base`: nothing changed. |
| `draw` and one column per assumption | (all at once) The number of the draw and the drawn values. |
| `p_browser_switch`, `browsers_per_shopper` | (browser switch) The probability of changing browser before a visit, and the number of browsers. |

### Columns of the summary files (shares)

| Column | Meaning |
|---|---|
| `seeds` | Number of seeds behind the row. |
| `eligible_purchases_mean` | Mean number of scored purchases per run. |
| `connected_to_first_visit_*` | `correct / eligible`. |
| `false_match_*` | `false_match / eligible`. |
| `right_shopper_later_visit_*` | `right_shopper_later_visit / eligible`. |
| `missed_*` | `missed / eligible`. |
| `consent_violation_*` | `consent_violation / eligible`. |
| `connected_with_other_shoppers_visits_in_history_*` | `correct_mixed_history / eligible`. |
| `*_mean`, `*_sd`, `*_min`, `*_max` | Mean, standard deviation (n − 1), lowest and highest value over the seeds. |
| `false_match_<cause>_mean` | Mean share of false matches with that cause. |
| `gap` (in `*_gaps.csv`) | Which difference: share connected by FPTA minus share connected by the other setup, computed for each seed. `mean`, `sd`, `min`, `max` are over the seeds. 0.10 means 10 percentage points. |
| `end_of_range`, `value` (one at a time) | Which end of the range and its value. |
| `connected_<setup>_*`, `false_match_<setup>_*`, `gap_<name>_*` (one at a time) | Shares and gaps at that value. |
| `change_of_<measure>_*` (one at a time) | The measure at that value minus the measure with every assumption at its value, computed for each seed. |
| `outcome` (all at once) | A gap, or `connected_<setup>`, or `false_match_<setup>`. |
| `standardised_regression_coefficient` | By how many standard deviations the outcome moves when the assumption moves by one standard deviation, with the other assumptions held fixed (linear regression over the draws). |
| `spearman_rank_correlation` | Rank correlation between the assumption and the outcome over the draws. |
| `r_squared_of_fit` | Share of the variation of the outcome that the linear regression explains. |
| `p05`, `median`, `p95`, `share_of_draws_above_zero` (all at once) | Spread of the outcome over the draws. |

## Extra assumptions

`extra_assumptions.json` lists what this experiment needs and `../assumptions.json` does not have: the purchase unit, the three windows, the fixed 28 days of retroactive attribution in xtrackr, and the two values of the browser-switch stage (`p_browser_switch`, `browsers_per_shopper`), which have no source yet. It also holds placeholder ranges that are used only if an assumption in `../assumptions.json` has no range.

## Limitations

LIMITS_PLACEHOLDER
