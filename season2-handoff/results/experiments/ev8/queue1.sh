#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
R="nice -n 19 .venv/bin/python results/experiments/ev8/run_ev8.py --field rival --seeds 501-548"
$R --builds ev3g=results/experiments/ev3/frozen/ev3g ev8a=results/experiments/ev3/frozen/ev8a
$R --builds ev8b=results/experiments/ev3/frozen/ev8b ev8c=results/experiments/ev3/frozen/ev8c
$R --builds ev8a_noaudit=results/experiments/ev3/frozen/ev7b ev8a_nodef=results/experiments/ev3/frozen/ev8a_nodef
echo QUEUE1_DONE
