# Question 1: results

This file is written by `scripts/summarize.py`. Do not edit it by hand. README.md explains every column.

## Status of the assumptions

- 9 of 22 assumed values in `assumptions.json` cite a published source. 13 are marked there as assumed without a published source: `p_adblock_blocks_first_party`, `p_inapp`, `p_inapp_link_carry`, `p_login`, `p_checkout_domain`, `p_checkout_link_carry`, `p_checkout_email`, `max_group_size`, `p_shared_device`, `p_shared_email`, `p_shared_phone`, `p_reassigned_phone`, `p_forwarded_link`.
- 0 of 22 ranges came from `extra_assumptions.json` (placeholders without a source).
- The two values of the browser-switch stage (`p_browser_switch`, `browsers_per_shopper`) have no source.
- The datasets hold no browsers, cookies, logins or emails. Every number below is a property of the recorded visit times combined with these assumptions. It is not a measurement of a real shop.

## What was run

| Item | Value |
|---|---|
| xtrackr version | 7665b5b97ea8fb8c39c7fe029222927dce949679 |
| PostgreSQL | postgres (PostgreSQL) 18.7 |
| Machine | arm64 Darwin 27.2.0, 8 cores |
| Seeds | 1, 2, 3, 4, 5 |
| Purchase unit | order (ordered products of one shopper with the same timestamp are one purchase) |
| Run time | 4599 s wall clock for the simulations (the two datasets run side by side) |
| OTTO samples | main runs: 5847 buyers; sensitivity runs: 226 buyers; check with all sessions: 13162 sessions |
| OTTO run time | 4599 s (3575 s in xtrackr, 1024 s in scoring), 840 xtrackr runs; stages: baseline 1967 s, check 467 s, switch 307 s, oat 1119 s, joint 740 s; load average of the machine at the end: 28 |
| RetailRocket data | 1407580 visitors read, 11719 with a purchase |
| RetailRocket samples | main runs: 5769 buyers; sensitivity runs: 249 buyers |
| RetailRocket run time | 4189 s (3319 s in xtrackr, 870 s in scoring), 830 xtrackr runs; stages: baseline 2010 s, switch 298 s, oat 964 s, joint 917 s; load average of the machine at the end: 70 |

## Main result

Every assumption at its value. Each cell is the mean over the seeds, with the lowest and highest seed in brackets. The four shares of a row add up to 100% together with consent violations (0 in every run unless stated below).

**OTTO, purchases of returning shoppers, 28-day window** (6209 purchases per run)

| Tracking setup | Connected to first visit | False match | Right shopper, later visit | Missed match |
|---|---|---|---|---|
| Tracking script alone | 40.6% (39.8% to 42.0%) | 0.64% (0.47% to 0.95%) | 8.5% (8.1% to 8.9%) | 50.2% (49.0% to 51.1%) |
| Tracking script plus the shop's order records | 40.6% (39.8% to 42.0%) | 0.64% (0.47% to 0.95%) | 8.5% (8.1% to 8.9%) | 50.2% (49.0% to 51.1%) |
| Server-set cookie without email or phone matching | 81.7% (81.2% to 82.2%) | 2.03% (1.69% to 2.54%) | 3.2% (2.8% to 3.5%) | 13.1% (12.4% to 13.6%) |
| FPTA | 80.6% (79.9% to 81.2%) | 4.05% (3.38% to 4.59%) | 2.8% (2.2% to 3.2%) | 12.6% (12.0% to 13.1%) |
| FPTA without retroactive attribution | 0.2% (0.1% to 0.3%) | 3.44% (3.11% to 3.86%) | 59.2% (58.8% to 60.2%) | 37.2% (36.4% to 37.9%) |

**RetailRocket, purchases of returning shoppers, 28-day window** (4499 purchases per run)

| Tracking setup | Connected to first visit | False match | Right shopper, later visit | Missed match |
|---|---|---|---|---|
| Tracking script alone | 41.2% (34.3% to 45.5%) | 0.44% (0.24% to 0.82%) | 11.2% (9.9% to 13.4%) | 47.1% (42.6% to 55.5%) |
| Tracking script plus the shop's order records | 41.2% (34.3% to 45.5%) | 0.44% (0.24% to 0.82%) | 11.2% (9.9% to 13.4%) | 47.1% (42.6% to 55.5%) |
| Server-set cookie without email or phone matching | 82.2% (77.7% to 86.0%) | 1.41% (0.98% to 1.65%) | 3.9% (2.8% to 6.9%) | 12.5% (9.4% to 18.0%) |
| FPTA | 82.5% (78.3% to 86.0%) | 2.75% (1.69% to 4.40%) | 3.1% (2.2% to 5.8%) | 11.7% (8.5% to 17.3%) |
| FPTA without retroactive attribution | 14.0% (13.0% to 15.1%) | 1.89% (1.36% to 3.27%) | 46.9% (41.6% to 50.4%) | 37.3% (34.4% to 44.0%) |

**OTTO, purchases of returning shoppers, 7-day window** (5697 purchases per run)

| Tracking setup | Connected to first visit | False match | Right shopper, later visit | Missed match |
|---|---|---|---|---|
| Tracking script alone | 42.5% (41.3% to 43.7%) | 0.52% (0.33% to 0.72%) | 6.1% (5.5% to 6.7%) | 50.9% (49.8% to 51.6%) |
| Tracking script plus the shop's order records | 42.5% (41.3% to 43.7%) | 0.52% (0.33% to 0.72%) | 6.1% (5.5% to 6.7%) | 50.9% (49.8% to 51.6%) |
| Server-set cookie without email or phone matching | 80.3% (79.7% to 80.6%) | 1.68% (1.33% to 2.07%) | 4.9% (4.5% to 5.2%) | 13.1% (12.4% to 13.7%) |
| FPTA | 81.3% (80.5% to 82.0%) | 3.51% (2.81% to 3.91%) | 2.6% (2.3% to 3.0%) | 12.6% (12.1% to 13.2%) |
| FPTA without retroactive attribution | 24.4% (24.0% to 24.7%) | 2.80% (2.35% to 3.19%) | 36.0% (35.6% to 37.3%) | 36.8% (35.7% to 37.6%) |

