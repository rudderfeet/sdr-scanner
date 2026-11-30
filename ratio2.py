import csv, sys
from statistics import median
from collections import defaultdict
src = float(sys.argv[1]); cps = [float(x) for x in sys.argv[2:]]
d = defaultdict(dict)
for r in csv.DictReader(open('peaks.csv')):
    if r['band'] != 'vhf_hi' or r['freq_mhz'] == 'FLOOR': continue
    f = round(float(r['freq_mhz']) * 100) / 100
    if f == src or f in cps:
        o = float(r['over_floor_db'])
        d[r['time']][f] = max(o, d[r['time']].get(f, -99))
print(f"source {src:.2f} seen in {sum(1 for t in d if src in d[t])} scans")
for c in cps:
    both = [d[t][src] - d[t][c] for t in d if src in d[t] and c in d[t]]
    only = sum(1 for t in d if c in d[t] and src not in d[t])
    if both:
        print(f"{c:.2f}: with source {len(both)}, without source {only}; "
              f"gap min/median/max {min(both):.1f}/{median(both):.1f}/{max(both):.1f}")
    else:
        print(f"{c:.2f}: never seen with source ({only} scans without)")
