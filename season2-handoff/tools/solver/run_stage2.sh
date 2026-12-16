#!/bin/bash
# Stage 2: S = 15, 20, 25, 30; open to 2.02 BB (our build: legacy_base.py open_size_bb 2.019452670472681); pool 4M deals, batches of 500k, 400 iterations
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
W=results/experiments/solver/work; O=results/experiments/solver/stage2
export OMP_NUM_THREADS=6 PF2_M=4000000
for S in 20 15 25 30; do
  nice -n 19 tools/solver/pfsolve2 solve $W/pool6_tr_15000000.pool $S 2.02 400 500000 $O/strat_S$S.strat $O/nodes_S$S.txt $W/pool6_ho_15000000.pool 6 > $O/log_S$S.txt 2>&1
done
echo STAGE2_DONE
