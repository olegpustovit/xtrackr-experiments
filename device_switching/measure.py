"""Measure how often a person changes device or browser between visits.

Data: CIKM Cup 2016 Track 1 (Cross-Device Entity Linking), training part.
train.csv lists pairs of browser IDs (userIDs) that the data provider knows
belong to the same person (from a login shared across a mobile and a web app).
facts.json lists the timestamped page views of each browser ID.

Method:
1. Group browser IDs into people: connected components of the pairs.
2. For each person, merge the page views of all their browser IDs and sort
   them by time.
3. Split each browser ID's page views into visits: a new visit starts after
   a gap of at least GAP minutes (30, as in the main simulation).
4. Order all of a person's visits by start time. For every visit after the
   first, record whether it is on a different browser ID than the visit
   before. The share of such visits is the per-visit switch probability.

Run: python3 -I measure.py <path to data-train-dca.zip>
"""
import json, sys, zipfile, collections, statistics, random

GAPS = [15, 30, 60]
zpath = sys.argv[1]
z = zipfile.ZipFile(zpath)

parent = {}
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
def union(a, b):
    for x in (a, b):
        parent.setdefault(x, x)
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[ra] = rb

with z.open('train.csv') as f:
    for line in f:
        a, b = line.decode().strip().split(',')
        union(a, b)
person = {u: find(u) for u in parent}
size = collections.Counter(person.values())

times = {}
with z.open('facts.json') as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        d = json.loads(line)
        u = d['uid']
        if u in person:
            times[u] = sorted(e['ts'] for e in d['facts'])

people = collections.defaultdict(list)
for u, p in person.items():
    if u in times:
        people[p].append(u)

out = {'browser_ids_in_pairs': len(person), 'people': len(size),
       'browser_ids_per_person': dict(sorted(collections.Counter(size.values()).items())[:10]),
       'browser_ids_with_page_views': len(times), 'by_gap': {}}
for gap in GAPS:
    g = gap * 60 * 1000
    switches = visits_after_first = 0
    per_person = []
    span_days = []
    for p, uids in people.items():
        if len(uids) < 2:
            continue
        starts = []
        for u in uids:
            ts = times[u]
            prev = None
            for t in ts:
                if prev is None or t - prev >= g:
                    starts.append((t, u))
                prev = t
        starts.sort()
        s = sum(1 for i in range(1, len(starts)) if starts[i][1] != starts[i-1][1])
        n = len(starts) - 1
        if n > 0:
            switches += s; visits_after_first += n
            per_person.append(s / n)
            span_days.append((starts[-1][0] - starts[0][0]) / 86400000)
    out['by_gap'][gap] = {
        'people_with_2plus_ids_and_views': len(per_person),
        'visits_after_first': visits_after_first,
        'switch_probability_pooled': switches / visits_after_first,
        'switch_probability_median_person': statistics.median(per_person),
        'switch_probability_p25_p75_person': [statistics.quantiles(per_person, n=4)[0], statistics.quantiles(per_person, n=4)[2]],
        'observed_days_median': statistics.median(span_days),
    }
json.dump(out, open('results/switching.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
