#!/bin/bash
# Freeze ev6q_<variant> and its debug twin with the bundled table s9/eq_cal_tables.py (all families); append hashes to frozen.sha256.
# Usage: freeze.sh veto|veto_calls|sub [NAME]  (NAME defaults to the flag value; output ev6q_NAME)
set -e
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
V=$1; N=${2:-$1}
F="ev_hold=v2,ev_reraise=v12,ev_rr4=min:ind,ev_rr4_sq=on,ev_steal=on,guard_can_raise=on,stack_from_game=on,eq_cal=$V"
D=results/experiments/ev3/frozen
.venv/bin/python tools/bundle.py --with-tracker --live-model --flags "$F" --out $D/ev6q_$N
.venv/bin/python tools/bundle.py --with-tracker --live-model --debug --flags "$F" --out $D/ev6q_${N}_debug
for x in ev6q_$N ev6q_${N}_debug; do
  grep -v " $D/$x/bot.py\$" $D/frozen.sha256 > $D/frozen.sha256.tmp || true
  mv $D/frozen.sha256.tmp $D/frozen.sha256
  sha256sum $D/$x/bot.py >> $D/frozen.sha256
done
tail -2 $D/frozen.sha256
