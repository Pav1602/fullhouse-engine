#!/bin/bash
# Supplementary: same comparison with 40 seeds (tighter SE ratio). Seeds 1..40; first 10 equal the main run.
cd "$(dirname "$0")/../.."
for mode in official stable; do
  flag=""; [ $mode = stable ] && flag="--stable-decks"
  .venv/bin/python -m bench.compare --a bots/skantbot8 --b bots/shark --tables results/bench_v2/tables.json \
    --seeds 40 --hands 400 --workers 6 --run-id v2_measure40_$mode --out-dir results/bench_v2/${mode}40 $flag > results/bench_v2/${mode}40.log 2>&1
done
