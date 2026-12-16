#!/bin/bash
# Gate 1 subprocess chain (sequential, 10 workers each).  Run from season2-handoff/.
cd "$(dirname "$0")/../.."
P=.venv/bin/python
R="$P -m tools.gate1.run_gate1"
for fam_seeds in "ghost 201-224" "house 201-240"; do
  set -- $fam_seeds
  $R --family $1 --arm skb8 --seeds $2
  $R --family $1 --arm ev2g --seeds $2
  $R --family $1 --arm twin --seeds 201-202
done
echo CHAIN_MAIN_DONE
