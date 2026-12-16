#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/results/experiments/bust
while pgrep -f "run3.sh c_E4_nm" >/dev/null; do sleep 15; done
./run3.sh d_E1_nm abd_E1_nm abcd_E1_nm abcd_E1_m
