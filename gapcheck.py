#!/usr/bin/env python3
import sys, re, csv
from statistics import median
from collections import defaultdict
band = sys.argv[1]
pat = re.compile(r'^\s*(\d+\.\d\d)\s.*?(GHOST(?:\+REAL)?\?) of (\d+\.\d\d)')
pairs, on = [], False
for line in sys.stdin:
    if line.startswith('==='):
        on = line.split()[1].rstrip(':') == band
        continue
    m = pat.match(line)
    if on and m:
        pairs.append((float(m.group(1)), float(m.group(3)), m.group(2)))
d = defaultdict(dict)
for r in csv.DictReader(open('peaks.csv')):
    if r['band'] != band or r['freq_mhz'] == 'FLOOR': continue
    f = round(float(r['freq_mhz']) * 100) / 100
    d[r['time']][f] = max(float(r['over_floor_db']), d[r['time']].get(f, -99))
print(f"{'copy':>7} {'source':>7} {'tag':<12} {'copyN':>5} {'both':>5} {'solo':>5} {'gap min/med/max':>18} {'spread':>6}  verdict")
for c, s, tag in sorted(pairs, key=lambda x: (x[1], x[0])):
    cs = [t for t in d if c in d[t]]
    both = [t for t in cs if s in d[t]]
    if len(both) < 3: continue
    g = [d[t][s] - d[t][c] for t in both]
    solo = len(cs) - len(both)
    spread = max(g) - min(g)
    ok = solo <= 0.1 * len(cs) and spread <= 8
    print(f"{c:7.2f} {s:7.2f} {tag:<12} {len(cs):5d} {len(both):5d} {solo:5d} {min(g):6.1f}/{median(g):5.1f}/{max(g):5.1f} {spread:6.1f}  {'copy-like' if ok else 'CHECK'}")
