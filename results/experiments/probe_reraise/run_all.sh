#!/bin/bash
# Probe re-raise ceiling experiment. Run from season2-handoff/. A = debug build of the probe (same decisions as the
# release build, adds counters), B = base bundle with every flag off (identical bytes to bots/skantbot9/bot.py).
set -e
cd "$(dirname "$0")/../../.."
PY=.venv/bin/python
OUT=results/experiments/probe_reraise
$PY tools/bundle.py --name base_flags_off
for spec in "P1 min:any" "P2 3x:any" "P3 min:top50"; do
  set -- $spec
  $PY tools/bundle.py --flags probe_reraise=$2 --name $1
  $PY tools/bundle.py --debug --flags probe_reraise=$2 --name ${1}_debug
  BENCH_COLLECT_DBG=1 BENCH_PROBE_COLLECT=1 $PY -m bench.compare --a bots/variants/${1}_debug --b bots/variants/base_flags_off \
     --tables $OUT/tables.json --seeds 40 --hands 400 --workers 10 --run-id probe_$1 --out-dir $OUT/$1 > $OUT/$1.log 2>&1
  gzip -c results/runs/probe_$1/matches.jsonl > $OUT/$1/matches.jsonl.gz
done
echo done > $OUT/ALL_DONE
