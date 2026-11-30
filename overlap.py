#!/usr/bin/env python3
import csv, sys
from collections import defaultdict
band = 'vhf_hi'
groups = {
 'A (36-scan trio)': [152.42, 150.24, 153.30],
 'B (afternoon pair)': [151.50, 157.68],
 'C (16% group)': [151.56, 151.65, 151.74, 152.04, 152.46],
}
seen = defaultdict(dict)   # freq -> stamp -> (over, duty)
for r in csv.DictReader(open('peaks.csv')):
    if r['band'] != band or r['freq_mhz'] == 'FLOOR': continue
    f = round(float(r['freq_mhz']) * 100) / 100
    seen[f][r['time']] = (float(r['over_floor_db']), float(r['duty_pct']))
for name, fl in groups.items():
    print(f"\n{name}")
    sets = {f: set(seen[f]) for f in fl}
    for f in fl:
        d = seen[f]
        duties = sorted({round(v[1]) for v in d.values()})
        print(f"  {f:.2f}: {len(d)} scans, duty values seen: {duties[:12]}")
    for i, a in enumerate(fl):
        for b in fl[i+1:]:
            u = len(sets[a] | sets[b]); n = len(sets[a] & sets[b])
            print(f"  {a:.2f} vs {b:.2f}: shared {n}, overlap {100*n/u:.0f}%")
