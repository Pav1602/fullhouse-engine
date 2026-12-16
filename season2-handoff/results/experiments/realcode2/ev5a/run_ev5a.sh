#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PATH=$PWD/pool/qual/bin:$PWD/sandbox_local:$PATH
F=results/experiments/ev3/frozen
run(){ # arm bot scn seeds
  while [ "$(cut -d. -f1 /proc/loadavg)" -ge 19 ]; do sleep 30; done
  echo "$(date +%T) START $1 $3 $4 load=$(cut -d' ' -f1 /proc/loadavg)"
  .venv/bin/python results/experiments/realcode2/rc.py $1 $2 $3 $4 --workers 4 --run-id rc2_$1_$3 2>&1 | tail -3; }
for scn in develop_strong develop_field; do
  run ev3g_dbg $F/ev3g_debug $scn 73-96
  run ev5a_dbg $F/ev5a_debug $scn 73-96
done
for scn in develop_strong develop_field; do
  run ev3g_plain $F/ev3g $scn 73-75
  run ev5a_plain $F/ev5a $scn 73-75
done
echo "$(date +%T) ALL_DONE"
