#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
while ! grep -q EXT_DONE results/experiments/ev8/queue6.log; do sleep 20; done
P="nice -n 19 .venv/bin/python results/experiments/ev8/run_ev8.py"
$P --field rival --seeds 501-548 --block 6 --builds ev8f=results/experiments/ev3/frozen/ev8f
echo F_RIVAL_DONE
export PYTHONHASHSEED=0
for fld in ghost4 house5ref; do $P --field $fld --seeds 501-520 --block 5 --builds ev8f=results/experiments/ev3/frozen/ev8f; done
echo F_UNITS_DONE
