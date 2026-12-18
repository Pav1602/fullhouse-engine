#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PYTHONHASHSEED=0
nice -n 19 .venv/bin/python results/experiments/ev8/run_ev8.py --field rival --seeds 549-620 --block 6 --builds ev3g=results/experiments/ev3/frozen/ev3g ev8b=results/experiments/ev3/frozen/ev8b ev8c=results/experiments/ev3/frozen/ev8c
echo EXT_DONE
