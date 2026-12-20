# How often do people change browser between visits?

The simulation in Question 1 needs one value that decides how much FPTA adds over a plain server-set cookie: how often a shopper continues on a different browser or device. No published study gives this per visit. Here we measure it on public data.

## Data

CIKM Cup 2016 Track 1, Cross-Device Entity Linking Challenge (https://competitions.codalab.org/competitions/11171). Data provider: Data Centric Alliance (DCA). Training part only (`data-train-dca.zip`, 890,031,222 bytes, SHA-256 `3eb90ac579e8e61a475247dfeddf84d3a7bc49ff659bda747bde495b68db18fc`).

- `train.csv` lists 506136 pairs of browser IDs that belong to the same person. The organisers say the link comes from the person logging in to both a mobile app and a website of the same company.
- `facts.json` lists the timestamped page views of each browser ID, across many websites.
- The challenge page states no licence for the data. It describes the data as anonymised and released for research.

## Method

1. Group browser IDs into people, using the pairs.
2. Split each browser ID's page views into visits. A new visit starts after 15, 30 or 60 minutes without a page view.
3. Put all visits of a person in time order. For every visit after the first, record whether it is on a different browser ID from the visit before.
4. The share of such visits is the chance of a browser switch per visit.

Command: `python3 -I measure.py ../data/cikm2016/data-train-dca.zip`. Run time: about 5 minutes on a laptop.

## Result

60001 people with at least two browser IDs and page views; 4358270 visits after their first; median observed period 26 days.

| New visit after | Chance of a switch per visit (all visits) | Median person | Middle half of people |
|---|---|---|---|
| 15 minutes | 18.0% | 15.1% | 8.7% to 25.0% |
| 30 minutes | 20.7% | 18.2% | 10.5% to 29.2% |
| 60 minutes | 23.8% | 22.2% | 12.6% to 35.0% |

## Limitations

- **Only people already known to use two or more browser IDs.** The data cannot tell what share of all people do. The value applies to multi-browser shoppers only; the share of such shoppers is a separate assumption.
- **Browsing across many websites, not visits to one shop.** A person may switch device more or less often within one shop.
- **One data provider, 2016.** Device habits may have changed since.
- **The link between browser IDs comes from a login**, so people who never log in anywhere are missing.