**RetailRocket, purchases of returning shoppers, 7-day window** (4248 purchases per run)

| Tracking setup | Connected to first visit | False match | Right shopper, later visit | Missed match |
|---|---|---|---|---|
| Tracking script alone | 42.6% (35.4% to 46.4%) | 0.39% (0.12% to 0.66%) | 10.0% (8.1% to 11.7%) | 47.1% (42.7% to 56.3%) |
| Tracking script plus the shop's order records | 42.6% (35.4% to 46.4%) | 0.39% (0.12% to 0.66%) | 10.0% (8.1% to 11.7%) | 47.1% (42.7% to 56.3%) |
| Server-set cookie without email or phone matching | 82.7% (78.2% to 85.7%) | 1.23% (0.80% to 1.51%) | 3.8% (2.6% to 5.8%) | 12.3% (9.3% to 18.0%) |
| FPTA | 83.5% (79.0% to 85.8%) | 2.27% (1.41% to 3.27%) | 2.6% (1.9% to 3.7%) | 11.6% (8.4% to 17.3%) |
| FPTA without retroactive attribution | 30.0% (27.2% to 31.9%) | 1.42% (1.15% to 1.98%) | 32.4% (28.6% to 34.6%) | 36.1% (33.1% to 43.0%) |

**OTTO, purchases of returning shoppers, no window limit** (6209 purchases per run)

| Tracking setup | Connected to first visit | False match | Right shopper, later visit | Missed match |
|---|---|---|---|---|
| Tracking script alone | 40.6% (39.8% to 42.0%) | 0.64% (0.47% to 0.95%) | 8.5% (8.1% to 8.9%) | 50.2% (49.0% to 51.1%) |
| Tracking script plus the shop's order records | 40.6% (39.8% to 42.0%) | 0.64% (0.47% to 0.95%) | 8.5% (8.1% to 8.9%) | 50.2% (49.0% to 51.1%) |
| Server-set cookie without email or phone matching | 81.7% (81.2% to 82.2%) | 2.03% (1.69% to 2.54%) | 3.2% (2.8% to 3.5%) | 13.1% (12.4% to 13.6%) |
| FPTA | 80.6% (79.9% to 81.2%) | 4.05% (3.38% to 4.59%) | 2.8% (2.2% to 3.2%) | 12.6% (12.0% to 13.1%) |
| FPTA without retroactive attribution | 0.2% (0.1% to 0.3%) | 3.44% (3.11% to 3.86%) | 59.2% (58.8% to 60.2%) | 37.2% (36.4% to 37.9%) |

**RetailRocket, purchases of returning shoppers, no window limit** (4617 purchases per run)

| Tracking setup | Connected to first visit | False match | Right shopper, later visit | Missed match |
|---|---|---|---|---|
| Tracking script alone | 40.9% (33.8% to 45.2%) | 0.52% (0.26% to 0.87%) | 11.5% (10.4% to 13.7%) | 47.1% (42.7% to 55.3%) |
| Tracking script plus the shop's order records | 40.9% (33.8% to 45.2%) | 0.52% (0.26% to 0.87%) | 11.5% (10.4% to 13.7%) | 47.1% (42.7% to 55.3%) |
| Server-set cookie without email or phone matching | 81.8% (77.2% to 85.8%) | 1.54% (0.97% to 1.91%) | 4.2% (3.3% to 7.6%) | 12.4% (9.4% to 17.8%) |
| FPTA | 78.5% (74.1% to 82.0%) | 3.09% (1.78% to 5.11%) | 6.7% (5.7% to 9.7%) | 11.7% (8.5% to 17.2%) |
| FPTA without retroactive attribution | 0.5% (0.3% to 0.8%) | 2.26% (1.67% to 3.90%) | 59.4% (53.5% to 62.6%) | 37.9% (35.1% to 44.4%) |

**OTTO, all purchases with an earlier page view, 28-day window** (8908 purchases per run)

| Tracking setup | Connected to first visit | False match | Right shopper, later visit | Missed match |
|---|---|---|---|---|
| Tracking script alone | 41.4% (40.4% to 42.0%) | 0.63% (0.53% to 0.85%) | 7.5% (7.4% to 7.7%) | 50.5% (49.9% to 51.3%) |
| Tracking script plus the shop's order records | 41.4% (40.4% to 42.0%) | 0.63% (0.53% to 0.85%) | 7.5% (7.4% to 7.7%) | 50.5% (49.9% to 51.3%) |
| Server-set cookie without email or phone matching | 82.6% (82.3% to 83.0%) | 2.11% (1.67% to 2.46%) | 2.5% (2.2% to 2.8%) | 12.8% (12.3% to 13.5%) |
| FPTA | 81.4% (80.7% to 81.9%) | 4.01% (3.36% to 4.38%) | 2.2% (1.7% to 2.5%) | 12.4% (12.1% to 13.1%) |
| FPTA without retroactive attribution | 0.2% (0.1% to 0.4%) | 2.71% (2.49% to 3.00%) | 45.0% (44.6% to 45.8%) | 52.1% (51.2% to 52.7%) |

**RetailRocket, all purchases with an earlier page view, 28-day window** (8520 purchases per run)

