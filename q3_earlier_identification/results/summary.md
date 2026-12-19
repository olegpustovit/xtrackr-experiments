# Question 3: results

All numbers come from a simulation on recorded sessions. Behaviour, timing and orders are real;
browsers, cookies, cookie loss, emails, links and shared devices are added by rule (see README.md).
Each number is the mean over 5 seeds, with [min–max] over seeds.
All shares are of purchases that have an earlier visit in the 28 days before the purchase.
'Connected' = connected to the right shopper's first visit. 'False match' = connected to another person's first visit.
'Missed' = missed match of a shopper who consented (no earlier visit linked, or only a later visit of the same shopper).
'Refused' = the shopper refused consent; no tracking setup may connect these, by design.
Connected + false match + missed + refused = 100%. 'Mixed' = the linked history contains any event of another person.
'Reached' = share of today's missed matches that the change removes.

## Headline

Connected % and false match % (mean [min–max] over seeds) for the main tracking setups.

| Dataset | Assumption set | Tracking setup | Connected % | False match % | Missed % |
|---|---|---|---|---|---|
| OTTO | default assumptions | FPTA today (permanent ID in link, email at checkout) | 82.4 [81.6–83.0] | 2.72 [2.44–3.07] | 2.7 [2.2–3.4] |
| OTTO | default assumptions | Ask at add to cart, 30% accept | 82.5 [81.6–83.0] | 2.78 [2.52–3.09] | 2.5 [2.1–3.0] |
| OTTO | default assumptions | Ask at add to cart or second visit, 30% accept | 82.4 [81.6–83.0] | 2.95 [2.72–3.29] | 2.5 [2.1–3.0] |
| OTTO | default assumptions | Ask at add to cart or second visit, 100% accept | 82.2 [81.6–82.9] | 3.29 [3.13–3.56] | 2.3 [2.0–2.9] |
| OTTO | default assumptions | Ask on first page of every browser, 100% (ceiling) | 84.2 [83.8–84.7] | 3.64 [3.25–4.29] | 0.0 [0.0–0.1] |
| OTTO | default assumptions | No link at browser switch | 72.0 [71.4–72.6] | 2.12 [1.56–2.58] | 13.7 [13.2–14.7] |
| OTTO | default assumptions | One-time token at browser switch | 82.9 [82.1–83.5] | 2.23 [1.91–2.64] | 2.7 [2.2–3.4] |
| OTTO | default assumptions | One-time token, every switch carries it (best case) | 83.6 [82.6–84.2] | 2.22 [1.91–2.64] | 2.0 [1.5–2.5] |
| OTTO | cookie-loss assumptions | FPTA today (permanent ID in link, email at checkout) | 75.6 [74.7–76.1] | 2.44 [2.19–2.72] | 9.8 [9.4–10.1] |
| OTTO | cookie-loss assumptions | Ask at add to cart, 30% accept | 76.5 [75.6–76.9] | 2.48 [2.28–2.74] | 8.8 [8.5–9.2] |
| OTTO | cookie-loss assumptions | Ask at add to cart or second visit, 30% accept | 77.2 [76.3–77.8] | 2.65 [2.46–2.91] | 8.0 [7.8–8.4] |
| OTTO | cookie-loss assumptions | Ask at add to cart or second visit, 100% accept | 80.0 [79.6–80.7] | 2.95 [2.72–3.25] | 4.9 [4.5–5.5] |
| OTTO | cookie-loss assumptions | Ask on first page of every browser, 100% (ceiling) | 84.3 [84.0–84.8] | 3.40 [3.07–4.00] | 0.1 [0.0–0.2] |
| OTTO | cookie-loss assumptions | No link at browser switch | 65.3 [64.3–65.8] | 1.87 [1.20–2.30] | 20.6 [20.3–21.1] |
| OTTO | cookie-loss assumptions | One-time token at browser switch | 76.0 [75.2–76.5] | 2.04 [1.81–2.34] | 9.8 [9.4–10.1] |
| OTTO | cookie-loss assumptions | One-time token, every switch carries it (best case) | 76.7 [75.7–77.3] | 2.03 [1.81–2.34] | 9.1 [8.7–9.6] |
| RetailRocket | default assumptions | FPTA today (permanent ID in link, email at checkout) | 84.6 [84.1–85.1] | 0.68 [0.53–0.85] | 2.2 [2.1–2.3] |
| RetailRocket | default assumptions | Ask at add to cart, 30% accept | 84.7 [84.2–85.2] | 0.68 [0.53–0.85] | 2.1 [2.0–2.3] |
| RetailRocket | default assumptions | Ask at add to cart or second visit, 30% accept | 84.7 [84.2–85.2] | 0.69 [0.54–0.86] | 2.1 [2.0–2.2] |
| RetailRocket | default assumptions | Ask at add to cart or second visit, 100% accept | 84.9 [84.3–85.4] | 0.74 [0.55–0.92] | 1.9 [1.8–2.0] |
| RetailRocket | default assumptions | Ask on first page of every browser, 100% (ceiling) | 86.3 [85.6–87.0] | 1.18 [1.01–1.39] | 0.0 [0.0–0.0] |
| RetailRocket | default assumptions | No link at browser switch | 69.7 [69.1–70.7] | 0.48 [0.38–0.63] | 17.3 [16.8–17.8] |
| RetailRocket | default assumptions | One-time token at browser switch | 84.7 [84.3–85.1] | 0.55 [0.43–0.72] | 2.2 [2.1–2.3] |
| RetailRocket | default assumptions | One-time token, every switch carries it (best case) | 85.4 [85.0–85.9] | 0.55 [0.43–0.72] | 1.5 [1.4–1.6] |
| RetailRocket | cookie-loss assumptions | FPTA today (permanent ID in link, email at checkout) | 78.4 [78.0–78.7] | 0.49 [0.36–0.62] | 8.6 [8.1–9.1] |
| RetailRocket | cookie-loss assumptions | Ask at add to cart, 30% accept | 79.1 [78.6–79.4] | 0.49 [0.37–0.63] | 7.9 [7.4–8.4] |
| RetailRocket | cookie-loss assumptions | Ask at add to cart or second visit, 30% accept | 79.7 [79.2–79.9] | 0.51 [0.39–0.63] | 7.3 [6.9–7.8] |
| RetailRocket | cookie-loss assumptions | Ask at add to cart or second visit, 100% accept | 82.0 [81.5–82.4] | 0.56 [0.41–0.68] | 4.9 [4.6–5.3] |
| RetailRocket | cookie-loss assumptions | Ask on first page of every browser, 100% (ceiling) | 86.4 [85.8–87.1] | 1.00 [0.86–1.18] | 0.0 [0.0–0.1] |
| RetailRocket | cookie-loss assumptions | No link at browser switch | 64.1 [63.8–64.8] | 0.34 [0.25–0.45] | 23.0 [22.6–23.3] |
| RetailRocket | cookie-loss assumptions | One-time token at browser switch | 78.5 [78.1–78.8] | 0.38 [0.27–0.52] | 8.6 [8.1–9.1] |
| RetailRocket | cookie-loss assumptions | One-time token, every switch carries it (best case) | 79.2 [78.8–79.5] | 0.38 [0.27–0.52] | 7.9 [7.4–8.4] |

## OTTO

Shoppers used: 25,774. Groups with an order: 3,175. Purchases with an earlier visit (mean per seed): 4,922.

### OTTO, default assumptions

