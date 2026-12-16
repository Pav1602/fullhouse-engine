#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
for v in P6_8 P4_8 P6_10 V5 V0; do
  nice -n 5 .venv/bin/python results/experiments/solver/bench/pf_run.py $v --workers 6 --chunk 36
done
echo QUEUE_DONE