| Tracking setup | Connected to first visit | False match | Right shopper, later visit | Missed match |
|---|---|---|---|---|
| Tracking script alone | 41.8% (37.7% to 44.0%) | 0.52% (0.35% to 0.73%) | 8.1% (7.3% to 9.6%) | 49.6% (47.2% to 54.6%) |
| Tracking script plus the shop's order records | 41.8% (37.7% to 44.0%) | 0.52% (0.35% to 0.73%) | 8.1% (7.3% to 9.6%) | 49.6% (47.2% to 54.6%) |
| Server-set cookie without email or phone matching | 83.1% (80.6% to 85.5%) | 1.77% (1.58% to 2.09%) | 2.6% (2.0% to 4.4%) | 12.5% (10.7% to 15.7%) |
| FPTA | 82.6% (80.4% to 84.8%) | 3.30% (2.80% to 4.28%) | 2.1% (1.6% to 3.7%) | 12.0% (10.2% to 15.2%) |
| FPTA without retroactive attribution | 8.1% (7.5% to 8.7%) | 1.43% (1.09% to 2.12%) | 30.6% (27.2% to 32.6%) | 59.9% (58.4% to 64.3%) |

Consent violations (a purchase of a shopper who refused consent that was connected anyway), summed over all runs, setups and windows: **0**.

### How often does a correctly connected purchase also carry another shopper's visits?

Returning shoppers, 28-day window, mean over seeds. The cause columns split the false matches by what the two shoppers share.

| Dataset | Tracking setup | Connected to first visit, but history also holds another shopper's visits | False match | cause: shared device | cause: shared email | cause: shared or reassigned phone | cause: forwarded link | cause: several |
|---|---|---|---|---|---|---|---|---|
| OTTO | Tracking script alone | 0.60% | 0.64% | 0.61% | 0.00% | 0.00% | 0.00% | 0.03% |
| OTTO | Tracking script plus the shop's order records | 0.60% | 0.64% | 0.61% | 0.00% | 0.00% | 0.00% | 0.03% |
| OTTO | Server-set cookie without email or phone matching | 2.07% | 2.03% | 1.39% | 0.00% | 0.00% | 0.57% | 0.08% |
| OTTO | FPTA | 3.81% | 4.05% | 1.39% | 1.48% | 0.51% | 0.57% | 0.10% |
| OTTO | FPTA without retroactive attribution | 0.11% | 3.44% | 1.23% | 1.17% | 0.43% | 0.49% | 0.11% |
| RetailRocket | Tracking script alone | 0.28% | 0.44% | 0.43% | 0.00% | 0.00% | 0.00% | 0.01% |
| RetailRocket | Tracking script plus the shop's order records | 0.28% | 0.44% | 0.43% | 0.00% | 0.00% | 0.00% | 0.01% |
| RetailRocket | Server-set cookie without email or phone matching | 1.38% | 1.41% | 0.97% | 0.00% | 0.00% | 0.38% | 0.07% |
| RetailRocket | FPTA | 2.93% | 2.75% | 1.00% | 1.08% | 0.20% | 0.39% | 0.08% |
| RetailRocket | FPTA without retroactive attribution | 0.14% | 1.89% | 0.56% | 0.84% | 0.15% | 0.21% | 0.12% |

### Gap between FPTA and the other setups

Difference in the share connected to the first visit, in percentage points, computed seed by seed (both setups see the same simulated shoppers). Returning shoppers.

| Gap | Dataset | 7-day window | 28-day window | No window limit |
|---|---|---|---|---|
| fpta minus script alone | OTTO | +38.8 (+37.9 to +40.4) | +40.0 (+39.2 to +41.1) | +40.0 (+39.2 to +41.1) |
| fpta minus script alone | RetailRocket | +40.9 (+33.8 to +50.4) | +41.3 (+35.1 to +51.7) | +37.7 (+31.3 to +48.2) |
| fpta minus script plus orders | OTTO | +38.8 (+37.9 to +40.4) | +40.0 (+39.2 to +41.1) | +40.0 (+39.2 to +41.1) |
| fpta minus script plus orders | RetailRocket | +40.9 (+33.8 to +50.4) | +41.3 (+35.1 to +51.7) | +37.7 (+31.3 to +48.2) |
| fpta minus server cookie | OTTO | +1.0 (+0.4 to +1.5) | -1.1 (-1.5 to -0.7) | -1.1 (-1.5 to -0.7) |
| fpta minus server cookie | RetailRocket | +0.8 (+0.1 to +2.2) | +0.3 (-1.1 to +1.2) | -3.3 (-4.8 to -2.2) |
| fpta minus fpta without retroactive | OTTO | +56.9 (+56.5 to +57.5) | +80.4 (+79.8 to +80.9) | +80.4 (+79.8 to +80.9) |
| fpta minus fpta without retroactive | RetailRocket | +53.5 (+51.8 to +54.6) | +68.5 (+65.3 to +72.6) | +78.1 (+73.6 to +81.2) |

## Check: does it matter that the main runs use only buyers?

The main OTTO runs use only sessions with a purchase. This check runs a sample of all OTTO sessions, so buyers also share devices and emails with shoppers who never buy. Returning shoppers, 28-day window.

| Tracking setup | Connected, buyers only (6209 purchases) | Connected, all sessions (1790 purchases) | False match, buyers only | False match, all sessions |
|---|---|---|---|---|
| Tracking script alone | 40.6% (39.8% to 42.0%) | 40.5% (39.3% to 42.8%) | 0.64% (0.47% to 0.95%) | 0.73% (0.28% to 1.56%) |
| Tracking script plus the shop's order records | 40.6% (39.8% to 42.0%) | 40.5% (39.3% to 42.8%) | 0.64% (0.47% to 0.95%) | 0.73% (0.28% to 1.56%) |
| Server-set cookie without email or phone matching | 81.7% (81.2% to 82.2%) | 81.9% (80.2% to 84.1%) | 2.03% (1.69% to 2.54%) | 1.85% (1.34% to 2.57%) |
| FPTA | 80.6% (79.9% to 81.2%) | 82.4% (81.7% to 83.9%) | 4.05% (3.38% to 4.59%) | 2.31% (1.79% to 3.07%) |
| FPTA without retroactive attribution | 0.2% (0.1% to 0.3%) | 0.2% (0.1% to 0.4%) | 3.44% (3.11% to 3.86%) | 1.65% (0.95% to 2.35%) |

## Shoppers who use more than one browser

