#!/bin/bash
# P1 replication for ev9e: pressure table seeds 1421-1440 x 6 rotations; heroes ev8b_dbg and ev9e (debug), x03 adaptive and lines-only; 2 at once.
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
P="nice -n 19 .venv/bin/python results/experiments/eqcal/pressrep.py queue --jobs 2 --seeds 1421-1440"
for h in ev9e ev8b_dbg; do for a in adaptive lines; do $P --hero $h --arm $a; echo ${h}_${a}_DONE; done; done
echo P1REP_DONE
