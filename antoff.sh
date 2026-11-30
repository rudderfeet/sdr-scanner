#!/bin/bash
cd ~/sdr
while read name range gain; do
  timeout -k 10 150 rtl_power -f "$range" -g "$gain" -i 10 -e 120 "antoff/$name.csv" 2>/dev/null
  echo "=== $name ($range, g$gain) ==="
  python3 peaks.py "antoff/$name.csv" 6 15
done <<'LIST' | tee antoff/results.txt
airband 118M:137M:10k 15
twometer 144M:148M:5k 20
uhf_ham 420M:450M:10k 40
lmr_450 450M:462M:10k 40
gmrs462 462.4M:462.8M:5k 40
lmr_463 462.8M:467.4M:10k 40
gmrs467 467.4M:467.8M:5k 40
LIST
