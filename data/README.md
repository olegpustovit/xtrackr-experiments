# Data

The raw data is not stored in git. Download it and check it with:

```sh
scripts/download_data.sh          # download what is missing, then check checksums
scripts/download_data.sh --check  # only check the files already present
```

The script needs `bash`, `curl`, `unzip` and `sha256sum` or `shasum`. It needs no login.
It writes each file to `<name>.tmp`, checks its SHA-256 against `data/checksums.sha256`,
and only then moves it into place.

| File | Size | SHA-256 |
|---|---|---|
| `otto/otto-recsys-train.zip` | 2,000,011,295 bytes | `ae11a236...acb2f` |
| `retailrocket/events.csv` | 94,237,913 bytes | `3745aa83...bf9e7` |
| `criteo/criteo.tsv.gz` | 653,015,824 bytes | `94ac7a46...91a98` |

Full checksums are in `checksums.sha256`. All three were checked on 2026-12-19.

## OTTO recommender systems dataset

- **What it is.** Anonymised behaviour logs of the German online shop OTTO (website and app).
  We use the train set only.
- **Source.** Kaggle, `otto/recsys-dataset`, file `otto-recsys-train.jsonl`:
  <https://www.kaggle.com/datasets/otto/recsys-dataset>. Description and code:
  <https://github.com/otto-de/recsys-dataset>.
