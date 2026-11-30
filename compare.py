#!/usr/bin/env python3
import sys, csv
from collections import defaultdict
from datetime import datetime, timedelta
from statistics import median

FP = sys.argv[1] if len(sys.argv) > 1 else 'peaks_flowerpot_2026-11-18.csv'
DC = sys.argv[2] if len(sys.argv) > 2 else 'peaks_discone_2026-11-19.csv'
DAYS = int(sys.argv[3]) if len(sys.argv) > 3 else 21      # flowerpot baseline window
MINSEEN = float(sys.argv[4]) if len(sys.argv) > 4 else 5.0  # % seen on either antenna to list
TOP = int(sys.argv[5]) if len(sys.argv) > 5 else 25
SPURS = [('vhf_hi', 172.81), ('vhf_hi', 172.80), ('uhf_ham', 432.0), ('twometer', 144.0), ('uhf_ham', 446.4)]

def read(fn):
    out = []
    for r in csv.DictReader(open(fn)):
        try:
            out.append((r['time'], r['band'], r['freq_mhz'], float(r['peak_db']), float(r['over_floor_db']), float(r['duty_pct'])))
        except (ValueError, KeyError):
            pass
    return out

def build(rows):
    scans = defaultdict(set); floor = defaultdict(list)
    per = defaultdict(lambda: defaultdict(dict)); npk = defaultdict(int)
    for t, b, f, pk, ov, du in rows:
        scans[b].add(t)
        if f == 'FLOOR':
            floor[b].append(pk); continue
        fr = round(float(f) * 100) / 100
        if any(b == sb and abs(fr - s) <= 0.015 for sb, s in SPURS):
            continue
        npk[b] += 1
        old = per[b][fr].get(t)
        per[b][fr][t] = (pk, du) if old is None else (max(pk, old[0]), max(du, old[1]))
    return scans, floor, per, npk

fp_all = read(FP); dc_rows = read(DC)
end = datetime.strptime(max(r[0][:10] for r in fp_all), '%Y-%m-%d')
start = (end - timedelta(days=DAYS)).strftime('%Y-%m-%d')
fp_rows = [r for r in fp_all if r[0][:10] >= start and datetime.strptime(r[0][:10], '%Y-%m-%d').weekday() < 5]
Sf, Ff, Pf, Nf = build(fp_rows)
Sd, Fd, Pd, Nd = build(dc_rows)
bands = sorted(set(Sf) | set(Sd))
print(f"Baseline: flowerpot weekdays {start} -> {end.date()} ({len(fp_rows)} rows). Discone: {dc_rows[0][0][:16]} -> {dc_rows[-1][0][:16]}")
print("Assumes the same rtl_power gain settings on both antennas.")

def pct(d, f, n): return 100 * len(d.get(f, {})) / n if n else 0.0
def mp(d, f):
    v = [x[0] for x in d.get(f, {}).values()]; return median(v) if v else None
def md(d, f):
    v = [x[1] for x in d.get(f, {}).values()]; return sum(v) / len(v) if v else None
def fm(x, w=6, p=1): return f"{x:{w}.{p}f}" if x is not None else ' ' * (w - 1) + '-'

print("\n=== 1. Band summary ===")
print(f"{'band':<9}{'fpScans':>8}{'dcScans':>8}{'fpPk/scan':>10}{'dcPk/scan':>10}{'fpFloor':>9}{'dcFloor':>9}{'dFloor':>8}")
floors = {}
for b in bands:
    nf, nd = len(Sf[b]), len(Sd[b])
    ff = median(Ff[b]) if Ff[b] else None; fd = median(Fd[b]) if Fd[b] else None
    floors[b] = (fd - ff) if ff is not None and fd is not None else None
    print(f"{b:<9}{nf:8d}{nd:8d}{Nf[b]/max(nf,1):10.1f}{Nd[b]/max(nd,1):10.1f}{fm(ff,9)}{fm(fd,9)}{fm(floors[b],8)}")

print(f"\n=== 2. Biggest changes in seen% (listed if seen >= {MINSEEN:g}% on either antenna) ===")
for b in bands:
    nf, nd = len(Sf[b]), len(Sd[b])
    rows = []
    for f in set(Pf[b]) | set(Pd[b]):
        a, c = pct(Pf[b], f, nf), pct(Pd[b], f, nd)
        if max(a, c) >= MINSEEN:
            rows.append((abs(c - a), f, a, c))
    rows.sort(reverse=True)
    print(f"\n-- {b} --  {'MHz':>8} {'fp%':>5} {'dc%':>5} {'fpDuty':>7} {'dcDuty':>7} {'fpPk':>7} {'dcPk':>7} {'dPk':>6}  flag")
    for _, f, a, c in rows[:TOP]:
        pf, pd_ = mp(Pf[b], f), mp(Pd[b], f)
        d = (pd_ - pf) if pf is not None and pd_ is not None else None
        flag = 'NEW' if a < 2 and c >= 10 else 'GONE' if a >= 10 and c < 2 else 'UP' if c - a >= 20 else 'DOWN' if a - c >= 20 else ''
        print(f"{'':>11}{f:8.2f} {a:5.0f} {c:5.0f} {fm(md(Pf[b],f),7,0)} {fm(md(Pd[b],f),7,0)} {fm(pf,7)} {fm(pd_,7)} {fm(d,6)}  {flag}")

print("\n=== 3. Steady carriers (seen >= 90% on both): signal-level change at the same gain ===")
for b in bands:
    nf, nd = len(Sf[b]), len(Sd[b])
    st = [f for f in Pd[b] if pct(Pd[b], f, nd) >= 90 and pct(Pf[b], f, nf) >= 90]
    ds = []
    for f in sorted(st):
        d = mp(Pd[b], f) - mp(Pf[b], f); ds.append(d)
        print(f"  {b:<9}{f:8.2f}  fpPk {mp(Pf[b],f):7.1f}  dcPk {mp(Pd[b],f):7.1f}  dPk {d:+6.1f}")
    if ds:
        fl = floors[b]
        print(f"  {b:<9}median dPk {median(ds):+.1f} dB over {len(ds)} carriers; floor change {fm(fl,0)} dB; "
              f"net SNR change about {median(ds)-fl:+.1f} dB" if fl is not None else f"  {b}: median dPk {median(ds):+.1f}")

print("\n=== 4. New frequencies: copies of a stronger signal, or independent? ===")
for b in bands:
    nf = len(Sf[b])
    new = [f for f in Pd[b] if len(Pd[b][f]) >= 3 and pct(Pf[b], f, nf) < 2]
    if not new: continue
    print(f"\n-- {b}: {len(new)} new --")
    for f in sorted(new):
        ts = set(Pd[b][f]); best = None
        for g, gd in Pd[b].items():
            if g == f or abs(g - f) < 0.2: continue
            sh = ts & set(gd)
            if len(sh) < 0.8 * len(ts): continue
            gaps = [gd[t][0] - Pd[b][f][t][0] for t in sh]
            if median(gaps) < 12: continue
            sp = max(gaps) - min(gaps)
            if sp <= 4 and (best is None or sp < best[0]):
                best = (sp, g, median(gaps), len(sh))
        what = (f"copy? of {best[1]:.2f} (offset {f-best[1]:+.2f} MHz, gap {best[2]:.0f} dB, spread {best[0]:.1f})"
                if best else "no strong partner: probably real")
        print(f"  {f:8.2f}  seen {len(ts):3d} scans  pk {mp(Pd[b], f):6.1f}  {what}")
