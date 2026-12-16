#!/bin/bash
# ev2 test arms, one after another, 10 workers each (never more than 10 matches at once). Run from season2-handoff/ after run_arm.py base has finished.
cd "$(dirname "$0")/../../.."
PY=.venv/bin/python
R=results/experiments/ev2/run_arm.py
while [ ! -f results/experiments/ev2/base/done.json ]; do sleep 15; done
$PY $R steal bots/variants/ev2_steal_debug A 0,1,2,3,4,5,9,10 > results/experiments/ev2/steal.log 2>&1
$PY $R crude bots/variants/atlas_steal A 0,1,2,3,4,5 > results/experiments/ev2/crude.log 2>&1
$PY $R r12 bots/variants/ev2_r12_debug A 0,1,2,3,4,5,6,7,8 > results/experiments/ev2/r12.log 2>&1
$PY $R r11 bots/variants/ev11_debug A 0,1,2,3,4,5,6,7,8 > results/experiments/ev2/r11.log 2>&1
$PY $R ev2 bots/variants/ev2_debug A 0,1,2,3,4,5,6,7,8,9,10 > results/experiments/ev2/ev2.log 2>&1
$PY $R ev2sp bots/variants/ev2_sp_debug A 0,1,2,3,4,5,6,7,8,9,10 > results/experiments/ev2/ev2sp.log 2>&1
echo done > results/experiments/ev2/ALL_DONE