- **Licence.** CC BY 4.0 (Kaggle dataset page and the GitHub README: "released under the CC-BY 4.0
  License"). Commercial use and redistribution are allowed with attribution. The code in the GitHub
  repository is MIT.
- **Citation.** Philipp Normann, Sophie Baumeister, Timo Wilm. *OTTO Recommender Systems Dataset: A
  real-world e-commerce dataset for session-based recommender systems research.* Kaggle, 2023.
  DOI: 10.34740/KAGGLE/DSV/4991874.
- **File.** `otto/otto-recsys-train.zip` is a zip archive with one member,
  `otto-recsys-train.jsonl` (11,307,535,945 bytes unpacked). Do not unpack it; stream it:
  `unzip -p data/otto/otto-recsys-train.zip otto-recsys-train.jsonl`, or in Python
  `zipfile.ZipFile(path).open("otto-recsys-train.jsonl")`.
  It is byte for byte the file Kaggle serves for `otto-recsys-train.jsonl` (same size,
  2,000,011,295 bytes, and the same MD5 as reported by Kaggle's storage, `ab832960...dcae`).
  Checked on 2026-12-19 with `python3 -I scripts/verify_otto_zip.py data/otto/otto-recsys-train.zip`
  (one pass, about 9 minutes on a loaded machine): CRC-32 correct, 12,899,779 lines (the official
  session count), SHA-256 of the unpacked JSONL
  `06716132f1ab1d500f1515ba2c16187d7b0e98066ca66d33b95f022f8c3a340d`.
  The Hugging Face copy `hazemessam/otto-recsys` (file `train.jsonl`) is the same zip under a
  misleading name; the script uses it only if Kaggle fails. That copy states no licence of its own;
  the CC BY 4.0 licence of the original applies.
- **Note on `otto/train.jsonl`.** An older copy of the same zip under the name `train.jsonl` may
  exist (a hard link to the same file). Despite its name it is not a text file and not truncated.
- **Size.** 12,899,779 sessions, 216,716,096 events (194,720,954 clicks, 16,896,191 cart additions,
  5,098,951 orders), 1,855,603 products (official README).
- **One row.** One line is one session in JSON:
  `{"session": 0, "events": [{"aid": 1517085, "ts": 1659304800025, "type": "clicks"}, ...]}`.
  `aid` is the product, `ts` is a Unix time in milliseconds, `type` is `clicks`, `carts` or
  `orders`. Events in a session are sorted by time.
- **Date range.** Four weeks (official README). The first event is at 1659304800025 ms,
  1 August 2022 00:00 in German time (31 July 2022 22:00 UTC). The README gives no calendar dates.

## RetailRocket e-commerce dataset

- **What it is.** Behaviour data of a real online shop, published by Retail Rocket. All values are
  hashed. We use `events.csv` only.
- **Source.** Kaggle, `retailrocket/ecommerce-dataset`:
  <https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset>. The script downloads only
  `events.csv` (Kaggle sends it as a 33,971,694-byte zip) and unpacks it.
- **Licence.** CC BY-NC-SA 4.0 (Kaggle dataset metadata). **Commercial use is not allowed.**
  Redistribution is allowed with attribution, for non-commercial purposes, under the same licence.
  This repository does not redistribute the file.
- **Citation.** Retail Rocket (Roman Zykov). *Retailrocket recommender system dataset.* Kaggle,
  <https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset> (current files dated
  8 November 2022). The dataset page asks for no specific citation.
- **Size.** 2,756,101 events: 2,664,312 views, 69,332 cart additions, 22,457 transactions, from
  1,407,580 visitors (counted from the file; this matches the dataset page).
- **One row.** One event: `timestamp,visitorid,event,itemid,transactionid`. `timestamp` is Unix
  time in milliseconds; `event` is `view`, `addtocart` or `transaction`; `transactionid` is set
  only for transactions.
- **Date range.** 3 May 2015 03:00 UTC to 18 September 2015 03:00 UTC (from the file; "a period of
  4.5 months" on the dataset page).

## Criteo Attribution Modeling for Bidding dataset

- **What it is.** A sample of 30 days of Criteo display advertising traffic, with clicks,
  conversions and which conversions were attributed to Criteo.
- **Source.** Criteo's official Hugging Face account, `criteo/criteo-attribution-dataset`, file
  `criteo_attribution_dataset.tsv.gz`, pinned to commit `904188a6`:
  <https://huggingface.co/datasets/criteo/criteo-attribution-dataset>. The older Criteo AI Lab page
  (ailab.criteo.com/criteo-attribution-modeling-bidding-dataset/) no longer exists (HTTP 404 on
  2026-12-19). The file matches the SHA-256 that Hugging Face stores for it.
- **Licence.** CC BY-NC-SA 4.0 (Hugging Face dataset card). **Commercial use is not allowed.**
  Redistribution is allowed with attribution, for non-commercial purposes, under the same licence.
  This repository does not redistribute the file.
- **Citation.** Eustache Diemert, Julien Meynet, Pierre Galland, Damien Lefortier. *Attribution
  Modeling Increases Efficiency of Bidding in Display Advertising.* AdKDD and TargetAd Workshop,
  KDD 2017. arXiv:1707.06409.
- **Size.** 16.5 million impressions, 45 thousand conversions, 700 campaigns, 2.4 GB unpacked
  (dataset card).
- **One row.** One ad impression shown to a user, tab-separated: `timestamp`, `uid`, `campaign`,
  `conversion`, `conversion_timestamp`, `conversion_id`, `attribution`, `click`, `click_pos`,
  `click_nb`, `cost`, `cpo`, `time_since_last_click`, `cat1` to `cat9`. `conversion` is 1 if a
  conversion followed within 30 days. Timestamps are in seconds from the first impression.
- **Date range.** 30 days. The data has relative timestamps only, so no calendar dates are known.

## Licences in short

| Dataset | Licence | Commercial use | Redistribution |
|---|---|---|---|
| OTTO | CC BY 4.0 | allowed | allowed, with attribution |
| RetailRocket | CC BY-NC-SA 4.0 | not allowed | allowed, non-commercial, same licence |
| Criteo attribution | CC BY-NC-SA 4.0 | not allowed | allowed, non-commercial, same licence |

The paper uses the data for non-commercial research, which all three licences allow.

## If Kaggle needs a login

On 2026-12-19 Kaggle served both datasets without a login. If that changes:

1. Create a Kaggle account and an API token (Kaggle, Settings, API, "Create New Token"); this
   saves `~/.kaggle/kaggle.json`.
2. Install the Kaggle tool: `uv tool install kaggle`.
3. Run `kaggle datasets download -d otto/recsys-dataset -f otto-recsys-train.jsonl -p data/otto` and
   rename the downloaded zip to `data/otto/otto-recsys-train.zip`.
4. Run `kaggle datasets download -d retailrocket/ecommerce-dataset -f events.csv -p data/retailrocket`
   and unzip it to `data/retailrocket/events.csv`.
5. Run `scripts/download_data.sh --check`.

## CIKM Cup 2016 Track 1 (cross-device entity linking)

- **Source.** https://competitions.codalab.org/competitions/11171 (data link on the "Get data" page, a public Google Drive folder, updated 2021-10-14). File used: data-train-dca.zip, 890,031,222 bytes.
- **Licence.** None stated on the challenge page. The page describes the data as fully anonymised and released for research. This repository does not redistribute it.
- **Used for.** Measuring how often people change browser between visits (folder device_switching/).
