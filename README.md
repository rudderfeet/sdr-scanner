# SDR Scanner: Columbus, Ohio VHF/UHF Activity Survey

An unattended RTL-SDR scanner that sweeps eight VHF/UHF bands every 30 minutes, logs what it hears, filters out receiver artifacts, and turns the results into labeled reports and CHIRP channel files.

Owner: Scott (KE8SAU). Started 2026-09-29. Status: running; first club presentation 2026-12-01.

## Hardware and setup

| Item | Detail |
|---|---|
| Host | Raspberry Pi 3B+, hostname `sdr-scanner`, project folder `~/sdr` |
| Dongle | RTL-SDR Blog V4L (R820T tuner), RTL-SDR Blog driver fork built from source. DVB driver blacklisted in `/etc/modprobe.d/blacklist-rtl.conf` |
| Antenna now | Diamond D3000N discone (since 2026-11-18, about 5 ft higher than the old antenna, ~40 ft LMR-400) |
| Antenna before | Homemade 2 m "flowerpot", same style of feedline (data 2026-09-29 to 2026-11-16) |
| Schedule | cron: `0,30 * * * * sweep.sh` and `*/5 * * * * watchdog.sh` |

Antenna changes and gaps are noted in `antenna_log.txt` when remembered. If the discone is borrowed, comment out the sweep line in crontab (leave the watchdog), make sure `pgrep rtl_power` is empty, and reverse it afterward.

## How it works

1. **`sweep.sh`** runs `rtl_power` over eight bands back to back (band table at the top of the script: name | range | gain | merge Hz). A lock file (`.sweep.lock`) prevents overlap. Raw CSVs go in `raw/` and are gzipped, then deleted after 5 days.
2. **`summarize.py`** finds peaks above a noise floor (10th percentile) and appends them to **`peaks.csv`**. Known dongle spurs are skipped via its `IGNORE` list.
3. **`report.py`** summarizes `peaks.csv` per band (seen%, duty, hours pattern) and tags receiver copies (`GHOST?`), mixed rows (`GHOST+REAL?`), always-on carriers and clusters.
4. **`label.py` / `labelall.sh`** add private labels from a local licensed-data table (see Licensing).
5. **`mkchirp.py`** writes CHIRP CSV files per band into `chirp/shareable/` and `chirp/personal/`.
6. **`watchdog.sh`** kills stuck sweeps and reboots only if `rtl_power` cannot be killed (at most once per 6 hours); logs to `watchdog.log`.

### Bands (current gains)

| Band | Range | Gain |
|---|---|---|
| airband | 118-137 MHz | 15 |
| vhf_hi | 150-174 MHz | 20 |
| twometer | 144-148 MHz | 20 |
| uhf_ham | 420-450 MHz | 40 |
| lmr_450 | 450-462 MHz | **30** (was 40) |
| gmrs462 | 462.4-462.8 MHz | 40 |
| lmr_463 | 462.8-467.4 MHz | **30** (was 40) |
| gmrs467 | 467.4-467.8 MHz | 40 |

### `peaks.csv` format

`time,band,freq_mhz,peak_db,over_floor_db,duty_pct`. One `FLOOR` row per band per scan holds the noise floor. Each scan has about 18 sweeps, so duty moves in steps of about 5.6%. Differences under about 6 points mean nothing.

## Data epochs (read before comparing anything)

- **Flowerpot era:** 2026-09-29 to 2026-11-16. Archived as `peaks_flowerpot_2026-11-18.csv`.
- **Discone, setup period:** 2026-11-18 16:30 to 2026-11-19 19:59. Includes a g30 test window (17:30-19:00) and a mixed-gain 19:30 scan. Treat as setup data.
- **Discone, clean data:** from **2026-11-19 20:00** onward, with lmr_450 and lmr_463 at g30. `mkchirp.py` uses this start by default.
- Gaps happen when the antenna is borrowed or the scanner stops. Everything works on per-scan percentages, so gaps only reduce sample size.

## Findings so far

