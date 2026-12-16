#!/bin/sh
# 5-seed re-run of the three most profitable habits with ev2g_debug as the five opponents (counters on the opponents' side). 4 workers, wait for load < 22.
cd "$(dirname "$0")/../../.."
F=results/experiments/mirror/frozen
for h in atlas_reraise_debug atlas_fourbet_debug defender_raise; do
  while [ "$(cut -d. -f1 /proc/loadavg)" -ge 22 ]; do sleep 60; done
  .venv/bin/python results/experiments/mirror/mirror_run.py O_$h ev2g $F/$h --seeds 1-5 --workers 4 --collect ev --opp-dir $F/ev2g_debug
done
echo OPP_DONE
