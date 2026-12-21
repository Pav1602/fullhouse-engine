#!/bin/bash
# Reduced plan (coordinator, machine load): P2 and P3 at 10 seeds, max 6 parallel matches, same run ids so finished matches resume
# (bench/runner.py run_specs resume=True skips specs whose key is already in results/runs/<run_id>/matches.jsonl); then P1 vs reference bots, 20 seeds.
set -e
cd "$(dirname "$0")/../../.."
PY=.venv/bin/python
OUT=results/experiments/probe_reraise
for p in P2 P3; do
  BENCH_COLLECT_DBG=1 BENCH_PROBE_COLLECT=1 $PY -m bench.compare --a bots/variants/${p}_debug --b bots/variants/base_flags_off \
     --tables $OUT/tables.json --seeds 10 --hands 400 --workers 6 --run-id probe_$p --out-dir $OUT/$p >> $OUT/$p.log 2>&1
  $PY - <<PY2
import json,gzip
n=0
with gzip.open("$OUT/$p/matches.jsonl.gz","wt") as g:
    for l in open("results/runs/probe_$p/matches.jsonl"):
        if json.loads(l)["spec"]["seed"]<=10: g.write(l); n+=1
print(n)
PY2
done
BENCH_COLLECT_DBG=1 BENCH_PROBE_COLLECT=1 $PY -m bench.compare --a bots/variants/P1_debug --b bots/variants/base_flags_off \
  --tables $OUT/tables_ref.json --seeds 20 --hands 400 --workers 6 --run-id probe_R1 --out-dir $OUT/R1 > $OUT/R1.log 2>&1
gzip -c results/runs/probe_R1/matches.jsonl > $OUT/R1/matches.jsonl.gz
echo done > $OUT/ALL_DONE