In the runs above every shopper has one browser. Here every shopper has 3 browsers with separate cookies and one email address and phone number. Before each visit after the first, the shopper changes to another browser with the probability in the first column. These runs have no shared devices, emails or phones between different shoppers, so they have no false matches. A part of the buyers is used (see the table at the top). Returning shoppers, 28-day window.

Source of the probability and of the number of browsers: NOT SOURCED. Values of the pilot script (xt-adv2/c-systems/scripts/carriers.py: 0, 0.1, 0.3). Needs a source.

**OTTO: share of purchases connected to the first visit** (966 purchases per run)

| Probability of a browser switch | Tracking script alone | Tracking script plus the shop's order records | Server-set cookie without email or phone matching | FPTA | FPTA without retroactive attribution |
|---|---|---|---|---|---|
| 0.0 | 41.4% (38.7% to 45.8%) | 41.4% (38.7% to 45.8%) | 85.2% (83.9% to 87.0%) | 85.9% (84.7% to 87.5%) | 0.0% (0.0% to 0.0%) |
| 0.1 | 28.0% (25.3% to 31.9%) | 28.0% (25.3% to 31.9%) | 58.7% (55.4% to 61.9%) | 73.8% (72.2% to 76.7%) | 0.0% (0.0% to 0.0%) |
| 0.3 | 19.6% (18.5% to 20.4%) | 19.6% (18.5% to 20.4%) | 42.0% (40.4% to 43.6%) | 64.7% (62.8% to 66.9%) | 0.0% (0.0% to 0.0%) |

**RetailRocket: share of purchases connected to the first visit** (535 purchases per run)

| Probability of a browser switch | Tracking script alone | Tracking script plus the shop's order records | Server-set cookie without email or phone matching | FPTA | FPTA without retroactive attribution |
|---|---|---|---|---|---|
| 0.0 | 43.7% (40.2% to 46.4%) | 43.7% (40.2% to 46.4%) | 84.0% (81.9% to 86.7%) | 85.8% (83.2% to 87.7%) | 5.3% (4.3% to 6.0%) |
| 0.1 | 31.2% (28.6% to 33.6%) | 31.2% (28.6% to 33.6%) | 61.8% (56.8% to 65.0%) | 76.1% (73.5% to 79.1%) | 3.9% (3.0% to 5.4%) |
| 0.3 | 22.9% (20.4% to 24.9%) | 22.9% (20.4% to 24.9%) | 43.6% (40.0% to 45.0%) | 63.5% (56.3% to 68.2%) | 4.2% (2.6% to 5.6%) |

Gap in percentage points, computed seed by seed:

| Dataset | Probability of a browser switch | FPTA minus tracking script alone | FPTA minus server-set cookie without email or phone matching |
|---|---|---|---|
| OTTO | 0.0 | +44.5 (+40.1 to +48.2) | +0.7 (+0.5 to +0.9) |
| OTTO | 0.1 | +45.8 (+41.8 to +48.9) | +15.2 (+11.8 to +18.2) |
| OTTO | 0.3 | +45.2 (+42.8 to +47.8) | +22.7 (+20.9 to +24.2) |
| RetailRocket | 0.0 | +42.1 (+39.6 to +44.1) | +1.9 (+0.9 to +2.4) |
| RetailRocket | 0.1 | +45.0 (+41.7 to +47.3) | +14.3 (+11.4 to +18.3) |
| RetailRocket | 0.3 | +40.6 (+35.9 to +44.3) | +19.9 (+16.3 to +23.7) |

## Sensitivity: one assumption at a time

One assumption is set to the lowest and to the highest value of its range. All others stay at their value. Returning shoppers, 28-day window, a small part of the buyers (see the table at the top). 'Gap' is FPTA minus the tracking script alone, in percentage points of purchases connected to the first visit; mean over seeds, lowest and highest seed in brackets. The sample is small, so the levels are noisy. The changes are less noisy, because each changed run uses the same seeds and the same shoppers as the unchanged run.

**OTTO.** With every assumption at its value: FPTA connects 82.9% (75.4% to 88.1%), the tracking script alone 37.0% (28.3% to 44.3%); gap +45.8 (+40.6 to +57.4); gap between FPTA and the server-set cookie without email or phone matching -0.4 (-1.2 to +0.0); false matches FPTA 2.95% (1.64% to 4.92%), tracking script alone 0.33% (0.00% to 0.82%).

All columns after the range are changes in percentage points against the run with every assumption at its value, computed seed by seed. Where a range ends at the value itself, the change is 0. Rows are sorted by the size of the change of the gap.

