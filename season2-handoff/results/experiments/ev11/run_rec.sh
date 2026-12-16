#!/bin/bash
# Measurement runs for ev11 tables (T6 and V_call): A = ev11_rec_debug (base plays, every lone open recorded),
# B = ev11_probe_debug (probe P1 plus the base decision recorded). develop tables + reference bots, 10 seeds, 6 rotations, 400 hands, 6 workers.
set -e
cd "$(dirname "$0")/../../.."
PY=.venv/bin/python
OUT=results/experiments/ev11
export BENCH_COLLECT_DBG=1 BENCH_EV_COLLECT=1
for spec in "rec_dev tables_develop.json" "rec_ref tables_ref.json"; do
  set -- $spec
  mkdir -p $OUT/$1
  $PY -m bench.compare --a bots/variants/ev11_rec_debug --b bots/variants/ev11_probe_debug --tables $OUT/$2 --seeds 10 --hands 400 \
     --workers 6 --run-id ev11_$1 --out-dir $OUT/$1 > $OUT/$1.log 2>&1
  gzip -c results/runs/ev11_$1/matches.jsonl > $OUT/$1/matches.jsonl.gz
done
echo done > $OUT/REC_DONE
