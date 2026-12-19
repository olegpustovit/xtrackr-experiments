# xtrackr-experiments

Experiments for the paper on the First-Party Tracking Algorithm (FPTA) and its open implementation, [xtrackr](https://github.com/olegpustovit/xtrackr).

This repository holds everything needed to repeat the results: the download scripts for the public datasets, every assumption with its source, the experiment code, and the result files behind each table and figure. The software itself lives in the xtrackr repository. The exact xtrackr version used is in `XTRACKR_VERSION`.

**Status: work in progress.** Results in this repository are not final until this line is removed.

## The three questions

| | Question | Folder |
|---|---|---|
| 1 | When a shopper comes back and buys, how often is the purchase connected to that shopper's first visit? | `q1_tracking_setups/` |
| 2 | After the cookie is gone, can the shop recognise a returning shopper only from the products they look at? | `q2_probabilistic_matching/` |
| 3 | How many more purchases are connected when the shop collects an exact identifier earlier? | `q3_earlier_identification/` |

A speed test of the software is in `q4_speed/`. It supports one paragraph of the paper and is not a research question.

Each folder has its own README with the method, the command, the expected run time and the result files.

## Run everything

```sh
make data      # download the public datasets and check their checksums
make all       # run all experiments and rebuild all tables and figures
```

## Layout

- `assumptions.json`: every assumed value, its tested range and its source.
- `data/`: downloaded datasets (not stored in git). See `data/README.md` for sources and licences.
- `scripts/`: dataset download scripts.
- `q*/`: one folder per question, with code and a `results/` folder.
- `tables/`, `figures/`: the tables and figures used in the paper, built from the result files.

## Words used here

- **Tracking setup**: one way of configuring tracking that we compare.
- **Deterministic matching**: linking two visits only when they share an exact identifier, such as the same cookie or email address.
- **Probabilistic matching**: guessing that two visits belong to one person because their behaviour is similar.
- **False match**: a purchase connected to the wrong person.
- **Missed match**: a purchase not connected to any earlier visit of the right person.

## Licence

MIT. The datasets have their own licences; see `data/README.md`.
