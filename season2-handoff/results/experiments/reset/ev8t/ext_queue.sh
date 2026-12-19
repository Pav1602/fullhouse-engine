#!/bin/bash
# extension: ev8t in reset mode, one chain, 4 matches at once (run_reset.py workers=4)
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PYTHONHASHSEED=0
B="ev8t=results/experiments/ev3/frozen/ev8t"
nice -n 19 .venv/bin/python results/experiments/reset/run_reset.py --field rival --seeds 1509-1524 --builds $B
nice -n 19 .venv/bin/python results/experiments/reset/run_reset.py --field ghost4 --seeds 1501-1512 --builds $B
nice -n 19 .venv/bin/python results/experiments/reset/run_reset.py --field house5ref --seeds 1501-1512 --builds $B
echo ALLDONE
