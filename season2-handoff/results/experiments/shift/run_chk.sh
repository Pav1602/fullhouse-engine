#!/bin/sh
cd "$(dirname "$0")/../../.."
for t in u s0 s1 s2 s3; do
  results/experiments/shift/waitload.sh
  GHOST_BEHAV=1 .venv/bin/python -m tools.ghostfield.run_matches results/experiments/shift/chk_specs_$t.json results/experiments/shift/chk_out_$t --workers 6 > results/experiments/shift/chk_run_$t.log 2>&1
done
echo CHK_DONE