| Tracking setup | Connected % | False match % | Missed % | Refused % | Mixed % | Reached % of today's missed |
|---|---|---|---|---|---|---|
| FPTA today (permanent ID in link, email at checkout) | 82.4 [81.6–83.0] | 2.72 [2.44–3.07] | 2.7 [2.2–3.4] | 12.2 [11.6–12.9] | 5.46 [5.24–5.73] | 0.0 [0.0–0.0] |
| No link at browser switch | 72.0 [71.4–72.6] | 2.12 [1.56–2.58] | 13.7 [13.2–14.7] | 12.2 [11.6–12.9] | 4.02 [3.58–4.29] | worse: more missed |
| One-time token at browser switch | 82.9 [82.1–83.5] | 2.23 [1.91–2.64] | 2.7 [2.2–3.4] | 12.2 [11.6–12.9] | 4.40 [4.14–4.59] | 0.0 [0.0–0.0] |
| One-time token, every switch carries it (best case) | 83.6 [82.6–84.2] | 2.22 [1.91–2.64] | 2.0 [1.5–2.5] | 12.2 [11.6–12.9] | 4.40 [4.14–4.59] | 25.4 [16.4–30.3] |
| Ask at add to cart, 10% accept | 82.5 [81.6–83.0] | 2.74 [2.48–3.07] | 2.6 [2.2–3.0] | 12.2 [11.6–12.9] | 5.48 [5.26–5.75] | 2.6 [0.0–10.9] |
| Ask at add to cart, 30% accept | 82.5 [81.6–83.0] | 2.78 [2.52–3.09] | 2.5 [2.1–3.0] | 12.2 [11.6–12.9] | 5.57 [5.38–5.81] | 5.7 [1.4–10.9] |
| Ask at add to cart, 50% accept | 82.5 [81.8–83.0] | 2.80 [2.58–3.09] | 2.5 [2.1–3.0] | 12.2 [11.6–12.9] | 5.62 [5.40–5.87] | 7.6 [4.4–10.9] |
| Ask at add to cart, 100% accept | 82.6 [82.0–83.1] | 2.89 [2.66–3.13] | 2.4 [2.1–2.9] | 12.2 [11.6–12.9] | 5.77 [5.53–5.99] | 11.9 [7.3–16.4] |
| Ask on second visit, 10% accept | 82.3 [81.6–83.0] | 2.80 [2.60–3.11] | 2.7 [2.2–3.4] | 12.2 [11.6–12.9] | 5.60 [5.26–5.85] | 0.6 [0.0–2.8] |
| Ask on second visit, 30% accept | 82.3 [81.6–83.0] | 2.91 [2.68–3.27] | 2.7 [2.2–3.4] | 12.2 [11.6–12.9] | 5.80 [5.38–6.07] | 1.6 [0.0–2.8] |
| Ask on second visit, 50% accept | 82.2 [81.4–82.9] | 2.99 [2.76–3.35] | 2.6 [2.1–3.2] | 12.2 [11.6–12.9] | 6.01 [5.65–6.24] | 2.7 [0.8–3.7] |
| Ask on second visit, 100% accept | 82.0 [81.2–82.9] | 3.24 [3.09–3.54] | 2.6 [2.0–3.2] | 12.2 [11.6–12.9] | 6.46 [6.22–6.77] | 5.0 [1.5–9.2] |
| Ask at add to cart or second visit, 10% accept | 82.4 [81.6–83.0] | 2.82 [2.60–3.11] | 2.6 [2.2–3.0] | 12.2 [11.6–12.9] | 5.62 [5.28–5.87] | 3.2 [0.7–10.9] |
| Ask at add to cart or second visit, 30% accept | 82.4 [81.6–83.0] | 2.95 [2.72–3.29] | 2.5 [2.1–3.0] | 12.2 [11.6–12.9] | 5.90 [5.55–6.12] | 6.8 [3.4–10.9] |
| Ask at add to cart or second visit, 50% accept | 82.3 [81.6–82.9] | 3.06 [2.89–3.37] | 2.4 [2.1–2.9] | 12.2 [11.6–12.9] | 6.13 [5.77–6.32] | 9.5 [5.5–13.9] |
| Ask at add to cart or second visit, 100% accept | 82.2 [81.6–82.9] | 3.29 [3.13–3.56] | 2.3 [2.0–2.9] | 12.2 [11.6–12.9] | 6.57 [6.32–6.99] | 13.0 [9.6–17.8] |
| Ask on first page of every browser, 30% | 83.1 [82.1–83.7] | 2.95 [2.48–3.56] | 1.8 [1.3–2.3] | 12.2 [11.6–12.9] | 6.03 [5.79–6.36] | 33.5 [23.3–43.0] |
| Ask on first page of every browser, 100% (ceiling) | 84.2 [83.8–84.7] | 3.64 [3.25–4.29] | 0.0 [0.0–0.1] | 12.2 [11.6–12.9] | 7.25 [6.83–7.66] | 99.0 [96.3–100.0] |
| Ask on first page 100% + token on every switch | 84.7 [84.4–85.1] | 3.15 [2.70–3.86] | 0.0 [0.0–0.0] | 12.2 [11.6–12.9] | 6.20 [5.93–6.68] | 99.6 [99.1–100.0] |
| One-time token, 0% of forwarded tokens still accepted | 82.9 [82.2–83.5] | 2.18 [1.87–2.60] | 2.7 [2.2–3.4] | 12.2 [11.6–12.9] | 4.28 [3.98–4.49] | 0.0 [0.0–0.0] |
| One-time token, 5% of forwarded tokens still accepted | 82.9 [82.2–83.5] | 2.21 [1.87–2.62] | 2.7 [2.2–3.4] | 12.2 [11.6–12.9] | 4.34 [4.02–4.57] | 0.0 [0.0–0.0] |
| One-time token, 20% of forwarded tokens still accepted | 82.8 [82.0–83.4] | 2.34 [2.17–2.66] | 2.7 [2.2–3.4] | 12.2 [11.6–12.9] | 4.63 [4.45–4.79] | 0.0 [0.0–0.0] |
| One-time token, 50% of forwarded tokens still accepted | 82.7 [82.0–83.2] | 2.45 [2.21–2.76] | 2.7 [2.2–3.4] | 12.2 [11.6–12.9] | 4.91 [4.67–5.16] | 0.0 [0.0–0.0] |
| One-time token, 100% of forwarded tokens still accepted | 82.4 [81.6–83.0] | 2.72 [2.44–3.07] | 2.7 [2.2–3.4] | 12.2 [11.6–12.9] | 5.46 [5.24–5.73] | 0.0 [0.0–0.0] |

Remaining missed matches: share that are first-time buyers never identified before the purchase, and share whose first visit sits in a browser that was never identified.

| Tracking setup | Missed % of purchases | First-time buyer, never identified before buying (% of missed) | First visit in a never-identified browser (% of missed) |
|---|---|---|---|
| FPTA today (permanent ID in link, email at checkout) | 2.7 [2.2–3.4] | 46.4 [42.4–50.0] | 99.2 [97.2–100.0] |
| Ask at add to cart, 100% accept | 2.4 [2.1–2.9] | 3.8 [3.0–4.9] | 99.4 [97.0–100.0] |
| Ask at add to cart or second visit, 100% accept | 2.3 [2.0–2.9] | 2.2 [0.8–3.9] | 100.0 [100.0–100.0] |
| One-time token, every switch carries it (best case) | 2.0 [1.5–2.5] | 44.0 [37.1–50.0] | 99.7 [99.2–100.0] |
| Ask on first page of every browser, 100% (ceiling) | 0.0 [0.0–0.1] | too few missed matches | too few missed matches |
| Ask on first page 100% + token on every switch | 0.0 [0.0–0.0] | too few missed matches | too few missed matches |

