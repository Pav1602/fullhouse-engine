#!/bin/bash
# Careful rungs from a short start: ev2 (both rungs), ev2_r12 (re-raise only), ev2_steal (steal only), NOT gated, as shipped (existing debug twins,
# no rebuild). Same scenarios, seeds, rotations and base arm as the gated probes. Waits for the gated chain (run_all.sh) to finish. Run from S2.
cd "$(dirname "$0")/../../.."
PY=.venv/bin/python; E=results/experiments/short
while [ ! -f $E/ALL_DONE ]; do sleep 30; done
for n in ev2_r12 ev2_steal ev2; do
  [ -f $E/DONE_ev_$n ] || { $PY $E/run_short.py --a bots/variants/${n}_debug --b bots/variants/base_flags_off --arms A --mode all --seeds 10 --workers 6 --run-id short_ev_$n --ev >> $E/run_ev2.log 2>&1 && touch $E/DONE_ev_$n; }
done
echo finished > $E/EV_DONE
