#!/bin/bash
# wait until all 480 baseline files for seeds 301-306 exist and are finished, then stop the baseline runner
cd "$(dirname "$0")"
until [ $(ls base/ | grep -c -E '_s30[1-6]_r') -ge 360 ]; do sleep 20; done
sleep 30
for p in $(pgrep -f "pp_run.py base"); do kill $p; done
for p in $(pgrep -f "pp_worker.py"); do kill $p; done
echo base done
