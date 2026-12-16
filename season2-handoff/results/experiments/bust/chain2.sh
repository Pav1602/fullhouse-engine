#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/results/experiments/bust
while pgrep -f "bust/run3.sh|./run3.sh" >/dev/null; do sleep 20; done
../../../.venv/bin/python make_jobs3.py > make_jobs3_2.log 2>&1
./run3.sh abcd_E1_nm abcd_E3_nm abcd_true_nm abcd_E1 abcd_E3 abcd_true
