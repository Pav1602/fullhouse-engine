#!/bin/sh
cd "$(dirname "$0")/../../.."
P=.venv/bin/python
for x in ev2g atlas_reraise atlas_steal_all atlas_fourbet defender_call defender_raise base_flags_off; do
  $P results/experiments/mirror/mirror_run.py smoke_$x $x results/experiments/mirror/frozen/ev2g_debug --seeds 1-1 --hands 20 --workers 5 --collect ev
done
echo SMOKE_DONE
