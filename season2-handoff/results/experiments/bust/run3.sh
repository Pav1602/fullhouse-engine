#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/results/experiments/bust
for v in "$@"; do [ -f jobs3_$v.json ] && WORKER=worker3.py ../../../.venv/bin/python driver.py jobs3_$v.json rules3 2 > driver3_$v.log 2>&1; done
