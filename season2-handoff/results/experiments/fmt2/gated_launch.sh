#!/bin/bash
# start the extra seeds only after the 1-minute load stayed below 18 for ten minutes; then 2 matches in parallel, gate 18
cd "$(dirname "$0")/../../.."
ok=0
while [ $ok -lt 20 ]; do
  l=$(cut -d' ' -f1 /proc/loadavg)
  if awk "BEGIN{exit !($l < 18)}"; then ok=$((ok+1)); else ok=0; fi
  sleep 30
done
FMT2_SEEDS=411-450 FMT2_GATE=18 nice -n 19 .venv/bin/python results/experiments/fmt2/fmt2_run.py --hands 400 --workers 2 --only bcd
