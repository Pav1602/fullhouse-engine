#!/bin/bash
# Builds the five corrected bundles and their debug twins into results/experiments/ev3/frozen/ and appends their hashes to frozen.sha256. From season2-handoff/:
#   bash results/experiments/ev4/freeze.sh
# Refuses to touch a directory that exists already (a frozen bundle is never rebuilt).
set -e
cd "$(dirname "$0")/../../.."
F=results/experiments/ev3/frozen
G="guard_can_raise=on,stack_from_game=on"
declare -A FL
FL[ev4a]="ev_reraise=v13,ev_steal=on,ev_rr4=min:ind,$G"
FL[ev4b]="ev_reraise=v12,ev_steal=v3,ev_rr4=min:ind,$G"
FL[ev4c]="ev_reraise=v12,ev_steal=on,ev_rr4=min:ind:c,$G"
FL[ev4]="ev_reraise=v13,ev_steal=v3,ev_rr4=min:ind:c,ev_lvkeys=on,$G"
FL[ev4p]="ev_reraise=v13p,ev_steal=v3,ev_rr4=min:ind:c,ev_lvkeys=on,$G"
for n in ev4a ev4b ev4c ev4 ev4p; do
  for d in "" "_debug"; do
    [ -e "$F/$n$d" ] && { echo "exists: $F/$n$d"; exit 1; }
  done
done
for n in ev4a ev4b ev4c ev4 ev4p; do
  .venv/bin/python tools/bundle.py --live-model --with-tracker --flags "${FL[$n]}" --out "$F/$n" > /dev/null
  .venv/bin/python tools/bundle.py --live-model --with-tracker --debug --flags "${FL[$n]}" --out "${F}/${n}_debug" > /dev/null
  sha256sum "$F/$n/bot.py" "${F}/${n}_debug/bot.py" >> $F/frozen.sha256
  chmod a-w "$F/$n/bot.py" "${F}/${n}_debug/bot.py"
  sed -n 3p "$F/$n/bot.py"
done
tail -10 $F/frozen.sha256
