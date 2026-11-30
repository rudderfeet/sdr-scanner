import csv
from collections import defaultdict
fl = [152.42, 150.24, 153.30]
d = defaultdict(dict)
for r in csv.DictReader(open('peaks.csv')):
    if r['band'] != 'vhf_hi' or r['freq_mhz'] == 'FLOOR': continue
    f = round(float(r['freq_mhz']) * 100) / 100
    if f in fl:
        o, u = float(r['over_floor_db']), float(r['duty_pct'])
        old = d[r['time']].get(f, (-99, 0))
        d[r['time']][f] = (max(o, old[0]), max(u, old[1]))
rows = [t for t in sorted(d) if len(d[t]) == 3]
print(len(rows), "scans with all three")
for t in rows[:20]:
    a, b, c = (d[t][f] for f in fl)
    print(t, f"over {a[0]:.1f} {b[0]:.1f} {c[0]:.1f} | gap {a[0]-b[0]:.1f} {a[0]-c[0]:.1f} | duty {a[1]:.0f} {b[1]:.0f} {c[1]:.0f}")
