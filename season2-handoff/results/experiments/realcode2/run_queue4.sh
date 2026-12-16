#!/bin/bash
# lines of queue4.txt: "real ARM BOTDIR" (both real-entry tables, seeds 73-96) or "fc ARM BOTDIR" (forecast develop field, seeds 101-124). 4 workers; one re-run of matches with any bot_errors.
cd /home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff
export PATH=$PWD/pool/qual/bin:$PWD/sandbox_local:$PATH
D=results/experiments/realcode2; Q=$D/queue4.txt; FD=results/experiments/forecast
errlist(){ .venv/bin/python - $1 <<'PY'
import json,sys
o=[]
for l in open("results/runs/%s/matches.jsonl"%sys.argv[1]):
    r=json.loads(l)
    if r["status"]!="ok" or any((r.get("bot_errors") or {}).values()): o.append("%d:%d"%(r["spec"]["tag"]["seed"],r["spec"]["tag"]["rot"]))
print(",".join(o))
PY
}
# finish the ev6 soft arm started by run_queue3.sh (still running)
while ! grep -q "DONE rc2_ev6_dbg_develop_field" $D/run_queue3.log; do sleep 10; done
only=$(errlist rc2_ev6_dbg_develop_field); if [ -n "$only" ]; then echo "RETRY ev6 soft $only"; .venv/bin/python $D/rc.py ev6_dbg_retry results/experiments/ev3/frozen/ev6_debug develop_field 73-96 --workers 4 --run-id rc2_ev6_dbg_develop_field_retry --only $only 2>&1 | tail -2; fi
echo "ARM_DONE ev6"
while [ -s $Q ]; do
  read -r kind arm bot < $Q; sed -i 1d $Q
  if [ "$kind" = real ]; then
    for scn in develop_strong develop_field; do
      id=rc2_${arm}_${scn}; echo "$(date +%T) START $id"; .venv/bin/python $D/rc.py $arm $bot $scn 73-96 --workers 4 --run-id $id 2>&1 | tail -2
      only=$(errlist $id); if [ -n "$only" ]; then echo "RETRY $id $only"; .venv/bin/python $D/rc.py ${arm}_retry $bot $scn 73-96 --workers 4 --run-id ${id}_retry --only $only 2>&1 | tail -2; fi
    done
  else
    .venv/bin/python $FD/mk_arm.py $arm $bot 2 > /dev/null; id=fp2_$arm; echo "$(date +%T) START $id"
    .venv/bin/python $FD/fc.py specs $id $FD/specs_part2_$arm.json --workers 4 2>&1 | tail -2
  fi
  echo "$(date +%T) ARM_DONE $arm"
done
echo QUEUE_EMPTY
