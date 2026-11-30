import sys, csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

fn, out = sys.argv[1], sys.argv[2]
fmin = float(sys.argv[3]) * 1e6 if len(sys.argv) > 3 else None
fmax = float(sys.argv[4]) * 1e6 if len(sys.argv) > 4 else None

rows = {}
step = None
f0 = None
f1 = None
for r in csv.reader(open(fn)):
    lo, hi, st = float(r[2]), float(r[3]), float(r[4])
    step = step or st
    f0 = lo if f0 is None else min(f0, lo)
    f1 = hi if f1 is None else max(f1, hi)
    vals = np.array(r[6:], dtype=float)
    rows.setdefault(r[0] + ' ' + r[1], []).append((lo, vals))

nbins = int(round((f1 - f0) / step)) + 1
grid = np.full((len(rows), nbins), np.nan)
for t, (ts, hops) in enumerate(rows.items()):
    for lo, vals in hops:
        i = int(round((lo - f0) / step))
        n = min(len(vals), nbins - i)
        grid[t, i:i + n] = vals[:n]

freqs = (f0 + step * np.arange(nbins)) / 1e6
lo_i = 0 if fmin is None else int(np.searchsorted(freqs, fmin / 1e6))
hi_i = nbins if fmax is None else int(np.searchsorted(freqs, fmax / 1e6))
freqs, grid = freqs[lo_i:hi_i], grid[:, lo_i:hi_i]

fig, (a1, a2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True,
                             gridspec_kw={'height_ratios': [1, 2]})
a1.plot(freqs, np.nanmax(grid, axis=0), lw=0.6)
a1.set_ylabel('Max hold (dB)')
a1.grid(alpha=0.3)
im = a2.imshow(grid, aspect='auto', origin='upper', cmap='viridis',
               extent=[freqs[0], freqs[-1], grid.shape[0], 0])
a2.set_xlabel('MHz')
a2.set_ylabel('Sweep pass (time, down)')
fig.colorbar(im, ax=[a1, a2], label='dB', pad=0.01)
fig.savefig(out, dpi=130, bbox_inches='tight')
print(f'{grid.shape[0]} passes, {freqs[0]:.3f}-{freqs[-1]:.3f} MHz -> {out}')