#!/usr/bin/env python3
import sys, csv, statistics

fn, band, merge_hz, stamp = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
THRESH = 10.0                      # dB above the median floor
IGNORE = [(144.0e6, 8e3), (446.399e6, 10e3), (432.0016e6, 15e3), (172.805e6, 15e3)]      # (center Hz, +/- Hz): known dongle spurs

vals = {}
for r in csv.reader(open(fn)):
    if len(r) < 7:
        continue
    lo, step = float(r[2]), float(r[4])
    for i, v in enumerate(r[6:]):
        vals.setdefault(round(lo + i * step), []).append(float(v))
if not vals:
    sys.exit(0)

freqs = sorted(vals)
peak = {f: max(vals[f]) for f in freqs}
ordered = sorted(peak.values())
floor = ordered[len(ordered) // 10]   # 10th percentile: stays low in busy bands
limit = floor + THRESH

hits = []
for k in range(1, len(freqs) - 1):
    f, v = freqs[k], peak[freqs[k]]
    if v > limit and v >= peak[freqs[k - 1]] and v >= peak[freqs[k + 1]]:
        if not any(abs(f - c) <= w for c, w in IGNORE):
            hits.append((f, v))

merged = []
for f, v in hits:
    if merged and f - merged[-1][0] < merge_hz:
        if v > merged[-1][1]:
            merged[-1] = (f, v)
    else:
        merged.append((f, v))

print(f"{stamp},{band},FLOOR,{floor:.1f},0,0")
for f, v in merged:
    passes = vals[f]
    duty = 100.0 * sum(1 for x in passes if x > limit) / len(passes)
    print(f"{stamp},{band},{f/1e6:.4f},{v:.1f},{v-floor:.1f},{duty:.0f}")
