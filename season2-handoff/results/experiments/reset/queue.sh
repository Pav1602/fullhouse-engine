#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PYTHONHASHSEED=0
B="ev3g=results/experiments/ev3/frozen/ev3g ev8b=results/experiments/ev3/frozen/ev8b"
R="nice -n 19 .venv/bin/python results/experiments/reset/run_reset.py"
$R --field rival --seeds 1501-1508 --builds $B
$R --field rival --seeds 1501-1508 --std --builds ev3g=results/experiments/ev3/frozen/ev3g
$R --field rival --seeds 1501-1524 --builds $B
$R --field ghost4 --seeds 1501-1512 --builds $B
$R --field house5ref --seeds 1501-1512 --builds $B
