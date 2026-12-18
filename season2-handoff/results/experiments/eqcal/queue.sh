#!/bin/bash
# Runs job files listed in queue.txt one after another (2 workers each, nice 19 inside the driver). Output: runs/<jobfile stem>/
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
while true; do
  J=$(grep -v '^#' results/experiments/eqcal/${1:-queue.txt} | grep -v '^$' | while read j; do d=results/experiments/eqcal/runs/$(basename $j .json); [ -f $d/_done ] || { echo $j; break; }; done)
  [ -z "$J" ] && { echo "queue empty $(date)"; break; }
  D=results/experiments/eqcal/runs/$(basename $J .json)
  echo "start $J $(date)"
  .venv/bin/python results/experiments/forecast/bust/driver.py results/experiments/eqcal/$J $D 2 && touch $D/_done
  echo "end $J $(date)"
done
