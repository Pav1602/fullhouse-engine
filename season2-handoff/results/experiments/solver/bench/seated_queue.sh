cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
R="nice -n 19 .venv/bin/python results/experiments/solver/bench/seated_run.py"
$R base results/experiments/ev3/frozen/ev6 forecast
$R on results/experiments/solver/bundles/ev6_seated_on forecast
$R base results/experiments/ev3/frozen/ev6 ghost4
$R on results/experiments/solver/bundles/ev6_seated_on ghost4
