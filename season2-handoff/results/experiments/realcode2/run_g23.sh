#!/bin/bash
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PATH=$PWD/pool/qual/bin:$PWD/sandbox_local:$PATH
D=results/experiments/realcode2; F=results/experiments/ev3/frozen
for scn in develop_strong develop_field; do for j in "g23_ev8t $F/ev8t" "g23_ev3g $F/ev3g"; do
  set -- $j; id=rc2_$1_$scn; echo "$(date +%T) START $id"
  .venv/bin/python $D/rc.py $1 $2 $scn 97-120 --workers 3 --run-id $id 2>&1 | tail -2
  only=$(.venv/bin/python - $id <<'PY'
import json,sys
o=[]
for l in open("results/runs/%s/matches.jsonl"%sys.argv[1]):
    r=json.loads(l)
    if r["status"]!="ok" or any((r.get("bot_errors") or {}).values()): o.append("%d:%d"%(r["spec"]["tag"]["seed"],r["spec"]["tag"]["rot"]))
print(",".join(o))
PY
)
  if [ -n "$only" ]; then echo "RETRY $id $only"; .venv/bin/python $D/rc.py $1_retry $2 $scn 97-120 --workers 3 --run-id ${id}_retry --only $only 2>&1 | tail -2; fi
done; done
echo ALL_DONE
