#!/usr/bin/env python3
# usage: python3 mkchirp.py [START_TIME]   (default: clean discone data from 2026-11-19T20:00)
import sys, os, re, csv, subprocess, tempfile, bisect, shutil
START = sys.argv[1] if len(sys.argv) > 1 else '2026-11-19T20:00'
RR = 'Radio_Reference_ids.csv'
POWER = '50W'                    # set to match your CHIRP export (e.g. '5.0W') if import wants it
MAXROWS, NAMELEN, MIN_SCANS = 198, 8, 3
MIN_SEEN = {'airband': 10.0, 'twometer': 1.0}; DEFAULT_SEEN = 5.0
CFG = {  # band: (mode, snap grid MHz, step kHz)
 'airband': ('AM', .025, 25.0), 'twometer': ('FM', .0125, 12.5), 'vhf_hi': ('NFM', .0125, 12.5),
 'uhf_ham': ('NFM', .0125, 12.5), 'lmr_450': ('NFM', .0125, 12.5), 'lmr_463': ('NFM', .0125, 12.5),
 'gmrs462': ('NFM', .0125, 12.5), 'gmrs467': ('NFM', .0125, 12.5)}
EXCLUDE = {152.96, 145.37, 145.01, 172.81, 432.00, 144.00, 446.40}   # digital/packet and dongle spurs
NOAA = [162.400, 162.425, 162.450, 162.475, 162.500, 162.525, 162.550]
GMRS = {}                       # official FRS/GMRS channels
for i in range(7):  GMRS[f"{462.5625 + .025*i:.4f}"] = i + 1
for i in range(7):  GMRS[f"{467.5625 + .025*i:.4f}"] = i + 8
for i in range(8):  GMRS[f"{462.5500 + .025*i:.4f}"] = i + 15
HDR = "Location,Name,Frequency,Duplex,Offset,Tone,rToneFreq,cToneFreq,DtcsCode,DtcsPolarity,RxDtcsCode,CrossMode,Mode,TStep,Skip,Power,Comment,URCALL,RPT1CALL,RPT2CALL,DVCODE".split(',')

# 1. clean window -> temp file; remember date span
tmp = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False)
first = last = None
for i, line in enumerate(open(PEAKS := 'peaks.csv')):
    if i == 0 or line[:16] >= START:
        tmp.write(line)
        if i: first = first or line[:10]; last = line[:10]
tmp.close()
from datetime import date
days = (date.fromisoformat(last) - date.fromisoformat(first)).days + 1

# 2. run report.py on it and parse the rows
out = subprocess.run(['python3', 'report.py', tmp.name, '2000', str(MIN_SCANS)], capture_output=True, text=True).stdout
os.unlink(tmp.name)
pat = re.compile(r'^\s*(\d{3}\.\d{2})\s+(\d+)\s+(\d+)%\s+(\d+)%\s+(-?[\d.]+)\s+(\d+)%\s+(\d+)%\s+(.*)$')
cand = {b: [] for b in CFG}; stats = {b: dict(rows=0, copies=0, excl=0, low=0) for b in CFG}
band = None
for line in out.splitlines():
    if line.startswith('==='): band = line.split()[1].rstrip(':'); continue
    m = pat.match(line)
    if not m or band not in CFG: continue
    f, n, seen, duty = float(m[1]), int(m[2]), int(m[3]), int(m[4]); rest = m[8]
    s = stats[band]; s['rows'] += 1
    if 'GHOST?' in rest: s['copies'] += 1; continue
    if f in EXCLUDE or (band == 'uhf_ham' and 433.0 <= f <= 434.8): s['excl'] += 1; continue
    if seen < MIN_SEEN.get(band, DEFAULT_SEEN): s['low'] += 1; continue
    cand[band].append((f, seen, duty, rest))

# 3. RadioReference table (personal files only)
rrf, rrw = [], []
if os.path.exists(RR):
    txt = open(RR, newline='', encoding='utf-8-sig').read()
    d = '\t' if txt.split('\n', 1)[0].count('\t') > txt.split('\n', 1)[0].count(',') else ','
    rows = []
    for r in csv.DictReader(txt.splitlines(), delimiter=d):
        try: rows.append((float(r['Frequency Output']), (r.get('Alpha Tag') or '').strip(), ' / '.join(x.strip() for x in (r.get('Agency/Category'), r.get('Description')) if x and x.strip())))
        except (ValueError, KeyError, TypeError): pass
    rows.sort(); rrf = [r[0] for r in rows]; rrw = rows