### OTTO, cookie-loss assumptions

| Tracking setup | Connected % | False match % | Missed % | Refused % | Mixed % | Reached % of today's missed |
|---|---|---|---|---|---|---|
| FPTA today (permanent ID in link, email at checkout) | 75.6 [74.7–76.1] | 2.44 [2.19–2.72] | 9.8 [9.4–10.1] | 12.2 [11.6–12.9] | 4.77 [4.69–4.86] | 0.0 [0.0–0.0] |
| No link at browser switch | 65.3 [64.3–65.8] | 1.87 [1.20–2.30] | 20.6 [20.3–21.1] | 12.2 [11.6–12.9] | 3.51 [3.29–3.78] | worse: more missed |
| One-time token at browser switch | 76.0 [75.2–76.5] | 2.04 [1.81–2.34] | 9.8 [9.4–10.1] | 12.2 [11.6–12.9] | 3.86 [3.82–3.88] | 0.0 [0.0–0.0] |
| One-time token, every switch carries it (best case) | 76.7 [75.7–77.3] | 2.03 [1.81–2.34] | 9.1 [8.7–9.6] | 12.2 [11.6–12.9] | 3.86 [3.82–3.88] | 6.5 [4.4–8.4] |
| Ask at add to cart, 10% accept | 76.0 [75.1–76.6] | 2.45 [2.23–2.72] | 9.4 [9.0–9.8] | 12.2 [11.6–12.9] | 4.79 [4.71–4.90] | 3.7 [3.0–5.3] |
| Ask at add to cart, 30% accept | 76.5 [75.6–76.9] | 2.48 [2.28–2.74] | 8.8 [8.5–9.2] | 12.2 [11.6–12.9] | 4.88 [4.79–5.00] | 9.5 [8.6–11.2] |
| Ask at add to cart, 50% accept | 77.1 [76.2–77.5] | 2.49 [2.32–2.74] | 8.2 [7.8–8.7] | 12.2 [11.6–12.9] | 4.94 [4.82–5.12] | 15.8 [12.5–18.4] |
| Ask at add to cart, 100% accept | 78.7 [78.3–79.0] | 2.56 [2.34–2.78] | 6.6 [6.0–7.4] | 12.2 [11.6–12.9] | 5.09 [4.96–5.42] | 32.4 [24.8–36.2] |
| Ask on second visit, 10% accept | 75.8 [75.0–76.2] | 2.52 [2.36–2.74] | 9.5 [9.2–9.8] | 12.2 [11.6–12.9] | 4.92 [4.73–5.10] | 2.8 [1.5–5.0] |
| Ask on second visit, 30% accept | 76.4 [75.7–77.1] | 2.61 [2.44–2.89] | 8.8 [8.6–9.0] | 12.2 [11.6–12.9] | 5.13 [4.88–5.32] | 9.9 [7.6–12.4] |
| Ask on second visit, 50% accept | 77.1 [76.3–77.9] | 2.67 [2.50–2.99] | 8.1 [7.9–8.3] | 12.2 [11.6–12.9] | 5.29 [5.10–5.40] | 17.2 [13.5–20.1] |
| Ask on second visit, 100% accept | 78.6 [78.0–79.4] | 2.93 [2.74–3.23] | 6.3 [5.7–6.7] | 12.2 [11.6–12.9] | 5.73 [5.44–5.99] | 34.9 [30.8–41.7] |
| Ask at add to cart or second visit, 10% accept | 76.2 [75.3–76.7] | 2.53 [2.36–2.74] | 9.1 [8.9–9.5] | 12.2 [11.6–12.9] | 4.95 [4.75–5.14] | 6.4 [5.1–8.3] |
| Ask at add to cart or second visit, 30% accept | 77.2 [76.3–77.8] | 2.65 [2.46–2.91] | 8.0 [7.8–8.4] | 12.2 [11.6–12.9] | 5.23 [5.04–5.40] | 18.2 [16.3–20.2] |
| Ask at add to cart or second visit, 50% accept | 78.2 [77.3–78.8] | 2.70 [2.52–3.01] | 6.9 [6.6–7.3] | 12.2 [11.6–12.9] | 5.41 [5.20–5.55] | 29.2 [27.4–32.9] |
| Ask at add to cart or second visit, 100% accept | 80.0 [79.6–80.7] | 2.95 [2.72–3.25] | 4.9 [4.5–5.5] | 12.2 [11.6–12.9] | 5.85 [5.57–6.30] | 49.9 [44.1–54.5] |
| Ask on first page of every browser, 30% | 78.8 [77.6–79.7] | 2.69 [2.30–3.25] | 6.4 [5.9–7.0] | 12.2 [11.6–12.9] | 5.44 [5.32–5.59] | 34.7 [30.3–38.8] |
| Ask on first page of every browser, 100% (ceiling) | 84.3 [84.0–84.8] | 3.40 [3.07–4.00] | 0.1 [0.0–0.2] | 12.2 [11.6–12.9] | 6.73 [6.50–7.07] | 99.1 [97.7–99.6] |
| Ask on first page 100% + token on every switch | 84.8 [84.5–85.3] | 2.99 [2.58–3.62] | 0.1 [0.0–0.1] | 12.2 [11.6–12.9] | 5.82 [5.57–6.14] | 99.5 [98.6–100.0] |
| One-time token, 0% of forwarded tokens still accepted | 76.1 [75.3–76.5] | 2.00 [1.75–2.32] | 9.8 [9.4–10.1] | 12.2 [11.6–12.9] | 3.75 [3.60–3.86] | 0.0 [0.0–0.0] |
| One-time token, 5% of forwarded tokens still accepted | 76.1 [75.3–76.5] | 2.02 [1.79–2.32] | 9.8 [9.4–10.1] | 12.2 [11.6–12.9] | 3.80 [3.74–3.86] | 0.0 [0.0–0.0] |
| One-time token, 20% of forwarded tokens still accepted | 75.9 [75.1–76.5] | 2.14 [1.95–2.36] | 9.8 [9.4–10.1] | 12.2 [11.6–12.9] | 4.07 [3.92–4.45] | 0.0 [0.0–0.0] |
| One-time token, 50% of forwarded tokens still accepted | 75.9 [75.1–76.4] | 2.22 [1.99–2.46] | 9.8 [9.4–10.1] | 12.2 [11.6–12.9] | 4.30 [4.14–4.63] | 0.0 [0.0–0.0] |
| One-time token, 100% of forwarded tokens still accepted | 75.6 [74.7–76.1] | 2.44 [2.19–2.72] | 9.8 [9.4–10.1] | 12.2 [11.6–12.9] | 4.77 [4.69–4.86] | 0.0 [0.0–0.0] |

Remaining missed matches: share that are first-time buyers never identified before the purchase, and share whose first visit sits in a browser that was never identified.

