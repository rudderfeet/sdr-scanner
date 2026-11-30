#!/bin/bash
export PATH=/usr/local/bin:/usr/bin:/bin   # cron's PATH lacks /usr/local/bin, where the Blog fork lives

BASE="$HOME/sdr"
RAW="$BASE/raw"
LOG="$BASE/peaks.csv"
DUR=90s
KEEP_DAYS=30

# name | range:binsize | gain | merge-width Hz
BANDS=(
  "airband|118M:137M:10k|15|25000"
  "vhf_hi|150M:174M:10k|20|25000"
  "twometer|144M:148M:5k|20|10000"
  "uhf_ham|420M:450M:10k|40|25000"
  "lmr_450|450M:462M:10k|30|25000"
  "gmrs462|462.4M:462.8M:5k|40|10000"
  "lmr_463|462.8M:467.4M:10k|30|25000"
  "gmrs467|467.4M:467.8M:5k|40|10000"
)

mkdir -p "$RAW"
[ -f "$LOG" ] || echo "time,band,freq_mhz,peak_db,over_floor_db,duty_pct" > "$LOG"

# one sweep at a time; skip if the last cycle is still running
exec 9>"$BASE/.sweep.lock"
flock -n 9 || { echo "$(date -Is) previous cycle still running, skipped" >> "$BASE/sweep.log"; exit 0; }

for spec in "${BANDS[@]}"; do
  IFS='|' read -r name range gain merge <<< "$spec"
  stamp=$(date -Is)
  out="$RAW/$(date +%Y%m%d_%H%M%S)_${name}.csv"
  timeout -k 10 150 rtl_power -f "$range" -g "$gain" -c 20% -i 5 -e "$DUR" "$out" 2>>"$BASE/sweep.log"
  if [ -s "$out" ]; then
    python3 "$BASE/summarize.py" "$out" "$name" "$merge" "$stamp" >> "$LOG"
    gzip -f "$out"
  else
    echo "$stamp $name: no data (rtl_power failed or timed out)" >> "$BASE/sweep.log"
    rm -f "$out"
  fi
done

find "$RAW" -name '*.csv.gz' -mtime +$KEEP_DAYS -delete
