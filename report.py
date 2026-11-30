#!/usr/bin/env python3
import sys, csv
from collections import defaultdict
from datetime import datetime
from statistics import median

fn = sys.argv[1] if len(sys.argv) > 1 else 'peaks.csv'
TOP = int(sys.argv[2]) if len(sys.argv) > 2 else 15
MIN_SCANS = int(sys.argv[3]) if len(sys.argv) > 3 else 3

SPURS = {('twometer', 144.0), ('uhf_ham', 446.4), ('vhf_hi', 172.81), ('uhf_ham', 432.0)}
OFFSETS = {'twometer': (-2.4, -1.2, 1.2, 2.4), 'lmr_450': (-2.4, -1.2, 1.2, 2.4), 'vhf_hi': tuple(s*k*0.4365 for k in range(2,7) for s in (1,-1))}
GHOST_BANDS = set(OFFSETS)
FORCED = {('lmr_450', 453.31): 455.71, ('lmr_450', 452.11): 455.71}
TOL = 0.03
MIN_GAP = 12.0                           # partner must be this much stronger (dB)
SLACK = 6.0                              # dB above the learned ghost level = real traffic on top
MIN_PAIR = 3                             # co-occurrences before a pair is trusted
MIN_HOUR_SCANS = 6
HOUR_SPREAD = 0.40
CLUSTER_STEP = 0.0105                    # adjacent 10 kHz buckets only
CLUSTER_MIN = 5
STEP_BY_BAND = {'uhf_ham': 0.035}

scans = defaultdict(set)
per_scan = defaultdict(lambda: defaultdict(dict))   # band -> stamp -> freq -> (over, duty)
for r in csv.DictReader(open(fn)):
    band, stamp = r['band'], r['time']
    scans[band].add(stamp)
    if r['freq_mhz'] == 'FLOOR':
        continue
    f = round(float(r['freq_mhz']) * 100) / 100
    if (band, f) in SPURS: continue
    over, duty = float(r['over_floor_db']), float(r['duty_pct'])
    old = per_scan[band][stamp].get(f, (0.0, 0.0))
    per_scan[band][stamp][f] = (max(over, old[0]), max(duty, old[1]))

def offset_ok(band, g, f):
    return any(abs((g - f) - d) <= TOL for d in OFFSETS[band])

def hours_text(stamps, hour_scans):
    hc = defaultdict(int)
    for s in stamps:
        hc[datetime.fromisoformat(s).hour] += 1
    rate = {h: hc[h] / hour_scans[h] for h in hour_scans if hour_scans[h] >= MIN_HOUR_SCANS}
    if rate and max(rate.values()) - min(rate.values()) >= HOUR_SPREAD:
        best = sorted(rate, key=lambda h: -rate[h])[:3]
        return ",".join(f"{h:02d}({100*rate[h]:.0f}%)" for h in best)
    return "flat"

for band in sorted(scans):
    total = len(scans[band])
    hour_scans = defaultdict(int)
    for s in scans[band]:
        hour_scans[datetime.fromisoformat(s).hour] += 1
    seen = defaultdict(dict)                          # freq -> stamp -> (over, duty)
    for stamp, peaks in per_scan[band].items():
        for f, v in peaks.items():
            seen[f][stamp] = v

    gaps = defaultdict(list)                          # (ghost, partner) -> list of dB gaps
    if band in GHOST_BANDS:
        for stamp, peaks in per_scan[band].items():
            for f, (of_, _) in peaks.items():
                for g, (og, _) in peaks.items():
                    if g != f and offset_ok(band, g, f) and og - of_ >= MIN_GAP:
                        gaps[(f, g)].append(og - of_)

    rows = []
    for f, d in seen.items():
        n = len(d)
        if n < MIN_SCANS:
            continue
        ad = sum(v[1] for v in d.values()) / n
        mo = max(v[0] for v in d.values())
        pct = 100 * n / total
        gp = ep = 0.0
        note = ""
        partner = None
        if band in GHOST_BANDS:
            cands = [(len(v), g) for (ff, g), v in gaps.items() if ff == f and len(v) >= MIN_PAIR]
            if cands:
                _, g = max(cands)
                med = median(gaps[(f, g)])
                gh = ex = 0
                for s, (ov, _) in d.items():
                    pk = per_scan[band][s].get(g)
                    if pk is None:
                        continue                      # solo: partner absent, so treat as real
                    if pk[0] - ov >= MIN_GAP and ov <= pk[0] - med + SLACK:
                        gh += 1
                    else:
                        ex += 1
                gp, ep = 100 * gh / n, 100 * ex / n
                partner = g
                note = f"of {g:.2f} (-{med:.0f} dB)"
        if (band, f) in FORCED:
            partner = FORCED[(band, f)]; gp = 100.0; note = f"of {partner:.2f} (manual)"
        if partner and gp >= 80:
            tag = "GHOST?"
        elif partner and gp >= 40:
            tag = "GHOST+REAL?"
        elif pct >= 80 and ad >= 80:
            tag = "ALWAYS-ON"
        else:
            tag = ""
        rows.append(dict(f=f, label=f"{f:.2f}", n=n, pct=pct, ad=ad, mo=mo, gp=gp, ep=ep,
                         hrs=hours_text(d.keys(), hour_scans), tag=tag, note=note,
                         stamps=set(d.keys())))

    plain = sorted((r for r in rows if r['tag'] == ''), key=lambda r: r['f'])
    clusters, cur = [], []
    for r in plain:
        if cur and r['f'] - cur[-1]['f'] <= STEP_BY_BAND.get(band, CLUSTER_STEP):
            cur.append(r)
        else:
            if cur:
                clusters.append(cur)
            cur = [r]
    if cur:
        clusters.append(cur)
    out = [r for r in rows if r['tag'] != '']
    for c in clusters:
        if len(c) < CLUSTER_MIN:
            out.extend(c)
            continue
        stamps = set().union(*(r['stamps'] for r in c))
        pk = max(c, key=lambda r: r['mo'])
        out.append(dict(f=c[0]['f'], label=f"{c[0]['f']:.2f}-{c[-1]['f']:.2f}", n=len(stamps),
                        pct=100 * len(stamps) / total, ad=sum(r['ad'] for r in c) / len(c),
                        mo=pk['mo'], gp=0.0, ep=0.0, hrs=hours_text(stamps, hour_scans),
                        tag='CLUSTER', note=f"{len(c)} bins, peak {pk['f']:.2f}", stamps=stamps))

    regular = sorted((r for r in out if not r['tag'].startswith('GHOST')),
                     key=lambda r: (-r['n'], -r['ad']))
    ghosts = sorted((r for r in out if r['tag'].startswith('GHOST')),
                    key=lambda r: (-r['n'], -r['ad']))
    print(f"\n=== {band}: {total} scans, {len(out)} rows (frequencies seen in >= {MIN_SCANS}) ===")
    print(f"{'MHz':>13} {'scans':>6} {'seen%':>6} {'avgDuty':>8} {'maxOver':>8} {'ghost%':>7} {'extra%':>7}  {'hours':<28} tag / note")
    for r in regular[:TOP] + ghosts:
        print(f"{r['label']:>13} {r['n']:6d} {r['pct']:5.0f}% {r['ad']:7.0f}% {r['mo']:7.1f} "
              f"{r['gp']:6.0f}% {r['ep']:6.0f}%  {r['hrs']:<28} {r['tag']} {r['note']}")
