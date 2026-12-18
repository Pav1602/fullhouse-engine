#!/bin/bash
# Bar C1 for ev9b (eq_cal=bothq), run as ev9b_debug through c1real.py (same play; realised result of every added call), on the ev8d
# match ids (results/experiments/ev8/queue5.sh): rival 501-548 with PYTHONHASHSEED unset, ghost4 and house5ref 501-520 with
# PYTHONHASHSEED=0 (as the ev8d arms). 2 matches at once. Records: results/runs/ev8_<field>_ev9bd/matches.jsonl.
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
P="nice -n 19 .venv/bin/python results/experiments/eqcal/c1real.py --workers 2"
unset PYTHONHASHSEED
$P --field rival --seeds 501-548
echo C1_RIVAL_DONE
export PYTHONHASHSEED=0
for fld in ghost4 house5ref; do $P --field $fld --seeds 501-520; done
echo C1_DONE
