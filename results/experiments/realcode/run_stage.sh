#!/bin/bash
# EXTRA env: extra rc.py args (e.g. --scen-file ...). usage: run_stage.sh LIST_FILE   (lines: NAME BOT SCENARIO SEEDS). Sequential runs, 8 workers (6 if 1-min load > 30).
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PATH=$PWD/pool/qual/bin:$PWD/sandbox_local:$PATH
while read -r name bot scn seeds; do
  [ -z "$name" ] && continue
  load=$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1); w=8; [ "$load" -gt 24 ] && w=4
  echo "$(date +%T) START $name $scn $seeds workers=$w load=$load"
  .venv/bin/python results/experiments/realcode/rc.py $name $bot $scn $seeds --workers $w $EXTRA 2>&1 | tail -3
done < "$1"
echo "$(date +%T) STAGE_DONE $1"
