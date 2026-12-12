#!/bin/sh
# Re-fetch every gateway's REST _write records (read-only), then rebuild gateway_versions.csv.
# Usage: fleet/versions/refresh.sh   (uses mgwctl's saved config in ~/.mgwctl)
D=$(cd "$(dirname "$0")" && pwd)
MG=/home/dom/work/maxgateway/apps/mgw-unified
mkdir -p "$D/rec"
for pass in 1 2; do   # pass 2 retries timeouts and errors
  for g in $(cat "$D/targets.txt"); do
    f="$D/rec/CellConcentrator-$g.json"
    if [ "$pass" = 2 ] && [ -s "$f" ] && ! grep -q '^Error' "$f"; then continue; fi
    echo "$g"
  done | xargs -P 8 -I{} sh -c 'cd "$1" && python3 mgwctl.py --insecure records --device-id "CellConcentrator-$2_write" > "$3/rec/CellConcentrator-$2.json" 2>&1' _ "$MG" {} "$D"
done
python3 -I "$D/parse.py" "$D/rec" > "$D/last.tsv"
python3 -I "$D/pkg.py" "$D/rec" > "$D/pkg.tsv"
python3 -I "$D/report.py"