| Tracking setup | Missed % of purchases | First-time buyer, never identified before buying (% of missed) | First visit in a never-identified browser (% of missed) |
|---|---|---|---|
| FPTA today (permanent ID in link, email at checkout) | 9.8 [9.4–10.1] | 55.5 [52.4–57.2] | 94.1 [92.1–96.1] |
| Ask at add to cart, 100% accept | 6.6 [6.0–7.4] | 4.6 [1.7–7.8] | 94.6 [91.4–96.3] |
| Ask at add to cart or second visit, 100% accept | 4.9 [4.5–5.5] | 2.9 [1.3–4.0] | 95.5 [93.2–97.0] |
| One-time token, every switch carries it (best case) | 9.1 [8.7–9.6] | 55.6 [53.4–58.4] | 93.0 [90.0–95.5] |
| Ask on first page of every browser, 100% (ceiling) | 0.1 [0.0–0.2] | too few missed matches | too few missed matches |
| Ask on first page 100% + token on every switch | 0.1 [0.0–0.1] | too few missed matches | too few missed matches |

### OTTO, sensitivity (one assumption changed at a time)

Gain = connected % of the setup minus connected % of FPTA today, in points. False match % is for the setup.

| Assumption set | Changed assumption | Today: connected % | Today: false match % | Ask at cart 30%: gain | First page 100%: gain | No link: gain | Token: gain | Token: false match % |
|---|---|---|---|---|---|---|---|---|
| default assumptions | (base values) | 82.4 [81.6–83.0] | 2.72 [2.44–3.07] | 0.1 [-0.0–0.3] | 1.8 [1.3–2.3] | -10.4 [-11.0–-10.0] | 0.5 [0.4–0.5] | 2.23 [1.91–2.64] |
| cookie-loss assumptions | (base values) | 75.6 [74.7–76.1] | 2.44 [2.19–2.72] | 0.9 [0.8–1.1] | 8.7 [8.3–9.3] | -10.3 [-10.9–-9.9] | 0.4 [0.4–0.5] | 2.04 [1.81–2.34] |
| default assumptions | safari_server_cookie_days=7 | 81.2 [80.3–81.8] | 2.63 [2.40–3.01] | 0.2 [0.1–0.4] | 3.0 [2.6–3.5] | -10.4 [-11.0–-10.1] | 0.5 [0.4–0.5] | 2.14 [1.85–2.58] |
| default assumptions | safari_server_cookie_days=400 | 82.4 [81.6–83.0] | 2.72 [2.44–3.07] | 0.1 [-0.0–0.3] | 1.8 [1.3–2.3] | -10.4 [-11.0–-10.0] | 0.5 [0.4–0.5] | 2.23 [1.91–2.64] |
| default assumptions | p_inapp=0.02 | 84.2 [83.8–84.6] | 2.81 [2.58–3.11] | 0.1 [-0.0–0.2] | -0.1 [-0.3–0.0] | -5.9 [-6.3–-5.7] | 0.5 [0.4–0.7] | 2.26 [1.89–2.66] |
| default assumptions | p_inapp=0.3 | 78.0 [77.0–78.9] | 2.57 [2.30–2.99] | 0.2 [0.1–0.4] | 6.3 [5.9–7.0] | -21.5 [-22.0–-20.9] | 0.4 [0.3–0.4] | 2.20 [1.91–2.68] |
| default assumptions | p_inapp_link_carry=0 | 76.4 [75.7–77.2] | 2.71 [2.32–3.07] | 0.2 [0.0–0.4] | 7.8 [7.0–8.8] | -4.4 [-4.7–-4.3] | 0.5 [0.4–0.5] | 2.26 [1.81–2.64] |
| default assumptions | p_inapp_link_carry=1 | 83.1 [82.1–83.7] | 2.71 [2.44–3.07] | 0.1 [-0.0–0.3] | 1.1 [0.7–1.8] | -11.1 [-11.8–-10.6] | 0.5 [0.4–0.5] | 2.22 [1.91–2.64] |
| default assumptions | p_login=0.02 | 82.5 [81.8–82.9] | 2.42 [2.15–2.70] | 0.1 [-0.0–0.3] | 1.7 [1.2–2.1] | -12.5 [-13.0–-12.1] | 0.5 [0.4–0.5] | 1.92 [1.61–2.26] |
| default assumptions | p_login=0.4 | 82.5 [81.8–83.4] | 3.25 [2.93–3.70] | 0.0 [-0.0–0.2] | 1.6 [0.9–2.1] | -7.6 [-8.2–-7.0] | 0.5 [0.4–0.5] | 2.75 [2.38–3.27] |
| default assumptions | p_forwarded_link=0 | 82.9 [82.2–83.5] | 2.19 [1.89–2.60] | 0.1 [-0.0–0.3] | 1.8 [1.3–2.3] | -10.9 [-11.5–-10.5] | 0.0 [0.0–0.0] | 2.19 [1.89–2.60] |
| default assumptions | p_forwarded_link=0.05 | 79.7 [78.7–80.1] | 5.43 [4.94–5.95] | 0.1 [-0.1–0.3] | 1.7 [1.3–2.3] | -7.7 [-8.7–-7.3] | 3.0 [2.5–3.3] | 2.44 [2.13–2.86] |
| default assumptions | p_refuse_consent=0.05 | 89.0 [88.5–89.7] | 3.27 [2.97–3.74] | 0.1 [-0.0–0.3] | 1.5 [0.9–2.3] | -11.1 [-11.5–-10.7] | 0.6 [0.5–0.7] | 2.68 [2.36–3.17] |
| default assumptions | p_refuse_consent=0.8 | 19.4 [18.3–20.9] | 0.22 [0.10–0.30] | 0.1 [0.0–0.3] | 1.1 [0.8–1.4] | -2.4 [-2.8–-1.9] | 0.0 [0.0–0.1] | 0.18 [0.04–0.26] |
| default assumptions | switch_delay_seconds=2 | 82.4 [81.6–83.0] | 2.72 [2.44–3.07] | 0.1 [-0.0–0.3] | 1.8 [1.3–2.3] | -10.4 [-11.0–-10.0] | 0.5 [0.4–0.5] | 2.23 [1.91–2.64] |
| default assumptions | switch_delay_seconds=60 | 82.4 [81.6–83.0] | 2.72 [2.44–3.07] | 0.1 [-0.0–0.3] | 1.8 [1.3–2.3] | -10.4 [-11.0–-10.0] | 0.5 [0.4–0.5] | 2.23 [1.91–2.64] |
| default assumptions | token_lifetime_minutes=0.5 | 82.4 [81.6–83.0] | 2.72 [2.44–3.07] | 0.1 [-0.0–0.3] | 1.8 [1.3–2.3] | -10.4 [-11.0–-10.0] | 0.4 [0.3–0.5] | 2.23 [1.91–2.64] |
| default assumptions | token_lifetime_minutes=60 | 82.4 [81.6–83.0] | 2.72 [2.44–3.07] | 0.1 [-0.0–0.3] | 1.8 [1.3–2.3] | -10.4 [-11.0–-10.0] | 0.5 [0.4–0.5] | 2.23 [1.91–2.64] |
| default assumptions | p_forwarded_open_within_lifetime=0 | 82.4 [81.6–83.0] | 2.72 [2.44–3.07] | 0.1 [-0.0–0.3] | 1.8 [1.3–2.3] | -10.4 [-11.0–-10.0] | 0.5 [0.5–0.7] | 2.18 [1.87–2.60] |
| default assumptions | p_forwarded_open_within_lifetime=1 | 82.4 [81.6–83.0] | 2.72 [2.44–3.07] | 0.1 [-0.0–0.3] | 1.8 [1.3–2.3] | -10.4 [-11.0–-10.0] | 0.3 [0.2–0.4] | 2.45 [2.21–2.76] |
| cookie-loss assumptions | p_safari=0.15 | 76.0 [75.1–76.5] | 2.49 [2.21–2.72] | 0.9 [0.7–1.0] | 8.4 [7.9–9.0] | -10.3 [-10.9–-9.9] | 0.4 [0.4–0.5] | 2.08 [1.81–2.34] |
| cookie-loss assumptions | p_safari=0.35 | 74.7 [73.8–75.3] | 2.43 [2.19–2.72] | 1.0 [0.8–1.1] | 9.7 [9.0–10.3] | -10.4 [-10.9–-9.9] | 0.4 [0.4–0.5] | 2.03 [1.81–2.34] |
| cookie-loss assumptions | p_second_device=0 | 81.2 [80.3–81.8] | 2.63 [2.40–3.01] | 0.2 [0.1–0.4] | 3.0 [2.6–3.5] | -10.4 [-11.0–-10.1] | 0.5 [0.4–0.5] | 2.14 [1.85–2.58] |
| cookie-loss assumptions | p_second_device=0.3 | 72.9 [72.4–73.8] | 2.19 [1.95–2.68] | 1.3 [1.2–1.4] | 11.6 [11.2–12.3] | -10.6 [-11.1–-10.2] | 0.3 [0.2–0.3] | 1.91 [1.69–2.34] |
| cookie-loss assumptions | p_login=0.02 | 73.8 [72.7–74.2] | 2.13 [1.99–2.30] | 1.2 [1.0–1.3] | 10.6 [10.0–11.3] | -12.2 [-12.9–-11.4] | 0.4 [0.4–0.5] | 1.73 [1.58–1.93] |
| cookie-loss assumptions | p_login=0.4 | 79.4 [78.9–80.1] | 2.97 [2.62–3.37] | 0.4 [0.3–0.6] | 4.9 [4.5–5.5] | -7.9 [-8.5–-7.4] | 0.4 [0.4–0.5] | 2.56 [2.23–2.99] |
| cookie-loss assumptions | p_refuse_consent=0.05 | 81.8 [81.3–82.3] | 2.93 [2.66–3.23] | 1.0 [0.8–1.1] | 9.0 [8.3–9.5] | -11.1 [-11.4–-10.8] | 0.5 [0.4–0.5] | 2.46 [2.23–2.80] |
| cookie-loss assumptions | p_refuse_consent=0.8 | 17.9 [16.4–19.7] | 0.20 [0.10–0.30] | 0.3 [0.2–0.4] | 2.7 [2.3–3.2] | -2.4 [-2.9–-1.7] | 0.0 [0.0–0.1] | 0.17 [0.04–0.26] |
| cookie-loss assumptions | max_orders_per_shopper=10 | 75.3 [74.1–76.0] | 2.59 [2.05–3.11] | 0.8 [0.6–0.9] | 8.7 [8.0–9.0] | -10.4 [-11.0–-10.0] | 0.5 [0.4–0.7] | 2.09 [1.70–2.45] |
| cookie-loss assumptions | max_orders_per_shopper=1000000 | 75.6 [74.7–76.1] | 2.44 [2.19–2.72] | 0.9 [0.8–1.1] | 8.7 [8.3–9.3] | -10.3 [-10.9–-9.9] | 0.4 [0.4–0.5] | 2.04 [1.81–2.34] |

