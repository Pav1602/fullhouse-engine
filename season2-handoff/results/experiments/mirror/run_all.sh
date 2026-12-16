#!/bin/sh
# Chain of arms (resumable: an arm whose runs/<id>.jsonl.gz exists is skipped; unfinished matches resume by spec key). From season2-handoff/.
cd "$(dirname "$0")/../../.."
P=.venv/bin/python; F=results/experiments/mirror/frozen; R=results/experiments/mirror/runs
run() {  # id table hero collect
  [ -f $R/$1.jsonl.gz ] && return
  L=$(cut -d. -f1 /proc/loadavg | cut -d' ' -f1); W=8; [ "$L" -gt 22 ] && W=5
  echo "$(date +%T) load=$L workers=$W arm=$1"
  $P results/experiments/mirror/mirror_run.py $1 $2 $F/$3 --workers $W --collect $4
}
# Part A (table ev2g) + Part B ev2g table
run A_ctl ev2g base_flags_off none
run A_ev2g_debug ev2g ev2g_debug ev
for p in reraise steal steal_all fourbet squeeze isolate float cbet_small cbet_big stab barrel raise_bet value_big bb_defend; do run A_$p ev2g atlas_${p}_debug atlas; done
run A_defender_call ev2g defender_call none
run A_defender_raise ev2g defender_raise none
run A_skantbot8 ev2g skantbot8 none
# Part B other tables
for x in base_flags_off atlas_reraise atlas_steal_all atlas_fourbet defender_call defender_raise; do
  run B_${x}_ctl $x base_flags_off none
  run B_${x}_ev2g $x ev2g_debug ev
done
echo CHAIN_DONE
