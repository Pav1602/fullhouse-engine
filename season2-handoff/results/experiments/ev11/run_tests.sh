#!/bin/bash
# ev11 tests T1 (develop tables), T2 (reference bots), T3 (defenders). Run from season2-handoff/ after make_tables.py and the bundle build.
# A = ev11_debug (new runs), B = base_flags_off: the B-arm records of the stored ev1 runs have identical specs (same tables, seeds 1-20, 400 hands,
# same bot path, ids, match ids, tags) and are copied into the run folder first, so bench.compare resumes them instead of replaying (they are the same matches).
# Bars were fixed in the brief before any run. 20 seeds, 6 rotations, 400 hands, 6 workers.
set -e
cd "$(dirname "$0")/../../.."
PY=.venv/bin/python
OUT=results/experiments/ev11
export BENCH_COLLECT_DBG=1 BENCH_EV_COLLECT=1
for spec in "T1 tables_develop.json" "T2 tables_ref.json" "T3 tables_defenders.json"; do
  set -- $spec
  mkdir -p $OUT/$1 results/runs/ev11_$1
  if [ ! -s results/runs/ev11_$1/matches.jsonl ]; then
    $PY - "$1" <<'PYE'
import gzip, json, sys
t = sys.argv[1]
n = 0
with open("results/runs/ev11_%s/matches.jsonl" % t, "w") as f:
    for l in gzip.open("results/experiments/ev1/%s/matches.jsonl.gz" % t, "rt"):
        r = json.loads(l)
        if r["status"] == "ok" and r["spec"]["tag"]["arm"] == "B":
            f.write(l if l.endswith("\n") else l + "\n")
            n += 1
print("reused B-arm records", t, n)
PYE
  fi
  $PY -m bench.compare --a bots/variants/ev11_debug --b bots/variants/base_flags_off --tables $OUT/$2 --seeds 20 --hands 400 \
     --workers 6 --run-id ev11_$1 --out-dir $OUT/$1 > $OUT/$1.log 2>&1
  gzip -c results/runs/ev11_$1/matches.jsonl > $OUT/$1/matches.jsonl.gz
done
echo done > $OUT/ALL_DONE
