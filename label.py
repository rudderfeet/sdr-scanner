#!/usr/bin/env python3
import sys, csv, re, os
fn = sys.argv[1] if len(sys.argv) > 1 else 'Radio_Reference_ids.csv'
TOL = 0.0051                      # MHz; peaks.csv rounds to 0.01
MAXHITS = 3
NEAR = float(os.environ.get('NEAR_KHZ', '0')) / 1000

def load(fn):
    txt = open(fn, newline='', encoding='utf-8-sig').read()
    first = txt.split('\n', 1)[0]
    delim = '\t' if first.count('\t') > first.count(',') else ','
    out = []
    for r in csv.DictReader(txt.splitlines(), delimiter=delim):
        try:
            f = float((r.get('Frequency Output') or '').strip())
        except ValueError:
            continue
        who = ' / '.join(x.strip() for x in (r.get('Alpha Tag'), r.get('Agency/Category'), r.get('Description')) if x and x.strip())
        out.append((f, who))
    return out

labels = load(fn)
num = re.compile(r'^\s*(\d{3}\.\d{2})\s')
real = hits = 0
for line in sys.stdin:
    line = line.rstrip('\n')
    m = num.match(line)
    hit = ''
    if m and 'GHOST?' not in line:
        real += 1
        f = float(m.group(1))
        near = list(dict.fromkeys(w for lf, w in labels if abs(lf - f) <= TOL))
        tag = ''
        if not near and NEAR:
            nn = sorted((abs(lf - f), w) for lf, w in labels if abs(lf - f) <= NEAR)
            near = list(dict.fromkeys(f"{w} [{d*1000:.1f}k]" for d, w in nn))
            tag = '~'
        if near:
            hits += 1
            extra = f" (+{len(near) - MAXHITS} more)" if len(near) > MAXHITS else ''
            hit = ' | ' + tag + '; '.join(near[:MAXHITS]) + extra
    print(line + hit)
sys.stderr.write(f"{real} real rows, {hits} labeled, {real - hits} unlabeled ({len(labels)} table rows)\n")
