#!/bin/bash
cd "$(dirname "$0")/../../.."
PY=.venv/bin/python; E=results/experiments/atlas
$PY $E/run_probe.py all --workers 8 >> $E/all.log 2>&1 && touch $E/all/DONE
