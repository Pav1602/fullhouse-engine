#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PATH=$PWD/pool/qual/bin:$PWD/sandbox_local:$PATH
D=results/experiments/forecast
while ! grep -q DONE $D/fp2_skb8.log; do sleep 10; done
for j in "fp2_ev4 specs_part2_ev4" "fp2_ev4p specs_part2_ev4p" "fp4_skb8 specs_part4_skb8" "fp2_ev3sc specs_part2_ev3sc"; do
  set -- $j
  .venv/bin/python $D/fc.py specs $1 $D/$2.json --workers 4 > $D/$1.log 2>&1
done
echo ALL_DONE > $D/queue2.done
