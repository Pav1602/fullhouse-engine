#!/bin/bash
# Builds the two squeezed-pot builds of the 16 Dec amendment and their debug twins into results/experiments/ev3/frozen/ and appends their hashes to frozen.sha256. From season2-handoff/:
#   bash results/experiments/ev4/freeze_sq.sh
# ev5a2 = ev3g + ev_rr4_sq=v2 (as specified: the engine's weight for the squeeze share); ev5a2m = ev3g + ev_rr4_sq=v2m (the measured prior total). Refuses to touch a directory that exists.
set -e
cd "$(dirname "$0")/../../.."
F=results/experiments/ev3/frozen
G="ev_reraise=v12,ev_steal=on,ev_rr4=min:ind,guard_can_raise=on,stack_from_game=on"
declare -A FL
FL[ev5a2]="$G,ev_rr4_sq=v2"
FL[ev5a2m]="$G,ev_rr4_sq=v2m"
for n in ev5a2 ev5a2m; do for d in "" "_debug"; do [ -e "$F/$n$d" ] && { echo "exists: $F/$n$d"; exit 1; }; done; done
for n in ev5a2 ev5a2m; do
  .venv/bin/python tools/bundle.py --live-model --with-tracker --flags "${FL[$n]}" --out "$F/$n" > /dev/null
  .venv/bin/python tools/bundle.py --live-model --with-tracker --debug --flags "${FL[$n]}" --out "${F}/${n}_debug" > /dev/null
  sha256sum "$F/$n/bot.py" "${F}/${n}_debug/bot.py" >> $F/frozen.sha256
  chmod a-w "$F/$n/bot.py" "${F}/${n}_debug/bot.py"
  sed -n 3p "$F/$n/bot.py"
done
tail -4 $F/frozen.sha256
