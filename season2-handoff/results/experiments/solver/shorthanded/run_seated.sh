cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
P="nice -n 19 .venv/bin/python tools/solver/probe_short.py"
A="--n 6 5 4 3 2 --S 100"
$P results/experiments/solver/bundles/base_noev/bot.py base_off results/experiments/solver/shorthanded/seated_base_off.json $A
$P results/experiments/solver/bundles/base_seated_on/bot.py base_on results/experiments/solver/shorthanded/seated_base_on.json $A
$P results/experiments/ev3/frozen/ev6/bot.py ev6_off results/experiments/solver/shorthanded/seated_ev6_off.json $A
$P results/experiments/solver/bundles/ev6_seated_on/bot.py ev6_on results/experiments/solver/shorthanded/seated_ev6_on.json $A
