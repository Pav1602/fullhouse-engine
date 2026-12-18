#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PATH=$PWD/pool/qual/bin:$PWD/sandbox_local:$PATH
D=results/experiments/realcode2
while ! grep -q QUEUE_EMPTY $D/run_queue5.log; do sleep 10; done
sed -e 's#queue5.txt#queue6.txt#' -e '/^# the ev4p tough arm/,/^echo "$(date +%T) ev4p tough done"$/d' $D/run_queue5.sh > $D/run_queue6_body.sh
bash $D/run_queue6_body.sh