| Assumption | Lowest / value / highest | Change of the gap at the lowest value | Change of the gap at the highest value | Change of the gap to the server-set cookie (lowest / highest) | Change of FPTA connected (lowest / highest) | Change of script alone connected (lowest / highest) | Change of FPTA false matches (lowest / highest) | Change of script alone false matches (lowest / highest) |
|---|---|---|---|---|---|---|---|---|
| `p_refuse_consent` | 0.05 / 0.12 / 0.8 | +3.0 (+1.2 to +4.9) | -34.8 (-43.4 to -28.3) | +0.1 / +0.8 | +6.1 / -64.5 | +3.1 / -29.8 | +0.66 / -2.30 | +0.00 / -0.33 |
| `p_adblock_blocks_first_party` | 0 / 0 / 0.5 | +0.0 (+0.0 to +0.0) | -14.4 (-22.1 to -7.4) | +0.0 / +0.2 | +0.0 / -14.4 | +0.0 / +0.0 | +0.00 / -0.66 | +0.00 / +0.00 |
| `p_checkout_domain` | 0 / 0.2 / 0.5 | -9.8 (-11.1 to -8.6) | +13.9 (+11.9 to +16.4) | -0.2 / +0.2 | +0.0 / +0.0 | +9.8 / -13.9 | +0.00 / +0.00 | +0.08 / +0.00 |
| `p_adblock` | 0.15 / 0.31 / 0.4 | -10.7 (-15.6 to -7.8) | +4.5 (+2.0 to +7.4) | +0.0 / +0.0 | +0.0 / +0.0 | +10.7 / -4.5 | +0.00 / +0.00 | +0.41 / -0.08 |
| `p_inapp_link_carry` | 0 / 0.9 / 1 | -6.8 (-9.4 to -4.5) | +0.3 (+0.0 to +0.8) | +0.2 / -0.3 | -6.8 / +0.3 | +0.0 / +0.0 | +0.00 / +0.00 | +0.00 / +0.00 |
| `safari_script_storage_days` | 1 / 7 / 7 | +4.8 (+1.6 to +6.6) | +0.0 (+0.0 to +0.0) | +0.0 / +0.0 | +0.0 / +0.0 | -4.8 / +0.0 | +0.00 / +0.00 | +0.00 / +0.00 |
| `p_shared_device` | 0 / 0.02 / 0.1 | +1.3 (+0.0 to +3.3) | -4.8 (-6.1 to -3.3) | -0.0 / +0.8 | +1.7 / -6.4 | +0.4 / -1.6 | -1.31 / +5.33 | -0.33 / +1.39 |
| `p_inapp` | 0.02 / 0.1 / 0.3 | -2.2 (-4.5 to -1.2) | +3.4 (+1.2 to +4.5) | -1.0 / +1.2 | +1.1 / -5.8 | +3.3 / -9.2 | +0.00 / +0.16 | +0.00 / +0.08 |
| `p_forwarded_link` | 0 / 0.01 / 0.05 | +0.4 (+0.0 to +1.6) | -3.2 (-6.1 to -1.6) | -0.0 / +0.2 | +0.2 / -3.2 | -0.2 / +0.0 | -0.16 / +3.20 | +0.25 / +0.00 |
| `safari_server_cookie_days` | 7 / 400 / 400 | -3.0 (-7.8 to -1.2) | +0.0 (+0.0 to +0.0) | +2.8 / +0.0 | -3.0 / +0.0 | +0.0 / +0.0 | -0.08 / +0.00 | +0.00 / +0.00 |
| `max_group_size` | 1 / 4 / 8 | +2.6 (+1.2 to +4.1) | +0.0 (+0.0 to +0.0) | +1.1 / +0.0 | +3.0 / +0.0 | +0.4 / +0.0 | -2.95 / +0.00 | -0.33 / +0.00 |
| `p_checkout_link_carry` | 0.5 / 1 / 1 | -2.5 (-2.5 to -2.5) | +0.0 (+0.0 to +0.0) | +6.0 / +0.0 | -2.5 / +0.0 | +0.0 / +0.0 | -0.08 / +0.00 | +0.00 / +0.00 |
| `p_shared_email` | 0 / 0.02 / 0.05 | +0.8 (+0.4 to +1.2) | -2.1 (-3.3 to -0.4) | +0.8 / -2.1 | +0.8 / -2.1 | +0.0 / +0.0 | -1.15 / +2.21 | +0.00 / +0.08 |
| `p_shared_phone` | 0 / 0.01 / 0.05 | +0.2 (+0.0 to +0.8) | -1.3 (-1.6 to -0.8) | +0.2 / -1.4 | +0.2 / -1.4 | +0.0 / -0.1 | -0.25 / +1.39 | +0.00 / +0.08 |
| `p_checkout_phone` | 0.39 / 0.5 / 1 | +0.0 (+0.0 to +0.0) | -1.0 (-2.9 to +0.0) | +0.0 / -1.0 | +0.0 / -1.0 | +0.0 / +0.0 | +0.00 / +0.98 | +0.00 / +0.00 |
| `p_safari` | 0.15 / 0.22 / 0.35 | -0.9 (-3.3 to +0.0) | +0.7 (+0.4 to +1.2) | +0.0 / +0.0 | +0.0 / +0.0 | +0.9 / -0.7 | +0.00 / +0.00 | +0.00 / +0.00 |
| `p_login` | 0.02 / 0.1 / 0.4 | -0.5 (-1.2 to +0.0) | +0.2 (+0.0 to +0.8) | -0.5 / +0.2 | -0.5 / +0.2 | +0.0 / +0.0 | +0.00 / +0.00 | +0.00 / +0.00 |
| `p_reassigned_phone` | 0 / 0.005 / 0.02 | +0.2 (+0.0 to +0.8) | -0.5 (-1.6 to +0.0) | +0.2 / -0.5 | +0.2 / -0.5 | +0.0 / +0.0 | -0.16 / +0.49 | +0.00 / +0.00 |
| `visit_gap_minutes` | 15 / 30 / 60 | -0.4 (-3.7 to +2.2) | -0.0 (-3.5 to +1.9) | -0.4 / -0.2 | -1.1 / +0.1 | -0.6 / +0.1 | +0.55 / -0.04 | +0.06 / +0.10 |
| `server_cookie_days` | 30 / 400 / 400 | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | +0.0 / +0.0 | +0.0 / +0.0 | +0.0 / +0.0 | +0.00 / +0.00 | +0.00 / +0.00 |
| `p_checkout_email` | 0.8 / 1 / 1 | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | +0.0 / +0.0 | +0.0 / +0.0 | +0.0 / +0.0 | -0.25 / +0.00 | +0.00 / +0.00 |
| `webhook_retries` | 0 / 3 / 8 | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | +0.0 / +0.0 | +0.0 / +0.0 | +0.0 / +0.0 | +0.00 / +0.00 | +0.00 / +0.00 |

**RetailRocket.** With every assumption at its value: FPTA connects 88.7% (83.3% to 92.3%), the tracking script alone 41.3% (20.5% to 55.1%); gap +47.4 (+28.8 to +67.3); gap between FPTA and the server-set cookie without email or phone matching +0.5 (-0.6 to +1.3); false matches FPTA 2.56% (0.00% to 3.85%), tracking script alone 0.26% (0.00% to 0.64%).

All columns after the range are changes in percentage points against the run with every assumption at its value, computed seed by seed. Where a range ends at the value itself, the change is 0. Rows are sorted by the size of the change of the gap.

