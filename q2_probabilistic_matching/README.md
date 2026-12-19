# Question 2: can the shop recognise a returning shopper from viewed products alone?

**Question.** A shopper visits a shop, stays away for at least 7 days, and comes back. The cookie is gone (the cookie lifetime limit), so deterministic matching has nothing to work with. Can probabilistic matching say which earlier shopper this is, using only the products they look at and the times of the events? No fingerprint, no IP address, no login, no other identifier.

**Short answer.** RESULT_SHORT

The result holds for one shop's own product-view data only. It says nothing about matching with cross-site data, IP addresses or device fingerprints. See "Related work" and "Limitations".

## How to run

```sh
cd q2_probabilistic_matching
make          # reads the raw data, trains the embedding, runs all experiments, rewrites results/
make test     # checks the fast search code against a slow version on small random data
make smoke    # one small run per dataset, writes nothing
```

Needs [uv](https://docs.astral.sh/uv/). Versions are pinned in `pyproject.toml` and `uv.lock` (Python 3.12, numpy, scipy, numba, scikit-learn, gensim). The raw data must be in `../data` (run `make data` in the repository root). Derived files go to `../data/cache/q2_probabilistic_matching/`.

Expected run time: RUNTIME_TEXT

Settings of the experiment (shop sizes, seeds, sample size) are in `params.json`. Assumptions about the world are read from `../assumptions.json` (`safari_script_storage_days`, `visit_gap_minutes`, `p_safari`) and from `extra_assumptions.json` in this folder.

## Result files

| File | Content |
|---|---|
| `results/summary.md` | All tables, mean over seeds with lowest and highest seed |
| `results/summary.csv` | The same numbers with mean, standard deviation, minimum and maximum |
| `results/runs_main.csv` | One row per run, method and decision rule, gap of 7 days |
| `results/runs_gaps.csv` | The same for other gap lengths |
| `results/context_main.csv`, `results/context_gaps.csv` | One row per run: sizes, reference points, run time |
| `results/run_info_main.json`, `results/run_info_gaps.json` | Run time, hardware, and how many sessions were read from each dataset |

## Method, step by step

1. **Data.** Two public datasets of single shops. OTTO: the training file, 12,899,779 sessions over 28 days, each event is a product view, an add-to-cart or a purchase. We use a deterministic sample of 1 in 8 sessions (a fixed hash of the session number, 1.6 million shoppers), because the full file does not fit the time and memory limits of this project. The code reads the ZIP archive as a stream and also accepts a plain text file; it records how many sessions it read and used. RetailRocket: all 1,407,580 visitors over 138 days, the same three event types. In both datasets the only person identifier is the shop's own visitor ID. We call one such ID a **shopper**.
2. **Cut at the cookie lifetime limit.** For every shopper we sort the events by time and cut the history wherever the shopper was silent for at least G days (G = 7, from `safari_script_storage_days`). Each piece is what the shop would see under one cookie if every cookie died after G days of silence. We call a piece a **profile**. The first profile of a shopper is a new shopper. Every later profile is a **returning visit**: all events of that shopper after the gap and before the next gap. This gives the matching method all the events the new cookie ever collects, which is the best case for it.
3. **Shop.** For each seed we draw N shoppers at random from the dataset. N is the shop size: 10,000, 100,000 and 1,000,000. The shop knows all profiles of these N shoppers and nothing else.
4. **Queries.** Every profile in the shop that starts at least G days after the first event of the dataset is a query: the shop sees a fresh cookie and must say which earlier profile it belongs to, or "no match". Queries are returning visits (their true earlier profile is among the candidates) and brand-new shoppers (no true earlier profile exists). The ratio of the two is the one recorded in the dataset (Table 1 of the summary gives it). We also report two other ratios, see step 10.
5. **Allowed candidates.** A query may only be matched to a profile that ended at least G days before the query started. The shop knows this without any guess: a profile that was active more recently still has its cookie. A match is right when the chosen profile belongs to the same shopper.
6. **Three parts.** The shoppers are split at random into a training part (30%), a calibration part (30%) and a test part (40%). The shop knows the true answer for training and calibration queries (as it would for shoppers whose cookie survived). All reported numbers come from the test part. Candidates are always all profiles in the shop.
7. **Large shops.** A large shop has too many queries to score all of them. We score at most 12,000 test queries and 12,000 calibration queries, drawn at random, so the ratio of new shoppers to returning visits stays as recorded. For training we score at most 8,000 returning visits and 8,000 new shoppers, and weight them back to the recorded ratio. The candidates are never reduced: every query is compared with all allowed profiles in the shop.
8. **Methods.** See the next section. Each method gives, for every query, one chosen profile (or none) and a confidence score.
9. **Two kinds of decision rule.** (a) Each method's own rule, for example "always answer with the best profile" or "answer only when the match is mutual". (b) A threshold on the confidence score, chosen on the calibration part so that the false match rate stays within a budget of 1% or 5%. The false match rate is the share of accepted matches that are wrong. We use two ways to choose the threshold: the loosest threshold whose false match rate on the calibration part is within the budget ("observed rate"), and the loosest threshold for which the upper end of a 90% one-sided Clopper-Pearson interval is within the budget ("confidence bound"). Neither is a formal guarantee, so we also report the false match rate actually found on the test part.
10. **Other ratios and other gaps.** New shoppers are counted with weight 1 (as recorded), 0 (no new shoppers at all, the best case for matching) and 1/`p_safari` = 4 (only Safari shoppers lose the cookie, new shoppers arrive on all browsers, and the shop does not use the browser name). Gaps of 1, 14 and 30 days are tested at shop size 100,000 (30 days only for RetailRocket; OTTO covers 28 days).
11. **Seeds.** 5 seeds for every number, and 20 seeds for the shop size of 10,000, where one run has only about 250 returning visits in the test part. A seed changes the shoppers drawn into the shop, the three parts, and the subset of scored queries. Tables give the mean and the lowest and highest seed.

### What is reported

For the returning visits in the test part: the share matched to the right shopper, the share given a false match, and the share left unmatched (the three add up to 100%). For new shoppers: the share given a match (always false). Over all accepted matches: the precision (right matches divided by accepted matches).

Two reference points. **Random guess**: pick one allowed candidate at random (expected value). **Upper bound**: the share of returning visits that contain at least one product that is also in an earlier profile of the same shopper. Methods that match on shared products cannot be right more often than this. The embedding method can in principle go above it.

## Methods

All methods see the same data: for each profile, the products viewed, put in the cart or bought, with counts and times.

| | Method | Own decision rule | Source |
|---|---|---|---|
| 1a | **TF-IDF cosine, nearest neighbour.** Profiles are vectors of products, weighted so that rare products count more (sublinear term frequency, smoothed inverse document frequency). The best allowed profile by cosine similarity is chosen. | Always answer when some allowed profile shares a product | Salton and Buckley 1988; TF-IDF vectors are also what Crichton et al. 2025 use for browsing histories |
| 1b | **Jaccard, nearest neighbour.** Shared products divided by all products of the two profiles. | Same | Jaccard 1912; Bird et al. 2020 use the Jaccard distance on browsing histories |
| 1c | **item2vec embedding, nearest neighbour.** Product vectors are learned from the data with word2vec (skip-gram, negative sampling) on the product sequences of visits. A profile is the TF-IDF weighted mean of its product vectors. Exact cosine nearest neighbour. This method can match two profiles that share no product. | Always answer | Mikolov et al. 2013; Barkan and Koenigstein 2016 |
| 2a | **Mutual best match on TF-IDF cosine.** A query and a profile are matched only when each is the other's best: the profile is the best allowed profile for the query, and the query is the best later profile for that profile among all later profiles in the shop. | Answer only when mutual | Mutual nearest neighbours, Gowda and Krishna 1978; one-to-one matching in record linkage, Jaro 1989 |
| 2b | **Mutual best match with a model of the time gap.** Score = sum of log(n/df) over shared products, plus the log-likelihood ratio of the gap in days between the end of the profile and the start of the query. The gap model is a histogram learned on the training part (true pairs against all allowed pairs). | Answer only when mutual | As 2a; the gap term follows the cookie lifetime reasoning of Dasgupta et al. 2012 |
| 3 | **Decide only at a strong signal.** Only returning visits with a cart or purchase event are considered. Score = sum of log(n/df) over products that the query put in the cart or bought and that the earlier profile contains. | Answer only when exactly one allowed profile contains such a product | Deferred decision as in multiple hypothesis tracking, Reid 1979 |
| 4a | **Record linkage weight in the Fellegi-Sunter tradition.** The score of 2b (frequency-based agreement weights plus the gap term), best profile, with a threshold. | Always answer when some allowed profile shares a product | Fellegi and Sunter 1969; frequency-based weights, Winkler 1989 |
| 4b | **Learned matcher.** A gradient boosting classifier on pairs (query, candidate profile). Candidates are the best 3 profiles under each of the scores of 1a, 1b, 2b and 3, plus the best 2 under 1c. Features (33): all the scores above, the number of shared products, shared products that the earlier profile had in the cart or bought, the embedding cosine, the gap in days and its log-likelihood ratio, the lead over the next candidate for four scores, sizes of both profiles, cart and purchase flags, number of allowed candidates, number of candidates sharing a product, difference in time of day, and whether the pair is a mutual best match. Trained on the training part. | Answer when the predicted probability is at least 0.5 | Supervised record linkage, Christen 2012; Friedman 2001; pair classifier for cookies, Dasgupta et al. 2012 |

For every method we also choose thresholds for the 1% and 5% false match budgets (step 9). Confidence scores: the similarity itself (1a, 1b, 1c, 2a, 2b, 4a), the lead of the best profile over the second best (3), the predicted probability (4b).

Ties are broken in favour of the profile that ended last.

## Results

RESULTS_SECTION

## What differs from the pilots

PILOT_SECTION

## Related work and how our setting differs

Earlier studies show that browsing behaviour can identify people. They had more to work with than a single shop has. The table lists what each study used. Numbers are taken from the papers (for Dasgupta et al. we could read only the abstract).

| Study | Data | Signals | Reported result |
|---|---|---|---|
| Olejnik, Castelluccia and Janc 2012 | Browsing histories of 368,284 users, collected by a test page that probes which popular websites a browser has visited | Which websites across the whole web were visited | 69% of users have a unique history; 97% of those with at least 4 detected sites; for repeat visitors 38% of histories were identical over time |
| Bird, Segall and Lopatka 2020 | About 52,000 Firefox users, 2 weeks, all domains visited | Domains across the whole web | 48,919 distinct profiles, 99% unique; about 50% of users with 50 or more distinct domains are re-identified in a later period, over 80% with 150 or more |
| Crichton, Cranor and Christin 2025 | Browser toolbar of a security company, about 150,000 users per day, 25 months | For each 24 hours, how often each of the 10,000 most visited websites was visited (TF-IDF), fed to a neural network | Accuracy between 36.1% and 85.8% for 100 to 150,000 users (their Table 1); F1 falls as the number of users grows and settles near 0.4 beyond 50,000 users; with a browser fingerprint added, an estimated F1 of 0.869 at 100,000 users |
| Kim, Kini, Pujara, Koh and Getoor 2017 | Web logs of two company websites, 2 weeks, true links from logins | IP address, user-agent string, location | F1 of 0.837 and 0.971 on the two sites |
| Dasgupta, Gurevich, Zhang, Tseng and Thomas 2012 | Yahoo cookies | A classifier for "same browser" on pairs of cookies, plus the rule that two cookies of one browser are not alive at the same time | Clusters of cookies that live longer than single cookies (abstract only; we did not read the feature list) |

How our setting differs, point by point:

1. **One shop, not the whole web.** Olejnik, Bird and Crichton observe which of thousands of websites a person visits. A person's set of regular websites is stable for months. We see only product pages inside one shop, and after the gap people mostly look at other products (see the upper bound in the results).
2. **No network or device signal.** Kim et al. match visitors with the IP address, the user-agent string and the location. We use none of these. Kim et al. write that URL and purchase information "does not have much predictive power" in their data because it comes from a single company's website. Our experiment measures this case directly and agrees with their remark.
3. **Short histories.** Bird et al. report their re-identification rates for users with 50 or more distinct domains. The profiles here are much shorter (the summary gives the share of returning visits by number of products).
4. **Most fresh cookies are new shoppers.** Our queries include new shoppers with no earlier profile, in the ratio recorded in the data. A method must also decide "no match". Accuracy numbers for a closed set of known users cannot be compared with our precision.
5. **The gap is at least 7 days and the cookie is the only link.** We do not use fingerprints at all. Crichton et al. show that a fingerprint and behaviour together work better than each alone; we did not test that and do not claim anything about it.

So this experiment does not contradict the studies above. It answers a narrower question: what a single shop can do with its own product-view log and nothing else.

## Limitations

### The shopper ID in both datasets is itself a cookie

This is the most important limitation. The "true shopper" in OTTO (28 days) and RetailRocket (138 days) is the shop's own visitor ID. We do not know how either shop set this ID. It has two consequences.

**Hidden duplicates.** One real person can appear under several IDs, for example after a real cookie loss or on a second device. Then:

- Some queries that we call "new shopper" are in truth a returning person. If a method matches such a query to that person's earlier ID, the match is right, but we count it as false.
- Some false matches of returning visits may in truth be the same person's other ID.

Both errors go in the same direction: the measured false match rate is too high and the measured precision too low. We cannot count the hidden duplicates, but we can bound the first effect. Count no match given to a new shopper as false (new shopper weight 0, Table 4 of the summary). This is the best case: it assumes that every match given to a "new shopper" could be right. HIDDEN_DUP_NUMBERS We cannot bound the second effect (a returning visit matched to an unknown third ID of the same person) with these datasets. A hard ceiling still holds at every decision rule: right matches cannot be more than accepted matches, so the "accepted" shares in Table 3 limit what any relabelling could change at those thresholds.

The effect of hidden duplicates also depends on the shop size in our design. A shop is a random draw of N shoppers, so the other ID of a person is inside the shop only with probability N divided by the number of shoppers in the dataset (for example 1% in a shop of 10,000 drawn from 1.4 million). Hidden duplicates therefore matter most in the largest shops.

**Selection of shoppers whose ID survived.** A returning visit in our data comes from a shopper whose ID was still there after the gap. The question is about shoppers whose cookie was lost. The two groups may behave differently: an ID that survives weeks may belong to more regular customers. We cannot measure the difference with these datasets. As a partial check, the summary splits the results by the size of the returning visit. SIZE_NUMBERS

### Other limitations

- **Single-shop product views only.** The result does not cover IP addresses, device fingerprints, logins, email links, or cross-site data. It also does not cover other first-party signals a shop may have, such as search terms, delivery postcode or product categories. RetailRocket ships product properties; we did not use them.
- **Shop size.** The largest shop is 1,000,000 shoppers. OTTO has 12.9 million sessions in 4 weeks; we use a 1 in 8 sample because of the time and memory limits. Matching gets harder as the shop grows (Table 2), so a larger shop should do worse, but we did not run it.
- **Short observation window.** A profile can only be a candidate after it has been silent for G days, so early queries have few candidates, fewer than in a shop that has run for years. Shoppers who visited before the data starts look new. Both make matching easier here than in a long-running shop.
- **The returning visit is used in full.** The method sees every event of the new cookie before it decides. A shop that must decide at the first page view has less.
- **Methods.** We tested eight methods from four families, including a learned embedding and a learned classifier. We did not test sequence models. The upper bound applies to every method that needs a shared product. The embedding method does not need one, and it did not do better.
- **Thresholds.** The two threshold rules are not formal guarantees. The tables give the false match rate found on the test part.
- **Spread over seeds.** At shop size 1,000,000 the shops of different seeds share most shoppers (RetailRocket has 1.41 million in total, the OTTO sample 1.61 million). The spread over seeds is then smaller than the true uncertainty.
- **Run time.** The reported run times were measured on a shared machine under heavy load and are much longer than on a free machine.
- **gensim messages.** While training the embedding, gensim prints a few lines "Exception ignored in: 'gensim.models.word2vec_inner.our_dot_float'" with no error attached. Training continues. DETERMINISM_TEXT

## References

- Barkan, O. and Koenigstein, N. (2016). Item2Vec: neural item embedding for collaborative filtering. IEEE MLSP.
- Bird, S., Segall, I. and Lopatka, M. (2020). Replication: why we still can't browse in peace: on the uniqueness and reidentifiability of web browsing histories. SOUPS 2020, 489–503. https://www.usenix.org/conference/soups2020/presentation/bird
- Christen, P. (2012). Data Matching. Springer.
- Clopper, C. J. and Pearson, E. S. (1934). The use of confidence or fiducial limits illustrated in the case of the binomial. Biometrika 26(4), 404–413.
- Crichton, K., Cranor, L. F. and Christin, N. (2025). Rethinking fingerprinting: an assessment of behavior-based methods at scale and implications for web tracking. PoPETs 2025(4), 795–811. https://doi.org/10.56553/popets-2025-0158
- Dasgupta, A., Gurevich, M., Zhang, L., Tseng, B. and Thomas, A. O. (2012). Overcoming browser cookie churn with clustering. WSDM 2012, 83–92. https://doi.org/10.1145/2124295.2124308
- Fellegi, I. P. and Sunter, A. B. (1969). A theory for record linkage. Journal of the American Statistical Association 64(328), 1183–1210.
- Friedman, J. H. (2001). Greedy function approximation: a gradient boosting machine. Annals of Statistics 29(5), 1189–1232.
- Gowda, K. C. and Krishna, G. (1978). Agglomerative clustering using the concept of mutual nearest neighbourhood. Pattern Recognition 10(2), 105–112.
- Jaccard, P. (1912). The distribution of the flora in the alpine zone. New Phytologist 11(2), 37–50.
- Jaro, M. A. (1989). Advances in record-linkage methodology as applied to matching the 1985 census of Tampa, Florida. Journal of the American Statistical Association 84(406), 414–420.
- Kim, S., Kini, N., Pujara, J., Koh, E. and Getoor, L. (2017). Probabilistic visitor stitching on cross-device web logs. WWW 2017, 1581–1589. https://doi.org/10.1145/3038912.3052711
- Mikolov, T., Sutskever, I., Chen, K., Corrado, G. and Dean, J. (2013). Distributed representations of words and phrases and their compositionality. NIPS 2013.
- Olejnik, Ł., Castelluccia, C. and Janc, A. (2012). Why Johnny can't browse in peace: on the uniqueness of web browsing history patterns. HotPETs 2012. https://www.petsymposium.org/2012/papers/hotpets12-4-johnny.pdf
- Reid, D. B. (1979). An algorithm for tracking multiple targets. IEEE Transactions on Automatic Control 24(6), 843–854.
- Salton, G. and Buckley, C. (1988). Term-weighting approaches in automatic text retrieval. Information Processing and Management 24(5), 513–523.
- Winkler, W. E. (1989). Frequency-based matching in the Fellegi-Sunter model of record linkage. Proceedings of the Section on Survey Research Methods, American Statistical Association, 778–783.

Datasets: OTTO, "OTTO – Multi-Objective Recommender System" training set (https://github.com/otto-de/recsys-dataset). RetailRocket, "Retailrocket recommender system dataset" (https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset). Licences are in `../data/README.md`.
