#!/bin/bash
# one process at a time, lowest priority. from season2-handoff.
cd "$(dirname "$0")/../../.."
nice -n 19 .venv/bin/python results/experiments/stackvalue/model.py --build ev8b --boots 200
nice -n 19 .venv/bin/python results/experiments/stackvalue/model.py --build ev3g --boots 100
nice -n 19 .venv/bin/python results/experiments/stackvalue/model.py --build ev8b --boots 100 --cluster seed --tag _seedcluster
