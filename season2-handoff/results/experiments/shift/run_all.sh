#!/bin/sh
# 4 arms x s=0..3, seeds 1-10, 6 workers; waits for 1-min load < 24 before every batch. Run from anywhere. Resumable (run_specs resumes).
cd "$(dirname "$0")/../../.."
R=".venv/bin/python -m tools.ghostfield.shift_run"
F=results/experiments/shift/frozen
for s in 0 1 2 3; do
  for spec in "control $F/base_flags_off none" "ev2g results/gate1/frozen/ev2g_debug ev" "steal $F/ev2_steal_debug ev" "r12 $F/ev2_r12_debug ev"; do
    set -- $spec
    results/experiments/shift/waitload.sh
    $R $1 $2 $s --collect $3
  done
done
echo SHIFT_DONE
