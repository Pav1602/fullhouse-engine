#!/bin/bash
# usage: run_all.sh ; runs arms sequentially, waits for 1-min load < 20 before starting an arm
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PATH=$PWD/pool/qual/bin:$PWD/sandbox_local:$PATH
F=results/experiments/ev3/frozen
declare -A BOT=( [ctrl]=results/gate1/frozen/ev2g_debug [rr3]=$F/ev3_rr_min_ind_debug [sq]=$F/ev4_sq_debug [sqk]=$F/ev4_sqk_debug )
for scn in develop_strong develop_field; do
 for arm in ctrl rr3 sq sqk; do
  while [ "$(cut -d. -f1 /proc/loadavg)" -ge 19 ]; do sleep 30; done
  echo "$(date +%T) START $arm $scn load=$(cut -d' ' -f1 /proc/loadavg)"
  .venv/bin/python results/experiments/realcode2/rc.py $arm ${BOT[$arm]} $scn 49-72 --workers ${W:-4} --run-id rc2_${arm}_${scn} 2>&1 | tail -3
 done
done
echo "$(date +%T) ALL_DONE"
