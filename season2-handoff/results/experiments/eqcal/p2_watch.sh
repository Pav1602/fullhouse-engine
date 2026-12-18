#!/bin/bash
# Runs p2.sh with 6 workers; if the 1-minute load average exceeds 24, stops it (by PID) and resumes with 4 (c1real.py resumes by match_id).
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
kids() { for c in $(pgrep -P $1); do kids $c; echo $c; done; }
W=6
while true; do
  P2_WORKERS=$W nohup results/experiments/eqcal/p2.sh >> results/experiments/eqcal/p2.log 2>&1 &
  PID=$!
  echo "started p2.sh pid $PID workers $W $(date)" >> results/experiments/eqcal/p2_watch.log
  while kill -0 $PID 2>/dev/null; do
    sleep 60
    L=$(cut -d' ' -f1 /proc/loadavg)
    if [ $W -eq 6 ] && awk "BEGIN{exit !($L > 24)}"; then
      echo "load $L > 24: dropping to 4 workers $(date)" >> results/experiments/eqcal/p2_watch.log
      kill $PID; K="$(kids $PID)"; kill $K 2>/dev/null; sleep 5
      rm -rf results/runs/ev8_*_ev9ed/tmp_*
      W=4; continue 2
    fi
  done
  break
done
echo "p2_watch done $(date)" >> results/experiments/eqcal/p2_watch.log
