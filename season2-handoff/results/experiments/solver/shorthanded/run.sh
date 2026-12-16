cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
D=results/experiments/solver/shorthanded
nice -n 19 .venv/bin/python tools/solver/probe_short.py results/experiments/ev3/frozen/ev3g/bot.py ev3g $D/ev3g.json > $D/ev3g.log 2>&1
nice -n 19 .venv/bin/python tools/solver/probe_short.py results/experiments/solver/bundles/base_noev/bot.py base $D/base.json > $D/base.log 2>&1
