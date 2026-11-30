import csv, sys
from statistics import median
from collections import defaultdict
band = sys.argv[1]; targets = [float(x) for x in sys.argv[2:]]
fs = defaultdict(dict)
for r in csv.DictReader(open('peaks.csv')):
    if r['band'] != band or r['freq_mhz'] == 'FLOOR': continue
    f = round(float(r['freq_mhz']) * 100) / 100
    o = float(r['over_floor_db'])
    fs[f][r['time']] = max(o, fs[f].get(r['time'], -99))
for t in targets:
    n = len(fs[t]); print(f"\n{t:.2f}: seen in {n} scans")
    for off in (-2.4, -1.2, 1.2, 2.4):
        for q in sorted(fs):
            if abs(q - (t + off)) > 0.015: continue
            sh = [s for s in fs[t] if s in fs[q]]
            if len(sh) < 5: continue
            g = [fs[q][s] - fs[t][s] for s in sh]
            print(f"  {off:+.1f} MHz -> {q:.2f}: shared {len(sh)}, partner minus target dB min/med/max {min(g):.1f}/{median(g):.1f}/{max(g):.1f}")
