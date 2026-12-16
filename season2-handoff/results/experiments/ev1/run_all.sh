#!/bin/bash
# ev1 tests T1 (develop tables), T2 (reference bots), T3 (defenders). Run from season2-handoff/. A = ev1_debug, B = base_flags_off.
# Bars were fixed before any run (see docs/season2/notes/ev-engine-v1.md). 20 seeds, 6 rotations, 400 hands, 6 workers.
set -e
cd "$(dirname "$0")/../../.."
PY=.venv/bin/python
OUT=results/experiments/ev1
export BENCH_COLLECT_DBG=1 BENCH_EV_COLLECT=1
for spec in "T1 tables_develop.json" "T2 tables_ref.json" "T3 tables_defenders.json"; do
  set -- $spec
  mkdir -p $OUT/$1
  $PY -m bench.compare --a bots/variants/ev1_debug --b bots/variants/base_flags_off --tables $OUT/$2 --seeds 20 --hands 400 \
     --workers 6 --run-id ev1_$1 --out-dir $OUT/$1 > $OUT/$1.log 2>&1
  gzip -c results/runs/ev1_$1/matches.jsonl > $OUT/$1/matches.jsonl.gz
done
echo done > $OUT/ALL_DONE
