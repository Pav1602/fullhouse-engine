#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
P="nice -n 19 .venv/bin/python results/experiments/ev8/run_ev8.py --workers 8"
export PYTHONHASHSEED=0
for fld in ghost4 house5ref; do
  $P --field $fld --seeds 501-520 --block 5 --builds ev8b=results/experiments/ev3/frozen/ev8b ev8c=results/experiments/ev3/frozen/ev8c ev3g=results/experiments/ev3/frozen/ev3g
  echo UNIT_${fld}_DONE
done
echo UNITS_DONE
$P --field rival --seeds 549-620 --block 6 --builds ev3g=results/experiments/ev3/frozen/ev3g ev8b=results/experiments/ev3/frozen/ev8b ev8c=results/experiments/ev3/frozen/ev8c
echo EXT_DONE
$P --field ghost4 --seeds 501-520 --block 5 --builds ev8a=results/experiments/ev3/frozen/ev8a
$P --field house5ref --seeds 501-520 --block 5 --builds ev8a=results/experiments/ev3/frozen/ev8a
unset PYTHONHASHSEED
$P --field rival --seeds 501-548 --builds ev8a_noaudit=results/experiments/ev3/frozen/ev7b ev8a_nodef=results/experiments/ev3/frozen/ev8a_nodef
echo QUEUE4_DONE
