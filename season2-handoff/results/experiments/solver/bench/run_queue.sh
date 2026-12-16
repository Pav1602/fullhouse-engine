#!/bin/bash
# cap: 2 processes in total, nice 19, no load condition (coordinator rule). Each variant is run up to 3 passes so excluded matches (any seat error/timeout) are re-run.
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
for v in P6_10 V5 V0 P6_8 P4_8; do
  for pass in 1 2 3; do
    nice -n 19 .venv/bin/python results/experiments/solver/bench/pf_run.py $v --workers 2 --chunk 12
  done
done
echo QUEUE_DONE
