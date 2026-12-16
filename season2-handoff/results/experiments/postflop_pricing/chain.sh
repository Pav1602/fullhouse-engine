#!/bin/bash
cd "$(dirname "$0")"
P=../../../.venv/bin/python
for ps in "A1 1" "A2 1" "A1 2" "A2 2"; do set -- $ps; nice -n 19 $P pp_run.py cf $1 $2 >> logs/chain.log 2>&1; done
# Rule B: house tables only (coordinator: time), pass 1 then 2
for r in B Bc; do for k in 1 2; do
  mkdir -p forced_house/${r}_p$k; for f in forced/${r}_p$k/pp_develop_one_*.json forced/${r}_p$k/pp_develop_mixed_*.json; do [ -e "$f" ] && cp $f forced_house/${r}_p$k/; done
done; done
for ps in "B 1" "Bc 1" "B 2" "Bc 2"; do set -- $ps; FORCED_DIR=forced_house nice -n 19 $P pp_run.py cf $1 $2 >> logs/chain.log 2>&1; done
echo chain done >> logs/chain.log
