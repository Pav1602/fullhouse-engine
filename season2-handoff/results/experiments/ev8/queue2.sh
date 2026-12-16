#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
while ! grep -q QUEUE1_DONE results/experiments/ev8/queue1.log; do sleep 20; done
P="nice -n 19 .venv/bin/python results/experiments/ev8/run_ev8.py"
$P --field rival --seeds 549-572 --builds ev3g=results/experiments/ev3/frozen/ev3g ev8a=results/experiments/ev3/frozen/ev8a ev8b=results/experiments/ev3/frozen/ev8b ev8c=results/experiments/ev3/frozen/ev8c
echo EXT1_DONE
export PYTHONHASHSEED=0
for fld in ghost4 house5ref; do
  $P --field $fld --seeds 501-520 --block 5 --builds ev3g=results/experiments/ev3/frozen/ev3g ev8a=results/experiments/ev3/frozen/ev8a ev8b=results/experiments/ev3/frozen/ev8b ev8c=results/experiments/ev3/frozen/ev8c
  echo UNIT_${fld}_DONE
done
echo QUEUE2_DONE
