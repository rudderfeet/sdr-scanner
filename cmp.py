import csv, sys
from statistics import median
from collections import defaultdict
band, src = sys.argv[1], float(sys.argv[2]); cps = [float(x) for x in sys.argv[3:]]
d = defaultdict(dict)
for r in csv.DictReader(open('peaks.csv')):
    if r['band'] != band or r['freq_mhz'] == 'FLOOR': continue
    f = round(float(r['freq_mhz']) * 100) / 100
    d[r['time']][f] = max(float(r['over_floor_db']), d[r['time']].get(f, -99))
ns = sum(1 for t in d if src in d[t])
print(f"source {src:.2f}: seen in {ns} scans")
for c in cps:
    p = [(v[src], v[c]) for v in d.values() if src in v and c in v]
    nc = sum(1 for v in d.values() if c in v)
    if len(p) < 5: print(f"{c:.2f}: seen {nc}, shared {len(p)} (too few)"); continue
    g = [a - b for a, b in p]; n = len(p)
    mx, my = sum(a for a, _ in p)/n, sum(b for _, b in p)/n
    sxx = sum((a-mx)**2 for a, _ in p); syy = sum((b-my)**2 for _, b in p); sxy = sum((a-mx)*(b-my) for a, b in p)
    cor = f"slope {sxy/sxx:.2f} corr {sxy/(sxx*syy)**.5:.2f}" if sxx > 0 and syy > 0 else "no variance"
    print(f"{c:.2f}: seen {nc}, shared {n}, without source {nc-n}; gap min/med/max {min(g):.1f}/{median(g):.1f}/{max(g):.1f}; {cor}")