## RetailRocket

Shoppers used: 1,407,580. Groups with an order: 11,649. Purchases with an earlier visit (mean per seed): 15,484.

### RetailRocket, default assumptions

| Tracking setup | Connected % | False match % | Missed % | Refused % | Mixed % | Reached % of today's missed |
|---|---|---|---|---|---|---|
| FPTA today (permanent ID in link, email at checkout) | 84.6 [84.1–85.1] | 0.68 [0.53–0.85] | 2.2 [2.1–2.3] | 12.5 [12.0–13.1] | 0.76 [0.56–0.95] | 0.0 [0.0–0.0] |
| No link at browser switch | 69.7 [69.1–70.7] | 0.48 [0.38–0.63] | 17.3 [16.8–17.8] | 12.5 [12.0–13.1] | 0.55 [0.41–0.71] | worse: more missed |
| One-time token at browser switch | 84.7 [84.3–85.1] | 0.55 [0.43–0.72] | 2.2 [2.1–2.3] | 12.5 [12.0–13.1] | 0.62 [0.46–0.81] | 0.0 [0.0–0.0] |
| One-time token, every switch carries it (best case) | 85.4 [85.0–85.9] | 0.55 [0.43–0.72] | 1.5 [1.4–1.6] | 12.5 [12.0–13.1] | 0.62 [0.46–0.81] | 31.6 [29.8–33.4] |
| Ask at add to cart, 10% accept | 84.6 [84.1–85.1] | 0.68 [0.53–0.85] | 2.2 [2.1–2.3] | 12.5 [12.0–13.1] | 0.76 [0.56–0.95] | 1.6 [0.6–2.5] |
| Ask at add to cart, 30% accept | 84.7 [84.2–85.2] | 0.68 [0.53–0.85] | 2.1 [2.0–2.3] | 12.5 [12.0–13.1] | 0.76 [0.56–0.96] | 5.5 [3.6–6.6] |
| Ask at add to cart, 50% accept | 84.8 [84.2–85.2] | 0.68 [0.53–0.85] | 2.1 [2.0–2.2] | 12.5 [12.0–13.1] | 0.76 [0.56–0.96] | 8.8 [6.6–9.9] |
| Ask at add to cart, 100% accept | 84.9 [84.3–85.4] | 0.69 [0.54–0.87] | 1.9 [1.8–2.0] | 12.5 [12.0–13.1] | 0.77 [0.57–0.98] | 15.3 [13.7–18.1] |
| Ask on second visit, 10% accept | 84.6 [84.1–85.1] | 0.68 [0.54–0.85] | 2.2 [2.1–2.3] | 12.5 [12.0–13.1] | 0.76 [0.57–0.96] | 0.6 [0.3–0.9] |
| Ask on second visit, 30% accept | 84.6 [84.1–85.1] | 0.68 [0.54–0.85] | 2.2 [2.1–2.3] | 12.5 [12.0–13.1] | 0.77 [0.57–0.96] | 1.7 [0.8–2.4] |
| Ask on second visit, 50% accept | 84.6 [84.1–85.1] | 0.69 [0.54–0.88] | 2.2 [2.1–2.3] | 12.5 [12.0–13.1] | 0.78 [0.57–0.99] | 2.8 [2.2–3.6] |
| Ask on second visit, 100% accept | 84.6 [84.1–85.2] | 0.73 [0.54–0.91] | 2.1 [2.0–2.2] | 12.5 [12.0–13.1] | 0.83 [0.60–1.02] | 5.7 [3.9–7.5] |
| Ask at add to cart or second visit, 10% accept | 84.6 [84.1–85.1] | 0.68 [0.54–0.85] | 2.2 [2.1–2.3] | 12.5 [12.0–13.1] | 0.76 [0.57–0.96] | 2.0 [1.1–3.0] |
| Ask at add to cart or second visit, 30% accept | 84.7 [84.2–85.2] | 0.69 [0.54–0.86] | 2.1 [2.0–2.2] | 12.5 [12.0–13.1] | 0.77 [0.57–0.96] | 6.6 [4.4–8.4] |
| Ask at add to cart or second visit, 50% accept | 84.8 [84.3–85.3] | 0.69 [0.54–0.88] | 2.0 [1.9–2.2] | 12.5 [12.0–13.1] | 0.78 [0.57–0.99] | 10.2 [8.0–10.8] |
| Ask at add to cart or second visit, 100% accept | 84.9 [84.3–85.4] | 0.74 [0.55–0.92] | 1.9 [1.8–2.0] | 12.5 [12.0–13.1] | 0.84 [0.61–1.03] | 16.6 [15.1–18.9] |
| Ask on first page of every browser, 30% | 85.0 [84.5–85.6] | 0.81 [0.61–1.01] | 1.6 [1.5–1.7] | 12.5 [12.0–13.1] | 0.91 [0.65–1.17] | 27.4 [25.0–29.6] |
| Ask on first page of every browser, 100% (ceiling) | 86.3 [85.6–87.0] | 1.18 [1.01–1.39] | 0.0 [0.0–0.0] | 12.5 [12.0–13.1] | 1.34 [1.13–1.57] | 99.7 [99.2–100.0] |
| Ask on first page 100% + token on every switch | 86.4 [85.9–87.0] | 1.05 [0.96–1.27] | 0.0 [0.0–0.0] | 12.5 [12.0–13.1] | 1.20 [1.04–1.43] | 99.8 [99.4–100.0] |
| One-time token, 0% of forwarded tokens still accepted | 84.7 [84.3–85.1] | 0.55 [0.43–0.71] | 2.2 [2.1–2.3] | 12.5 [12.0–13.1] | 0.61 [0.46–0.80] | 0.0 [0.0–0.0] |
| One-time token, 5% of forwarded tokens still accepted | 84.7 [84.3–85.1] | 0.55 [0.43–0.72] | 2.2 [2.1–2.3] | 12.5 [12.0–13.1] | 0.62 [0.46–0.81] | 0.0 [0.0–0.0] |
| One-time token, 20% of forwarded tokens still accepted | 84.7 [84.2–85.1] | 0.57 [0.44–0.77] | 2.2 [2.1–2.3] | 12.5 [12.0–13.1] | 0.64 [0.47–0.86] | 0.0 [0.0–0.0] |
| One-time token, 50% of forwarded tokens still accepted | 84.6 [84.2–85.1] | 0.61 [0.45–0.81] | 2.2 [2.1–2.3] | 12.5 [12.0–13.1] | 0.69 [0.48–0.92] | 0.0 [0.0–0.0] |
| One-time token, 100% of forwarded tokens still accepted | 84.6 [84.1–85.1] | 0.68 [0.53–0.85] | 2.2 [2.1–2.3] | 12.5 [12.0–13.1] | 0.76 [0.56–0.95] | 0.0 [0.0–0.0] |

