cd ~/sdr
ls -la peaks_flowerpot_2026-11-18.csv peaks_discone_2026-11-19.csv
head -2 peaks_discone_2026-11-19.csv
python3 - <<'EOF'
import csv
from collections import defaultdict
FP, DC = 'peaks_flowerpot_2026-11-18.csv', 'peaks_discone_2026-11-19.csv'
hdr = open(FP).readline().strip().split(',')
print('flowerpot header:', hdr)
for fn in (FP, DC):
    lines = open(fn).read().splitlines()
    has_hdr = lines[0].split(',')[0] == 'time'
    rows = list(csv.DictReader(lines if has_hdr else [','.join(hdr)] + lines))
    if not has_hdr:
        print(f'NOTE: {fn} has no header row; used the flowerpot header')
    scans = defaultdict(set)
    for r in rows:
        scans[r['band']].add(r['time'])
    allt = sorted({t for v in scans.values() for t in v})
    days = sorted({t[:10] for t in allt})
    print(f"\n{fn}: {len(rows)} rows | {allt[0]} -> {allt[-1]}")
    print('  days covered:', len(days), days[:3], '...' if len(days) > 3 else '')
    print('  scans per band:', {k: len(v) for k, v in sorted(scans.items())})
EOF