| Assumption | Lowest / value / highest | Change of the gap at the lowest value | Change of the gap at the highest value | Change of the gap to the server-set cookie (lowest / highest) | Change of FPTA connected (lowest / highest) | Change of script alone connected (lowest / highest) | Change of FPTA false matches (lowest / highest) | Change of script alone false matches (lowest / highest) |
|---|---|---|---|---|---|---|---|---|
| `p_refuse_consent` | 0.05 / 0.12 / 0.8 | +1.3 (-0.0 to +3.2) | -38.1 (-58.3 to -19.9) | +0.0 / +0.1 | +2.8 / -67.8 | +1.5 / -29.7 | +0.13 / -2.44 | +0.00 / -0.26 |
| `p_inapp_link_carry` | 0 / 0.9 / 1 | -17.8 (-42.9 to -1.3) | +0.0 (+0.0 to +0.0) | -0.6 / +0.0 | -17.8 / +0.0 | +0.0 / +0.0 | +0.00 / +0.00 | +0.00 / +0.00 |
| `p_checkout_domain` | 0 / 0.2 / 0.5 | -11.2 (-15.4 to -4.5) | +15.0 (+9.0 to +21.2) | -0.1 / -0.0 | +0.0 / -0.1 | +11.2 / -15.1 | +0.00 / +0.00 | +0.00 / +0.00 |
| `p_adblock` | 0.15 / 0.31 / 0.4 | -5.8 (-9.6 to -3.2) | +8.8 (+3.2 to +26.9) | +0.0 / +0.0 | +0.0 / +0.0 | +5.8 / -8.8 | +0.00 / +0.00 | +0.13 / +0.00 |
| `p_adblock_blocks_first_party` | 0 / 0 / 0.5 | +0.0 (+0.0 to +0.0) | -7.4 (-10.3 to -3.8) | +0.0 / -0.5 | +0.0 / -7.4 | +0.0 / +0.0 | +0.00 / -0.77 | +0.00 / +0.00 |
| `p_inapp` | 0.02 / 0.1 / 0.3 | -6.5 (-26.9 to +1.9) | +6.7 (-0.6 to +28.2) | -1.4 / +1.2 | +2.1 / -5.4 | +8.6 / -12.1 | -0.26 / +0.00 | -0.13 / +0.00 |
| `safari_script_storage_days` | 1 / 7 / 7 | +6.4 (+0.6 to +25.6) | +0.0 (+0.0 to +0.0) | +0.0 / +0.0 | +0.0 / +0.0 | -6.4 / +0.0 | +0.00 / +0.00 | +0.00 / +0.00 |
| `p_forwarded_link` | 0 / 0.01 / 0.05 | +0.3 (+0.0 to +1.3) | -2.6 (-6.4 to -0.6) | +0.0 / +0.1 | +0.3 / -2.6 | +0.0 / +0.0 | -0.26 / +2.56 | +0.00 / +0.00 |
| `p_shared_device` | 0 / 0.02 / 0.1 | +0.6 (+0.0 to +2.6) | -2.4 (-3.8 to -0.0) | +0.0 / -0.1 | +0.8 / -3.7 | +0.1 / -1.3 | -0.77 / +3.85 | -0.26 / +1.80 |
| `safari_server_cookie_days` | 7 / 400 / 400 | -2.2 (-3.8 to -1.3) | +0.0 (+0.0 to +0.0) | +1.5 / +0.0 | -2.2 / +0.0 | +0.0 / +0.0 | +0.00 / +0.00 | +0.00 / +0.00 |
| `p_checkout_link_carry` | 0.5 / 1 / 1 | -2.2 (-3.2 to -1.3) | +0.0 (+0.0 to +0.0) | +2.9 / +0.0 | -2.2 / +0.0 | +0.0 / +0.0 | +0.00 / +0.00 | +0.00 / +0.00 |
| `max_group_size` | 1 / 4 / 8 | +2.2 (+0.0 to +3.8) | +0.0 (+0.0 to +0.0) | +1.2 / +0.0 | +2.3 / +0.0 | +0.1 / +0.0 | -2.56 / +0.00 | -0.26 / +0.00 |
| `visit_gap_minutes` | 15 / 30 / 60 | -1.4 (-3.3 to +4.5) | +1.2 (-4.6 to +5.4) | +0.2 / +0.0 | -1.6 / -0.0 | -0.2 / -1.3 | +0.19 / +0.09 | +0.27 / +0.02 |
| `p_safari` | 0.15 / 0.22 / 0.35 | -1.2 (-2.6 to +0.0) | +0.5 (+0.0 to +1.3) | +0.0 / +0.0 | +0.0 / +0.0 | +1.2 / -0.5 | +0.00 / +0.00 | +0.00 / +0.00 |
| `p_shared_email` | 0 / 0.02 / 0.05 | +0.9 (+0.0 to +1.9) | -1.2 (-3.8 to +0.0) | +0.9 / -1.2 | +0.9 / -1.2 | +0.0 / +0.0 | -1.15 / +1.41 | +0.00 / +0.00 |
| `p_login` | 0.02 / 0.1 / 0.4 | -0.6 (-1.3 to +0.6) | +1.0 (+0.0 to +2.6) | -0.6 / +1.0 | -0.6 / +1.0 | +0.0 / +0.0 | -0.13 / +0.00 | +0.00 / +0.00 |
| `p_shared_phone` | 0 / 0.01 / 0.05 | +0.1 (+0.0 to +0.6) | -0.6 (-1.3 to +0.0) | +0.1 / -0.6 | +0.1 / -0.6 | +0.0 / +0.0 | -0.13 / +0.64 | +0.00 / -0.13 |
| `p_checkout_email` | 0.8 / 1 / 1 | -0.4 (-1.3 to +0.6) | +0.0 (+0.0 to +0.0) | -0.4 / +0.0 | -0.4 / +0.0 | +0.0 / +0.0 | -0.13 / +0.00 | +0.00 / +0.00 |
| `p_reassigned_phone` | 0 / 0.005 / 0.02 | +0.1 (+0.0 to +0.6) | -0.4 (-1.3 to +0.0) | +0.1 / -0.4 | +0.1 / -0.4 | +0.0 / +0.0 | -0.13 / +0.39 | +0.00 / +0.00 |
| `p_checkout_phone` | 0.39 / 0.5 / 1 | +0.1 (+0.0 to +0.6) | -0.1 (-0.6 to +0.0) | +0.1 / -0.1 | +0.1 / -0.1 | +0.0 / +0.0 | -0.13 / +0.13 | +0.00 / +0.00 |
| `server_cookie_days` | 30 / 400 / 400 | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | -0.3 / +0.0 | +0.0 / +0.0 | +0.0 / +0.0 | +0.00 / +0.00 | +0.00 / +0.00 |
| `webhook_retries` | 0 / 3 / 8 | +0.0 (+0.0 to +0.0) | +0.0 (+0.0 to +0.0) | +0.0 / +0.0 | +0.0 / +0.0 | +0.0 / +0.0 | +0.00 / +0.00 | +0.00 / +0.00 |