Remaining missed matches: share that are first-time buyers never identified before the purchase, and share whose first visit sits in a browser that was never identified.

| Tracking setup | Missed % of purchases | First-time buyer, never identified before buying (% of missed) | First visit in a never-identified browser (% of missed) |
|---|---|---|---|
| FPTA today (permanent ID in link, email at checkout) | 2.2 [2.1–2.3] | 67.7 [65.1–70.2] | 99.5 [99.2–99.7] |
| Ask at add to cart, 100% accept | 1.9 [1.8–2.0] | 13.4 [11.7–14.8] | 99.7 [99.7–100.0] |
| Ask at add to cart or second visit, 100% accept | 1.9 [1.8–2.0] | 11.3 [9.7–13.2] | 99.9 [99.7–100.0] |
| One-time token, every switch carries it (best case) | 1.5 [1.4–1.6] | 68.7 [63.7–71.7] | 99.2 [98.8–99.6] |
| Ask on first page of every browser, 100% (ceiling) | 0.0 [0.0–0.0] | too few missed matches | too few missed matches |
| Ask on first page 100% + token on every switch | 0.0 [0.0–0.0] | too few missed matches | too few missed matches |

### RetailRocket, cookie-loss assumptions

| Tracking setup | Connected % | False match % | Missed % | Refused % | Mixed % | Reached % of today's missed |
|---|---|---|---|---|---|---|
| FPTA today (permanent ID in link, email at checkout) | 78.4 [78.0–78.7] | 0.49 [0.36–0.62] | 8.6 [8.1–9.1] | 12.5 [12.0–13.1] | 0.56 [0.39–0.68] | 0.0 [0.0–0.0] |
| No link at browser switch | 64.1 [63.8–64.8] | 0.34 [0.25–0.45] | 23.0 [22.6–23.3] | 12.5 [12.0–13.1] | 0.39 [0.28–0.49] | worse: more missed |
| One-time token at browser switch | 78.5 [78.1–78.8] | 0.38 [0.27–0.52] | 8.6 [8.1–9.1] | 12.5 [12.0–13.1] | 0.44 [0.30–0.57] | 0.0 [0.0–0.0] |
| One-time token, every switch carries it (best case) | 79.2 [78.8–79.5] | 0.38 [0.27–0.52] | 7.9 [7.4–8.4] | 12.5 [12.0–13.1] | 0.44 [0.30–0.57] | 8.0 [7.5–8.6] |
| Ask at add to cart, 10% accept | 78.6 [78.2–78.9] | 0.49 [0.37–0.62] | 8.4 [7.9–9.0] | 12.5 [12.0–13.1] | 0.56 [0.39–0.68] | 2.3 [0.9–3.8] |
| Ask at add to cart, 30% accept | 79.1 [78.6–79.4] | 0.49 [0.37–0.63] | 7.9 [7.4–8.4] | 12.5 [12.0–13.1] | 0.56 [0.39–0.69] | 8.2 [7.1–9.9] |
| Ask at add to cart, 50% accept | 79.6 [79.0–80.1] | 0.49 [0.37–0.63] | 7.4 [7.0–7.9] | 12.5 [12.0–13.1] | 0.56 [0.39–0.69] | 13.9 [10.9–16.5] |
| Ask at add to cart, 100% accept | 80.8 [80.1–81.2] | 0.51 [0.39–0.63] | 6.2 [5.9–6.6] | 12.5 [12.0–13.1] | 0.58 [0.41–0.70] | 27.8 [24.4–29.4] |
| Ask on second visit, 10% accept | 78.6 [78.2–78.9] | 0.49 [0.37–0.62] | 8.4 [7.9–8.9] | 12.5 [12.0–13.1] | 0.57 [0.40–0.68] | 2.4 [2.2–2.9] |
| Ask on second visit, 30% accept | 79.0 [78.7–79.4] | 0.50 [0.38–0.62] | 7.9 [7.4–8.5] | 12.5 [12.0–13.1] | 0.58 [0.41–0.68] | 7.5 [7.0–8.1] |
| Ask on second visit, 50% accept | 79.5 [79.2–79.8] | 0.51 [0.39–0.65] | 7.5 [7.0–7.9] | 12.5 [12.0–13.1] | 0.59 [0.42–0.71] | 13.0 [11.9–13.6] |
| Ask on second visit, 100% accept | 80.6 [80.2–80.9] | 0.55 [0.41–0.67] | 6.4 [6.1–6.7] | 12.5 [12.0–13.1] | 0.64 [0.45–0.77] | 25.7 [25.0–26.6] |
| Ask at add to cart or second visit, 10% accept | 78.8 [78.4–79.2] | 0.49 [0.37–0.62] | 8.2 [7.8–8.8] | 12.5 [12.0–13.1] | 0.57 [0.41–0.68] | 4.7 [3.1–6.4] |
| Ask at add to cart or second visit, 30% accept | 79.7 [79.2–79.9] | 0.51 [0.39–0.63] | 7.3 [6.9–7.8] | 12.5 [12.0–13.1] | 0.58 [0.42–0.69] | 14.8 [13.8–16.5] |
| Ask at add to cart or second visit, 50% accept | 80.4 [80.0–80.9] | 0.52 [0.39–0.65] | 6.5 [6.1–7.0] | 12.5 [12.0–13.1] | 0.60 [0.43–0.72] | 24.0 [22.4–25.9] |
| Ask at add to cart or second visit, 100% accept | 82.0 [81.5–82.4] | 0.56 [0.41–0.68] | 4.9 [4.6–5.3] | 12.5 [12.0–13.1] | 0.65 [0.46–0.78] | 42.4 [39.9–43.8] |
| Ask on first page of every browser, 30% | 80.8 [80.5–81.0] | 0.63 [0.45–0.81] | 6.1 [5.7–6.4] | 12.5 [12.0–13.1] | 0.72 [0.48–0.92] | 29.0 [28.0–29.5] |
| Ask on first page of every browser, 100% (ceiling) | 86.4 [85.8–87.1] | 1.00 [0.86–1.18] | 0.0 [0.0–0.1] | 12.5 [12.0–13.1] | 1.16 [0.98–1.33] | 99.6 [99.4–99.9] |
| Ask on first page 100% + token on every switch | 86.6 [86.0–87.1] | 0.89 [0.83–1.07] | 0.0 [0.0–0.0] | 12.5 [12.0–13.1] | 1.04 [0.91–1.19] | 99.7 [99.5–99.9] |
| One-time token, 0% of forwarded tokens still accepted | 78.5 [78.1–78.8] | 0.38 [0.27–0.50] | 8.6 [8.1–9.1] | 12.5 [12.0–13.1] | 0.43 [0.30–0.56] | 0.0 [0.0–0.0] |
| One-time token, 5% of forwarded tokens still accepted | 78.5 [78.1–78.8] | 0.38 [0.27–0.51] | 8.6 [8.1–9.1] | 12.5 [12.0–13.1] | 0.44 [0.30–0.56] | 0.0 [0.0–0.0] |
| One-time token, 20% of forwarded tokens still accepted | 78.5 [78.1–78.8] | 0.39 [0.28–0.54] | 8.6 [8.1–9.1] | 12.5 [12.0–13.1] | 0.45 [0.31–0.59] | 0.0 [0.0–0.0] |
| One-time token, 50% of forwarded tokens still accepted | 78.5 [78.1–78.7] | 0.42 [0.29–0.59] | 8.6 [8.1–9.1] | 12.5 [12.0–13.1] | 0.49 [0.32–0.65] | 0.0 [0.0–0.0] |
| One-time token, 100% of forwarded tokens still accepted | 78.4 [78.0–78.7] | 0.49 [0.36–0.62] | 8.6 [8.1–9.1] | 12.5 [12.0–13.1] | 0.56 [0.39–0.68] | 0.0 [0.0–0.0] |

