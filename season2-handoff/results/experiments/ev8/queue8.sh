#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
while ! grep -q F_UNITS_DONE results/experiments/ev8/queue7.log; do sleep 30; done
nice -n 19 .venv/bin/python results/experiments/ev8/run_ev8.py --field rival --seeds 501-548 --block 6 --builds ev8a_noaudit=results/experiments/ev3/frozen/ev7b ev8a_nodef=results/experiments/ev3/frozen/ev8a_nodef
echo LOO_DONE
