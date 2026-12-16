#!/bin/bash
# Atlas runs, one arm at a time, 8 matches in parallel; resumes finished matches. Run from season2-handoff/.
cd "$(dirname "$0")/../../.."
PY=.venv/bin/python; E=results/experiments/atlas
while pgrep -f "atlas/run_probe.py base" >/dev/null; do sleep 10; done
for n in base steal cbet_small barrel stab squeeze cbet_big steal_all float raise_bet fourbet isolate; do
  if [ ! -f $E/$n/DONE ]; then
    $PY $E/run_probe.py $n --workers 8 >> $E/$n.log 2>&1 && touch $E/$n/DONE
  fi
  if [ "$n" != base ] && [ -f $E/$n/DONE ] && [ ! -f $E/$n/summary.json ]; then $PY $E/analyze.py $n >> $E/$n.log 2>&1; fi
done
echo done > $E/ALL_DONE
