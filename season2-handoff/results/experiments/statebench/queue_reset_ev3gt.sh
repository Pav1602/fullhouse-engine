#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PYTHONHASHSEED=0
B="ev3g_t=results/experiments/statebench/builds/ev3g_t"
R="nice -n 19 .venv/bin/python results/experiments/reset/run_reset.py"
$R --field rival --seeds 1501-1524 --builds $B
$R --field ghost4 --seeds 1501-1512 --builds $B
$R --field house5ref --seeds 1501-1512 --builds $B
