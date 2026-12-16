#!/bin/bash
# takes the first line of queue_ev6.txt (ARM BOTDIR) until the file is empty; each arm: TOUGH then SOFT, seeds 73-96, 4 workers, then one re-run of matches with any bot_errors (run id <id>_retry)
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PATH=$PWD/pool/qual/bin:$PWD/sandbox_local:$PATH
D=results/experiments/realcode2; Q=$D/queue_ev6.txt
while [ -s $Q ]; do
  read -r arm bot < $Q; sed -i 1d $Q
  for scn in develop_strong develop_field; do
    id=rc2_${arm}_${scn}
    echo "$(date +%T) START $id"; .venv/bin/python $D/rc.py $arm $bot $scn 73-96 --workers 4 --run-id $id 2>&1 | tail -2
    only=$(.venv/bin/python - $id <<'PY'
import json,sys
o=[]
for l in open("results/runs/%s/matches.jsonl"%sys.argv[1]):
    r=json.loads(l)
    if r["status"]!="ok" or any((r.get("bot_errors") or {}).values()): o.append("%d:%d"%(r["spec"]["tag"]["seed"],r["spec"]["tag"]["rot"]))
print(",".join(o))
PY
)
    if [ -n "$only" ]; then echo "RETRY $id $only"; .venv/bin/python $D/rc.py ${arm}_retry $bot $scn 73-96 --workers 4 --run-id ${id}_retry --only $only 2>&1 | tail -2; fi
  done
  echo "$(date +%T) ARM_DONE $arm"
done
echo QUEUE_EMPTY
