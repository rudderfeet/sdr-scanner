import csv
from collections import defaultdict
d = defaultdict(dict)
for r in csv.DictReader(open('peaks.csv')):
    if r['band'] != 'vhf_hi' or r['freq_mhz'] == 'FLOOR': continue
    f = round(float(r['freq_mhz']) * 100) / 100
    if f in (162.55, 168.00, 161.68):
        d[r['time']][f] = max(float(r['over_floor_db']), d[r['time']].get(f, -99))
for c in (161.68, 168.00):
    p = [(v[162.55], v[c]) for v in d.values() if 162.55 in v and c in v]
    n = len(p); mx = sum(a for a, _ in p)/n; my = sum(b for _, b in p)/n
    sxx = sum((a-mx)**2 for a, _ in p); syy = sum((b-my)**2 for _, b in p)
    sxy = sum((a-mx)*(b-my) for a, b in p)
    print(f"{c}: n={n} source sd {sxx/n:.2f}^0.5, copy sd {syy/n:.2f}^0.5, "
          f"slope {sxy/sxx:.2f}, corr {sxy/(sxx*syy)**0.5:.2f}")