## Sensitivity: all assumptions at once

200 random draws. In each draw every assumption that has a range gets a value drawn uniformly from its range. The draws use the seeds in turn. Returning shoppers, 28-day window. For each outcome we fit a linear regression on the standardised assumptions. The standardised regression coefficient says how many standard deviations the outcome moves when the assumption moves by one standard deviation. R² says how much of the variation the linear fit explains. Spearman is the rank correlation between the assumption and the outcome.

Spread of the outcomes over the draws (gaps in percentage points, false matches as a share of purchases):

| Dataset | Outcome | Median | 5th percentile | 95th percentile | Lowest | Highest | Draws above zero |
|---|---|---|---|---|---|---|---|
| OTTO | fpta minus script alone | +19.6 | +6.0 | +40.4 | +2.3 | +52.2 | 100% |
| OTTO | fpta minus script plus orders | +19.6 | +6.0 | +40.4 | +2.3 | +52.2 | 100% |
| OTTO | fpta minus server cookie | +1.7 | -1.6 | +7.3 | -6.2 | +11.5 | 78% |
| OTTO | fpta minus fpta without retroactive | +36.3 | +15.2 | +69.2 | +10.6 | +79.6 | 100% |
| OTTO | false match pixel | 0.40% | 0.00% | 2.47% | 0.00% | 4.54% | 53% |
| OTTO | false match server cookie | 1.20% | 0.00% | 7.41% | 0.00% | 12.55% | 69% |
| OTTO | false match fpta | 2.68% | 0.00% | 10.72% | 0.00% | 17.16% | 82% |
| RetailRocket | fpta minus script alone | +19.4 | +5.5 | +55.6 | +3.8 | +65.5 | 100% |
| RetailRocket | fpta minus script plus orders | +19.4 | +5.5 | +55.6 | +3.8 | +65.5 | 100% |
| RetailRocket | fpta minus server cookie | +1.4 | -0.7 | +6.3 | -3.5 | +10.1 | 76% |
| RetailRocket | fpta minus fpta without retroactive | +38.9 | +10.2 | +75.0 | +4.8 | +81.8 | 100% |
| RetailRocket | false match pixel | 0.00% | 0.00% | 2.03% | 0.00% | 4.29% | 27% |
| RetailRocket | false match server cookie | 0.64% | 0.00% | 4.05% | 0.00% | 6.99% | 56% |
| RetailRocket | false match fpta | 1.36% | 0.00% | 6.42% | 0.00% | 9.03% | 70% |

**Which assumptions decide the gap between FPTA and the tracking script alone** (six largest standardised regression coefficients per dataset)

| Dataset | Assumption | Standardised regression coefficient | Spearman | R² of the fit |
|---|---|---|---|---|
| OTTO | `p_refuse_consent` | -0.79 | -0.75 | 0.81 |
| OTTO | `p_checkout_domain` | +0.32 | +0.44 | 0.81 |
| OTTO | `p_inapp_link_carry` | +0.23 | +0.13 | 0.81 |
| OTTO | `p_adblock_blocks_first_party` | -0.17 | -0.09 | 0.81 |
| OTTO | `safari_script_storage_days` | -0.12 | -0.04 | 0.81 |
| OTTO | `max_group_size` | -0.11 | -0.00 | 0.81 |
| RetailRocket | `p_refuse_consent` | -0.41 | -0.49 | 0.35 |
| RetailRocket | `p_checkout_domain` | +0.28 | +0.33 | 0.35 |
| RetailRocket | `p_inapp_link_carry` | +0.17 | +0.13 | 0.35 |
| RetailRocket | `safari_script_storage_days` | -0.15 | -0.10 | 0.35 |
| RetailRocket | `p_shared_email` | -0.13 | -0.01 | 0.35 |
| RetailRocket | `p_shared_phone` | +0.11 | +0.08 | 0.35 |

**Which assumptions decide the gap between FPTA and the server-set cookie without email or phone matching** (six largest standardised regression coefficients per dataset)

| Dataset | Assumption | Standardised regression coefficient | Spearman | R² of the fit |
|---|---|---|---|---|
| OTTO | `p_checkout_link_carry` | -0.48 | -0.49 | 0.61 |
| OTTO | `p_checkout_domain` | +0.39 | +0.47 | 0.61 |
| OTTO | `p_refuse_consent` | -0.26 | -0.30 | 0.61 |
| OTTO | `p_checkout_phone` | -0.18 | -0.12 | 0.61 |
| OTTO | `p_login` | +0.16 | +0.21 | 0.61 |
| OTTO | `webhook_retries` | +0.09 | +0.11 | 0.61 |
| RetailRocket | `p_checkout_link_carry` | -0.32 | -0.33 | 0.40 |
| RetailRocket | `p_refuse_consent` | -0.27 | -0.21 | 0.40 |
| RetailRocket | `p_checkout_domain` | +0.24 | +0.33 | 0.40 |
| RetailRocket | `p_login` | +0.21 | +0.23 | 0.40 |
| RetailRocket | `p_inapp` | +0.17 | +0.13 | 0.40 |
| RetailRocket | `p_reassigned_phone` | -0.14 | -0.17 | 0.40 |