def rr_near(f, tol):
    lo, hi = bisect.bisect_left(rrf, f - tol), bisect.bisect_right(rrf, f + tol)
    return sorted(rrw[lo:hi], key=lambda r: abs(r[0] - f))

def snap(b, f):
    if b in ('gmrs462', 'gmrs467'):
        best = min(GMRS, key=lambda k: abs(float(k) - f))
        if abs(float(best) - f) <= .0075: return float(best), GMRS[best]
    if b == 'vhf_hi' and 162.35 <= f <= 162.6:
        return min(NOAA, key=lambda k: abs(k - f)), 'WX'
    g = CFG[b][1]; return round(round(f / g) * g, 4), None
def short(f): return f"{f:.4f}".rstrip('0').rstrip('.')

# 4. write files
for d in ('shareable', 'personal'):
    shutil.rmtree(f'chirp/{d}', ignore_errors=True); os.makedirs(f'chirp/{d}')
os.chmod('chirp/personal', 0o700)
def write(path, rows):
    with open(path, 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(HDR)
        for i, r in enumerate(rows): w.writerow([i] + r)
for b, lst in cand.items():
    mode, grid, step = CFG[b]
    merged = {}
    for f, seen, duty, rest in lst:
        sf, tag = snap(b, f)
        o = merged.get(sf)
        if o is None or seen > o['seen']: merged[sf] = dict(seen=seen, duty=duty, tag=tag, rest=rest, f=f)
    items = sorted(merged.items(), key=lambda kv: -kv[1]['seen'])[:MAXROWS]
    items.sort()
    share, pers = [], []
    for sf, v in items:
        if v['tag'] == 'WX': name = f"WX{sf:.2f}"[:NAMELEN]
        elif isinstance(v['tag'], int): name = f"GMRS{v['tag']:02d}"
        else: name = short(sf)[:NAMELEN]
        note = f"seen {v['seen']}% of scans, avg duty {v['duty']}%, {days}d of data"
        if 'ALWAYS-ON' in v['rest']: note += ', continuous carrier'
        if 'GHOST+REAL' in v['rest']: note += ', may partly be a receiver copy'
        note += ', RX only, freq approx'
        tail = [mode, f"{step:g}", '', POWER]
        base = ['5.000000', '', '88.5', '88.5', '23', 'NN', '23', 'Tone->Tone']
        share.append([name, f"{sf:.6f}", ''] + base + tail[:1] + tail[1:] + [note, '', '', '', ''])
        # personal: RadioReference alpha tag when a table entry is within 5 kHz, "~" note when within 10 kHz
        hit = rr_near(v['f'], .0051); near = [] if hit else rr_near(v['f'], .0101)
        pname, pfreq, pnote = name, sf, note
        if hit:
            pname = (hit[0][1] or name)[:NAMELEN]; pfreq = hit[0][0]
            pnote = ' | '.join(dict.fromkeys(f"{h[1]} {h[2]}".strip() for h in hit[:3])) + ' || ' + note
        elif near:
            pnote = '~ possible: ' + ' | '.join(dict.fromkeys(f"{h[1]} {h[2]}".strip() for h in near[:2])) + ' || ' + note
        pers.append([pname, f"{pfreq:.6f}", ''] + base + tail[:1] + tail[1:] + [pnote, '', '', '', ''])
    write(f'chirp/shareable/{b}.csv', share); write(f'chirp/personal/{b}.csv', pers)
    s = stats[b]
    print(f"{b:9} report rows {s['rows']:3} | copies dropped {s['copies']:3} | excluded {s['excl']:2} | below threshold {s['low']:3} | written {len(share):3}")
open('chirp/shareable/README.txt', 'w').write(
 f"Receive-only starter channels from a Columbus, Ohio SDR scanner (discone antenna), {first} to {last} ({days} days).\n"
 "Built only from the scanner's own observations; no third-party database is used. Frequencies are approximate (+/- 5 kHz) and snapped to the nearest standard channel step.\n"
 "No CTCSS/DCS tones are set. Digital signals (DMR, P25, packet), receiver artifacts and ISM devices are left out, but a few receiver copies of strong signals may remain.\n"
 "Transmitting requires the appropriate license for each band and service; these files are for listening. Not legal advice.\n")