Remaining missed matches: share that are first-time buyers never identified before the purchase, and share whose first visit sits in a browser that was never identified.

| Tracking setup | Missed % of purchases | First-time buyer, never identified before buying (% of missed) | First visit in a never-identified browser (% of missed) |
|---|---|---|---|
| FPTA today (permanent ID in link, email at checkout) | 8.6 [8.1–9.1] | 63.8 [62.1–65.6] | 97.0 [96.5–97.4] |
| Ask at add to cart, 100% accept | 6.2 [5.9–6.6] | 9.2 [8.4–10.2] | 97.3 [96.8–97.9] |
| Ask at add to cart or second visit, 100% accept | 4.9 [4.6–5.3] | 8.6 [6.8–10.3] | 96.6 [95.6–97.5] |
| One-time token, every switch carries it (best case) | 7.9 [7.4–8.4] | 63.6 [61.3–65.4] | 96.3 [96.1–96.6] |
| Ask on first page of every browser, 100% (ceiling) | 0.0 [0.0–0.1] | too few missed matches | too few missed matches |
| Ask on first page 100% + token on every switch | 0.0 [0.0–0.0] | too few missed matches | too few missed matches |

### RetailRocket, sensitivity (one assumption changed at a time)

Gain = connected % of the setup minus connected % of FPTA today, in points. False match % is for the setup.

