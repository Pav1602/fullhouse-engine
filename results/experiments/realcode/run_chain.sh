#!/bin/bash
# One arm at a time. Waits for pids in $WAIT, waits until 1-min load <= 26 before each arm, 8/6/4 workers by load, re-runs the same specs (resume) until an arm has 0 failed (max 4 passes).
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PATH=$PWD/pool/qual/bin:$PWD/sandbox_local:$PATH
for p in $WAIT; do while kill -0 $p 2>/dev/null; do sleep 10; done; done
while read -r name bot scn seeds; do
  [ -z "$name" ] && continue
  for pass in 1 2 3 4; do
    while [ "$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1)" -gt 26 ]; do sleep 20; done
    load=$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1); w=8; [ "$load" -gt 12 ] && w=6; [ "$load" -gt 18 ] && w=4
    echo "$(date +%T) START $name $scn $seeds pass=$pass workers=$w load=$load"
    out=$(.venv/bin/python results/experiments/realcode/rc.py $name $bot $scn $seeds --workers $w 2>&1 | tail -2)
    echo "$out" | cut -c1-200
    echo "$out" | grep -q "failed 0 " && break
  done
done < "$1"
echo "$(date +%T) STAGE_DONE $1"
