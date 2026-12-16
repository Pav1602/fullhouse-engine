#!/bin/bash
# after the record run: V0 shadow (both arms), sfg equality, then the new arm for V0 V1 V3 V5
cd "$(dirname "$0")/../../.."
while kill -0 $(cat results/experiments/format/record.pid) 2>/dev/null; do sleep 15; done
.venv/bin/python results/experiments/format/fmt_run.py V0 sfg --chunk 24
for v in V1 V0 V3 V5; do .venv/bin/python results/experiments/format/fmt_run.py $v new --chunk 36; done
.venv/bin/python results/experiments/format/fmt_run.py V0 shadow --chunk 36
mv results/experiments/format/runs/fmt_V1_new results/experiments/format/runs/fmt_V1_new_a1
.venv/bin/python results/experiments/format/fmt_run.py V1 new --chunk 36
