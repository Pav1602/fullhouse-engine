#!/bin/bash
# Build the gated short-handed variants (release and debug). Run from S2. Refuses to overwrite an existing folder.
set -e
PY=.venv/bin/python
declare -A F=( [steal_all]="steal_all=on" [reraise]="probe_reraise=min:any" [cbet_small]="cbet_small=on" [cbet_big]="cbet_big=on" \
  [stab]="stab=on" [barrel]="barrel=on" [float]="float=on" [fourbet]="fourbet=on" [bb_defend]="bb_defend=on" [value_big]="value_big=on" )
for n in steal_all reraise cbet_small cbet_big stab barrel float fourbet bb_defend value_big; do
  for d in "" "_debug"; do
    [ -e bots/variants/sh_$n$d ] && { echo "exists: sh_$n$d"; continue; }
    if [ -n "$d" ]; then $PY tools/bundle.py --debug --flags "${F[$n]},sh_gate=3" --name sh_$n$d; else $PY tools/bundle.py --flags "${F[$n]},sh_gate=3" --name sh_$n; fi
  done
done
