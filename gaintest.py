#!/usr/bin/env python3
import sys, csv
from collections import defaultdict
from statistics import median
FN = sys.argv[1] if len(sys.argv) > 1 else 'peaks_g30.csv'
ALL = sys.argv[2] if len(sys.argv) > 2 else 'peaks_discone_2026-11-19.csv'
CUT = '2026-11-19T17:30'
BANDS = ('lmr_450', 'lmr_463')
def load(fn, lo=None, hi=None):
    d = defaultdict(lambda: defaultdict(dict)); fl = defaultdict(list)
    for r in csv.DictReader(open(fn)):
        t = r['time']
        if lo and t < lo: continue
        if hi and t >= hi: continue
        if r['band'] not in BANDS: continue
        pk = float(r['peak_db'])
        if r['freq_mhz'] == 'FLOOR': fl[r['band']].append(pk); continue
        f = round(float(r['freq_mhz']) * 100) / 100
        o = d[r['band']][f].get(t); d[r['band']][f][t] = pk if o is None else max(pk, o)
    return d, fl
d40, f40 = load(ALL, hi=CUT)
d30, f30 = load(FN, lo=CUT)
n30 = {b: len({t for v in d30[b].values() for t in v}) for b in BANDS}
print("g30 scans with peaks:", n30)
for b in BANDS:
    fl40, fl30 = median(f40[b]), median(f30[b])
    print(f"\n=== {b}: floor g40 {fl40:.1f}  g30 {fl30:.1f}  change {fl30-fl40:+.1f} dB ===")
    print(f"{'MHz':>8} {'seen40':>7} {'seen30':>7} {'pk40':>7} {'pk30':>7} {'dPk':>6} {'ov40':>6} {'ov30':>6}  verdict")
    n40 = len({t for v in d40[b].values() for t in v})
    rows = []
    for f in set(d40[b]) | set(d30[b]):
        a, c = d40[b].get(f, {}), d30[b].get(f, {})
        if len(a) < 0.5 * n40 and len(c) < 2: continue
        if len(a) < 5: continue
        rows.append(f)
    for f in sorted(rows):
        a, c = d40[b][f], d30[b].get(f, {})
        p40 = median(a.values())
        if c:
            p30 = median(c.values()); dp = p30 - p40
            ov40, ov30 = p40 - fl40, p30 - fl30
            if len(c) < 0.5 * n30[b]: v = 'mostly gone'
            elif dp <= -8: v = 'linear'
            elif dp >= -5: v = 'COMPRESSED?'
            else: v = 'partial'
            print(f"{f:8.2f} {len(a)*100//max(n40,1):6d}% {len(c)*100//max(n30[b],1):6d}% {p40:7.1f} {p30:7.1f} {dp:+6.1f} {ov40:6.1f} {ov30:6.1f}  {v}")
        else:
            print(f"{f:8.2f} {len(a)*100//max(n40,1):6d}% {0:6d}% {p40:7.1f} {'-':>7} {'-':>6} {p40-fl40:6.1f} {'-':>6}  gone at g30")