**Which assumptions decide the false matches of FPTA** (six largest standardised regression coefficients per dataset)

| Dataset | Assumption | Standardised regression coefficient | Spearman | R² of the fit |
|---|---|---|---|---|
| OTTO | `p_refuse_consent` | -0.50 | -0.56 | 0.59 |
| OTTO | `p_shared_device` | +0.32 | +0.32 | 0.59 |
| OTTO | `max_group_size` | +0.23 | +0.40 | 0.59 |
| OTTO | `p_shared_email` | +0.18 | +0.24 | 0.59 |
| OTTO | `safari_server_cookie_days` | -0.08 | -0.07 | 0.59 |
| OTTO | `p_checkout_phone` | +0.08 | +0.10 | 0.59 |
| RetailRocket | `p_refuse_consent` | -0.46 | -0.58 | 0.55 |
| RetailRocket | `p_shared_device` | +0.28 | +0.35 | 0.55 |
| RetailRocket | `max_group_size` | +0.28 | +0.39 | 0.55 |
| RetailRocket | `p_shared_email` | +0.12 | +0.19 | 0.55 |
| RetailRocket | `p_checkout_domain` | +0.10 | +0.15 | 0.55 |
| RetailRocket | `p_forwarded_link` | +0.08 | +0.18 | 0.55 |

## Assumed values used in this run

Read from `../assumptions.json` when the run started. Long source texts are cut here; `run_info.json` has them in full.

| Assumption | Value | Range | Source |
|---|---|---|---|
| `visit_gap_minutes` | 30 | 15 to 60 | Google Analytics Help, 'Configure your Google tag settings', session timeout section (Google, page checked 2026): "The default timeout is 30 minutes but can ... |
| `p_safari` | 0.22 | 0.15 to 0.35 | StatCounter Global Stats, browser market share, Germany, all devices, August 2022 (the month of the OTTO data): Safari 22.35%. Germany 2025 monthly values: 1... |
| `safari_script_storage_days` | 7 | 1 to 7 | WebKit, 'Tracking Prevention in WebKit' (webkit.org, page checked 2026): "ITP deletes all cookies created in JavaScript and all other script-writeable storag... |
| `server_cookie_days` | 400 | 30 to 400 | Chrome for Developers, 'Cookie Expires and Max-Age attributes now have upper limit' (2022): "As of Chrome release M104 (August 2022) cookies can no longer se... |
| `safari_server_cookie_days` | 400 | 7 to 400 | WebKit, 'Tracking Prevention in WebKit' (checked 2026): "ITP detects third-party CNAME cloaking and third-party IP address cloaking requests and caps the exp... |
| `p_refuse_consent` | 0.12 | 0.05 to 0.8 | Utz, Degeling, Fahl, Schaub, Holz, '(Un)informed Consent: Studying GDPR Consent Notices in the Field', ACM CCS 2019 (field study on a German website, over 80... |
| `p_adblock` | 0.31 | 0.15 to 0.4 | eyeo, 'Ad-blocking report 2026' (2026), '2025 ad-blocking rate reference table', measured by Blockthrough from site traffic with bait URLs on the first day o... |
| `p_adblock_blocks_first_party` | 0 | 0 to 0.5 | Assumed. no published source found; tested over the range. A value of 0 is the most favourable value for the first-party tracking setups, so results should b... |
| `p_inapp` | 0.1 | 0.02 to 0.3 | Assumed. no published source found; tested over the range. The UK Competition and Markets Authority, 'Mobile browsers and cloud gaming market investigation, ... |
| `p_inapp_link_carry` | 0.9 | 0 to 1 | Assumed. no published source found; tested over the range. This depends on how the shop builds its links, so the full range is tested. |
| `p_login` | 0.1 | 0.02 to 0.4 | Assumed. no published source found; tested over the range. We found no public measurement of the share of shop visits with a login. |
| `p_checkout_domain` | 0.2 | 0 to 0.5 | Assumed. no published source found; tested over the range. |
| `p_checkout_link_carry` | 1 | 0.5 to 1 | Assumed. no published source found; tested over the range. This depends on how the shop is set up. |
| `p_checkout_email` | 1 | 0.8 to 1 | Assumed. no published source found; tested over the range. Shops normally need an email address to send the order confirmation; the range allows for checkout... |
| `p_checkout_phone` | 0.5 | 0.39 to 1 | Baymard Institute, 'Explain Why You Require a Phone Number' (2020, updated 29 July 2025): "39% of sites in our ecommerce UX benchmark require users to provid... |
| `webhook_retries` | 3 | 0 to 8 | Shopify developer documentation, 'Deliver webhooks through HTTPS' (checked 2026): "If Shopify receives no response or an error, it retries 8 times over the n... |
| `max_group_size` | 4 | 1 to 8 | Assumed. no published source found; tested over the range. This is a limit of the simulation, not a measured value. |
| `p_shared_device` | 0.02 | 0 to 0.1 | Assumed. no published source found; tested over the range. We found surveys of household device ownership but no measured rate of one shop's visitors sharing... |
| `p_shared_email` | 0.02 | 0 to 0.05 | Assumed. no published source found; tested over the range. |
| `p_shared_phone` | 0.01 | 0 to 0.05 | Assumed. no published source found; tested over the range. |
| `p_reassigned_phone` | 0.005 | 0 to 0.02 | Assumed value. Context: US Federal Communications Commission, Second Report and Order FCC 18-177 (13 December 2018): "Approximately 35 million numbers are di... |
| `p_forwarded_link` | 0.01 | 0 to 0.05 | Assumed. no published source found; tested over the range. |
