#!/bin/bash
# Stage 2 chain: base arm on the three-handed scenarios (the heads-up base arm is run `short_base_hu`), then each gated probe's A arm
# on all scenarios (heads-up and three-handed), 10 seeds, subprocess mode, 6 workers. Run from S2. Resumable (finished matches are skipped).
cd "$(dirname "$0")/../../.."
PY=.venv/bin/python; E=results/experiments/short
[ -f $E/DONE_base3h ] || { $PY $E/run_short.py --b bots/variants/base_flags_off --arms B --mode 3h --seeds 10 --workers 6 --run-id short_base_3h --stats >> $E/run_all.log 2>&1 && touch $E/DONE_base3h; }
for n in steal_all reraise cbet_small cbet_big stab barrel float fourbet bb_defend value_big; do
  [ -f $E/DONE_$n ] || { $PY $E/run_short.py --a bots/variants/sh_${n}_debug --b bots/variants/base_flags_off --arms A --mode all --seeds 10 --workers 6 --run-id short_sh_$n --collect >> $E/run_all.log 2>&1 && touch $E/DONE_$n; }
done
echo finished > $E/ALL_DONE
