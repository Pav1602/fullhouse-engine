#!/bin/bash
# P2 for ev9e: ev9e_debug via c1real.py on the ev8b arms' match ids: rival 501-548 PYTHONHASHSEED unset (as ev8b, queue1.sh), ghost4 and
# house5ref 501-520 PYTHONHASHSEED=0 (as ev8b, queue2.sh). ${P2_WORKERS:-6} at once (resumes by match_id). Records results/runs/ev8_<field>_ev9ed (+ hands/).
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
P="nice -n 19 .venv/bin/python results/experiments/eqcal/c1real.py --workers ${P2_WORKERS:-6} --hero results/experiments/ev3/frozen/ev9e_debug --arm ev9e --suffix ev9ed --save-hands"
unset PYTHONHASHSEED
$P --field rival --seeds 501-548; echo P2_RIVAL_DONE
export PYTHONHASHSEED=0
for fld in ghost4 house5ref; do $P --field $fld --seeds 501-520; echo P2_${fld}_DONE; done
echo P2_DONE