| Assumption set | Changed assumption | Today: connected % | Today: false match % | Ask at cart 30%: gain | First page 100%: gain | No link: gain | Token: gain | Token: false match % |
|---|---|---|---|---|---|---|---|---|
| default assumptions | (base values) | 84.6 [84.1–85.1] | 0.68 [0.53–0.85] | 0.1 [0.1–0.1] | 1.7 [1.6–1.9] | -14.9 [-15.5–-14.4] | 0.1 [0.1–0.2] | 0.55 [0.43–0.72] |
| cookie-loss assumptions | (base values) | 78.4 [78.0–78.7] | 0.49 [0.36–0.62] | 0.7 [0.6–0.8] | 8.0 [7.5–8.6] | -14.3 [-14.7–-13.7] | 0.1 [0.0–0.2] | 0.38 [0.27–0.52] |
| default assumptions | safari_server_cookie_days=7 | 83.7 [83.3–84.1] | 0.60 [0.45–0.73] | 0.2 [0.1–0.2] | 2.7 [2.4–3.0] | -14.8 [-15.4–-14.3] | 0.1 [0.1–0.2] | 0.47 [0.35–0.61] |
| default assumptions | safari_server_cookie_days=400 | 84.6 [84.1–85.1] | 0.68 [0.53–0.85] | 0.1 [0.1–0.1] | 1.7 [1.6–1.9] | -14.9 [-15.5–-14.4] | 0.1 [0.1–0.2] | 0.55 [0.43–0.72] |
| default assumptions | p_inapp=0.02 | 86.3 [85.7–87.0] | 0.71 [0.56–0.90] | 0.0 [0.0–0.0] | -0.0 [-0.1–0.1] | -10.2 [-10.8–-9.6] | 0.1 [0.1–0.2] | 0.58 [0.45–0.77] |
| default assumptions | p_inapp=0.3 | 80.4 [79.6–81.3] | 0.57 [0.48–0.70] | 0.3 [0.2–0.4] | 6.0 [5.7–6.2] | -26.1 [-26.7–-25.8] | 0.1 [0.0–0.2] | 0.48 [0.40–0.61] |
| default assumptions | p_inapp_link_carry=0 | 77.8 [77.3–78.4] | 0.66 [0.52–0.81] | 0.3 [0.2–0.3] | 8.5 [8.3–8.9] | -8.1 [-8.3–-7.7] | 0.1 [0.1–0.2] | 0.55 [0.43–0.70] |
| default assumptions | p_inapp_link_carry=1 | 85.3 [84.8–85.8] | 0.68 [0.53–0.85] | 0.1 [0.1–0.1] | 1.0 [0.9–1.2] | -15.6 [-16.1–-15.1] | 0.1 [0.1–0.2] | 0.55 [0.43–0.72] |
| default assumptions | p_login=0.02 | 84.5 [84.0–85.0] | 0.62 [0.48–0.79] | 0.1 [0.1–0.2] | 1.8 [1.6–2.0] | -16.5 [-17.2–-15.8] | 0.1 [0.1–0.2] | 0.49 [0.38–0.67] |
| default assumptions | p_login=0.4 | 84.8 [84.3–85.4] | 0.88 [0.75–1.11] | 0.1 [0.1–0.1] | 1.5 [1.3–1.6] | -11.0 [-11.5–-10.6] | 0.1 [0.1–0.2] | 0.75 [0.64–0.98] |
| default assumptions | p_forwarded_link=0 | 84.7 [84.3–85.1] | 0.54 [0.43–0.70] | 0.1 [0.1–0.1] | 1.7 [1.6–1.9] | -15.0 [-15.6–-14.4] | 0.0 [0.0–0.0] | 0.54 [0.43–0.70] |
| default assumptions | p_forwarded_link=0.05 | 84.0 [83.6–84.5] | 1.22 [1.10–1.45] | 0.1 [0.1–0.1] | 1.7 [1.5–1.8] | -14.4 [-15.0–-13.8] | 0.6 [0.5–0.7] | 0.60 [0.49–0.77] |
| default assumptions | p_refuse_consent=0.05 | 91.6 [91.4–91.8] | 0.80 [0.65–0.93] | 0.1 [0.1–0.2] | 1.8 [1.6–2.0] | -16.1 [-16.7–-15.5] | 0.1 [0.1–0.2] | 0.65 [0.54–0.77] |
| default assumptions | p_refuse_consent=0.8 | 19.1 [18.3–19.7] | 0.01 [0.01–0.02] | 0.0 [0.0–0.1] | 0.5 [0.5–0.6] | -3.4 [-3.5–-3.0] | 0.0 [0.0–0.0] | 0.01 [0.01–0.02] |
| default assumptions | switch_delay_seconds=2 | 84.6 [84.1–85.1] | 0.68 [0.53–0.85] | 0.1 [0.1–0.1] | 1.7 [1.6–1.9] | -14.9 [-15.5–-14.4] | 0.1 [0.1–0.2] | 0.55 [0.43–0.72] |
| default assumptions | switch_delay_seconds=60 | 84.6 [84.1–85.1] | 0.68 [0.53–0.85] | 0.1 [0.1–0.1] | 1.7 [1.6–1.9] | -14.9 [-15.5–-14.4] | 0.1 [0.1–0.2] | 0.55 [0.43–0.72] |
| default assumptions | token_lifetime_minutes=0.5 | 84.6 [84.1–85.1] | 0.68 [0.53–0.85] | 0.1 [0.1–0.1] | 1.7 [1.6–1.9] | -14.9 [-15.5–-14.4] | -0.1 [-0.2–0.1] | 0.55 [0.43–0.72] |
| default assumptions | token_lifetime_minutes=60 | 84.6 [84.1–85.1] | 0.68 [0.53–0.85] | 0.1 [0.1–0.1] | 1.7 [1.6–1.9] | -14.9 [-15.5–-14.4] | 0.1 [0.1–0.2] | 0.55 [0.43–0.72] |
| default assumptions | p_forwarded_open_within_lifetime=0 | 84.6 [84.1–85.1] | 0.68 [0.53–0.85] | 0.1 [0.1–0.1] | 1.7 [1.6–1.9] | -14.9 [-15.5–-14.4] | 0.1 [0.1–0.2] | 0.55 [0.43–0.71] |
| default assumptions | p_forwarded_open_within_lifetime=1 | 84.6 [84.1–85.1] | 0.68 [0.53–0.85] | 0.1 [0.1–0.1] | 1.7 [1.6–1.9] | -14.9 [-15.5–-14.4] | 0.1 [0.0–0.1] | 0.61 [0.45–0.81] |
| cookie-loss assumptions | p_safari=0.15 | 78.7 [78.2–78.9] | 0.51 [0.39–0.65] | 0.7 [0.6–0.8] | 7.7 [7.3–8.3] | -14.3 [-14.7–-13.7] | 0.1 [0.0–0.2] | 0.41 [0.30–0.55] |
| cookie-loss assumptions | p_safari=0.35 | 77.9 [77.7–78.2] | 0.46 [0.33–0.58] | 0.7 [0.6–0.8] | 8.6 [8.2–9.1] | -14.2 [-14.6–-13.6] | 0.1 [0.0–0.2] | 0.35 [0.23–0.48] |
| cookie-loss assumptions | p_second_device=0 | 83.7 [83.3–84.1] | 0.60 [0.45–0.73] | 0.2 [0.1–0.2] | 2.7 [2.4–3.0] | -14.8 [-15.4–-14.3] | 0.1 [0.1–0.2] | 0.47 [0.35–0.61] |
| cookie-loss assumptions | p_second_device=0.3 | 75.3 [74.9–75.8] | 0.39 [0.33–0.50] | 1.0 [0.9–1.2] | 11.2 [10.7–11.4] | -13.9 [-14.4–-13.4] | 0.1 [0.0–0.1] | 0.32 [0.26–0.46] |
| cookie-loss assumptions | p_login=0.02 | 77.0 [76.6–77.5] | 0.43 [0.31–0.57] | 0.8 [0.8–1.0] | 9.4 [8.9–9.9] | -15.5 [-16.1–-14.8] | 0.1 [0.0–0.2] | 0.33 [0.22–0.46] |
| cookie-loss assumptions | p_login=0.4 | 81.5 [81.1–81.8] | 0.71 [0.60–0.89] | 0.4 [0.3–0.5] | 4.9 [4.7–5.3] | -10.9 [-11.3–-10.4] | 0.1 [0.0–0.2] | 0.60 [0.50–0.79] |
| cookie-loss assumptions | p_refuse_consent=0.05 | 84.9 [84.6–85.2] | 0.58 [0.46–0.70] | 0.8 [0.7–0.9] | 8.7 [8.0–9.2] | -15.4 [-15.9–-14.8] | 0.1 [0.0–0.2] | 0.46 [0.36–0.57] |
| cookie-loss assumptions | p_refuse_consent=0.8 | 17.7 [16.9–18.6] | 0.01 [0.00–0.02] | 0.1 [0.1–0.2] | 1.9 [1.6–2.2] | -3.3 [-3.4–-3.0] | 0.0 [0.0–0.0] | 0.01 [0.00–0.02] |
| cookie-loss assumptions | max_orders_per_shopper=10 | 78.6 [78.1–79.3] | 0.49 [0.46–0.53] | 0.7 [0.5–0.9] | 8.1 [7.6–8.5] | -14.5 [-15.1–-13.9] | 0.1 [0.0–0.1] | 0.41 [0.36–0.49] |
| cookie-loss assumptions | max_orders_per_shopper=1000000 | 79.8 [79.0–81.0] | 0.40 [0.26–0.51] | 0.5 [0.5–0.6] | 6.5 [6.2–6.8] | -12.3 [-12.9–-12.0] | 0.1 [0.0–0.2] | 0.33 [0.21–0.45] |

## Run

Wall time of the last call: 0.0 minutes (finished jobs are read from the checkpoint). Sum of the wall times of all 300 jobs: 114.2 minutes with 2 processes on Apple M1, 8 cores, Darwin (machine shared with other jobs). Python 3.13.17. OTTO sample: 2000 per million sessions.