- **The receiver makes copies of strong signals.** Strong transmitters appear again as weaker copies at fixed offsets and a fixed dB gap below the source. They stayed the same when the antenna changed, so they come from the dongle, not the transmitters.
  - 2 m: offsets of ±1.2 and ±2.4 MHz.
  - vhf_hi: a comb of multiples of about 0.4365 MHz (NOAA 162.55 produces about six copies).
  - lmr_450: ±1.2 MHz and beyond, with more combs on some sources.
  - The mechanism is unknown (a 28.8 MHz clock relationship is a guess). Not yet measured on airband, uhf_ham, lmr_463 or GMRS.
  - A copy tracks its source nearly dB for dB with a steady gap. A real signal on top of a copy shows up as a gap that wanders.
- **Dongle spurs** (found with a 50 ohm terminator on): 432.0016 MHz, 172.81 MHz. Weaker candidates, not in the lists: 144.000 (sweep edge), 446.399.
- **Floor step:** the floor is about 10-13 dB higher above 450 MHz than below, even terminated. "dB over floor" does not compare across bands.
- **Discone vs flowerpot:** about +4 dB on steady VHF carriers with almost no change in floor, but the discone is also about 5 ft higher, so this is antenna plus location. UHF 420-450 looked better on the one steady carrier. GMRS reception was fine despite a VNA notch.
- **Gain:** at g40 the discone overloaded a little on 450-467 MHz, which inflated strong signals and created false weak ones. g30 fixed it. uhf_ham stayed at g40 and was not tested.
- **Not seen:** 144.39 (APRS) never appears in the logs on either antenna.

## Output files

| Path | Contents | Share? |
|---|---|---|
| `chirp/shareable/<band>.csv` + `README.txt` | Receive-only starter channels from this scanner's own observations. Approximate frequencies (about ±5 kHz, snapped to 12.5 kHz, 25 kHz for airband), no tones, copies/spurs/digital/ISM removed | **Yes** |
| `chirp/personal/<band>.csv` | Same rows with licensed-database names in Name/Comment | **No** (private) |
| `labeled/*.txt` | Per-band report with labels | **No** (private) |
| `peaks.csv`, `antoff/` | Own observations | Yes |

Zip only `chirp/shareable/`, never the whole `chirp/` folder.

## Licensing and data rules

- **The RadioReference table** (`Radio_Reference_ids.csv`) is used under written permission from RadioReference (2026-10-01) for a local lookup table, club talks with credit, and a private friends dashboard with credit. That permission does not cover public redistribution or AI use. It stays private, and its rows are not pasted into AI chats.
- **FCC ULS data** is public. A licensee-name join is planned and could go in the shareable layer.
- The shareable CHIRP files are built from `peaks.csv` alone and never read the RadioReference table.

## Common commands

```
python3 report.py peaks.csv 60 3              # report: rows per band, min scans
./labelall.sh                                 # private labeled reports in labeled/
NEAR_KHZ=10 ./labelall.sh                     # also allow near-match labels (~)
python3 mkchirp.py                            # rebuild chirp/shareable and chirp/personal
python3 compare.py FLOWERPOT.csv DISCONE.csv  # antenna comparison
```

Analysis helpers (written ad hoc, may be incomplete): `ratio2.py`, `cmp.py`, `ladder.py`, `gapcheck.py`, `track.py` (copy-vs-source tests), `gaintest.py` (gain comparison), `antoff.sh` (terminated-input birdie scan), `sweepplot.py` and `heatmap.py` (plots).

## Known limits

- Each band is sampled for a couple of minutes per 30, so seen% is "on the air during my window," not true activity.
- Frequencies are rounded to 0.01 MHz in `peaks.csv`; strong signals can flip between neighboring bins, which shows up as false NEW/GONE rows.
- Copy detection covers only three bands, so a few copies can remain in the others.
- Tones and modes are not observed. Digital signals (DMR, P25, packet) are left out of the shareable files.

## Ideas for later

- Re-run after a month or two for more reliable rare-signal lists.
- Merge adjacent bins in `compare.py` and `report.py`; add the ×1 NOAA comb rung (`range(1,7)`).
- Hand-picked simplex list for 2 m (146.52 and the other national calling channels).
- FCC ULS join for shareable licensee names; AirNav lookup for airband.
- Identify 431.10, 433.63 (uhf_ham) in OpenWebRX+.
- Mode classification: try decoders in order (Direwolf, DSD-FME, multimon-ng), not an audio classifier.
- Test uhf_ham at g30; measure copy patterns on the unmeasured bands.
- Pinecone antenna comparison; raise or lower the discone to separate height from antenna gain.
