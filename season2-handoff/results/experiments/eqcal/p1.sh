#!/bin/bash
# P1 for ev9e: pressure table (operator's x03p.py set-up, read-only), 2 matches at once. ev8b_dbg vs the instrumented lines-only x03 first
# (gives ev8b's lines-only line figure and checks the instrumented copy plays like the operator's lines-only arm).
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
P="nice -n 19 .venv/bin/python results/experiments/eqcal/pressrep.py queue --jobs 2"
$P --hero ev8b_dbg --arm lines; echo EV8B_LINES_DONE
for a in adaptive lines base; do $P --hero ev9e --arm $a; echo EV9E_${a}_DONE; done
echo P1_DONE
