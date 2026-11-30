#!/usr/bin/env python3
import sys, csv
from collections import defaultdict

fn = sys.argv[1]
thr = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0   # dB above floor
top = int(sys.argv[3]) if len(sys.argv) > 3 else 40

mx, sm, cnt = {}, defaultdict(float), defaultdict(int)
sweeps = 0
for row in csv.reader(open(fn)):
    if len(row) < 7:
        continue
    try:
        lo, step = float(row[2]), float(row[4])
        vals = [float(v) for v in row[6:] if v.strip()]
    except ValueError:
        continue
    sweeps += 1
    for i, v in enumerate(vals):
        if v != v:
            continue
        k = round(lo + i * step)
        mx[k] = max(mx.get(k, v), v)
        sm[k] += v
        cnt[k] += 1

freqs = sorted(mx)
if not freqs:
    sys.exit("no data parsed from " + fn)
mean = {k: sm[k] / cnt[k] for k in freqs}
srt = sorted(mean.values())
floor = srt[len(srt) // 10]
print(f"{fn}: {len(freqs)} bins, {sweeps} rows, floor {floor:.1f} dB, "
      f"band {freqs[0]/1e6:.3f}-{freqs[-1]/1e6:.3f} MHz")

hits = []
for i, k in enumerate(freqs):
    m = mean[k]
    if m - floor < thr:
        continue
    left = mean[freqs[i - 1]] if i > 0 else -999
    right = mean[freqs[i + 1]] if i < len(freqs) - 1 else -999
    if m >= left and m >= right:
        hits.append((m - floor, k))
hits.sort(reverse=True)
print(f"{'MHz':>10} {'meanOver':>9} {'maxOver':>8}")
for over, k in hits[:top]:
    print(f"{k/1e6:10.3f} {over:9.1f} {mx[k]-floor:8.1f}")
if not hits:
    print(f"(nothing more than {thr:g} dB above floor)")
