#!/bin/bash
#cd ~/sdr || exit 1
OUT=labeled
TOP=${1:-200}
MIN=${2:-3}
mkdir -p "$OUT" && chmod 700 "$OUT"
rm -f "$OUT"/*.txt "$OUT"/*.raw
TMP=$(mktemp)
python3 report.py peaks.csv "$TOP" "$MIN" > "$TMP" || { echo "report.py failed"; exit 1; }
awk -v out="$OUT" '/^=== /{b=$2; sub(":","",b)} b!=""{print > (out "/" b ".raw")}' "$TMP"
rm -f "$TMP"
STAMP=$(date -Is)
for raw in "$OUT"/*.raw; do
  b=$(basename "$raw" .raw)
  {
    echo "# $b | labels from RadioReference (private circle / talks with credit) | generated $STAMP"
    python3 label.py < "$raw" 2> "$OUT/$b.sum"
  } > "$OUT/$b.txt"
  printf '%-10s %s\n' "$b" "$(cat "$OUT/$b.sum")"
  rm -f "$raw" "$OUT/$b.sum"
done
cat "$OUT"/*.txt > "$OUT/all.txt.tmp" && mv "$OUT/all.txt.tmp" "$OUT/all.txt"
echo "wrote $OUT/*.txt (all.txt = combined)"
