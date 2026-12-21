#!/bin/bash
# Same paired comparison twice, same seeds: official dealing, then --stable-decks (exploration only).
cd "$(dirname "$0")/../.."
for mode in official stable; do
  flag=""; [ $mode = stable ] && flag="--stable-decks"
  .venv/bin/python -m bench.compare --a bots/skantbot8 --b bots/shark --tables results/bench_v2/tables.json \
    --seeds 10 --hands 400 --workers 6 --run-id v2_measure_$mode --out-dir results/bench_v2/$mode $flag > results/bench_v2/$mode.log 2>&1
done
