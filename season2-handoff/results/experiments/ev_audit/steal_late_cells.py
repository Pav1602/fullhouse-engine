import json, gzip, statistics, sys
from collections import defaultdict, Counter
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0,S2)
from s9.ev_steal_tables import STEAL_TABLE
def load(n): return [json.loads(l) for l in gzip.open(S2+"/results/experiments/ev3/runs/"+n+".jsonl.gz","rt")]
recs=load("diag_ev2g")
c=Counter(); tot=0; nets=defaultdict(list); allf=defaultdict(list)
tabs=Counter()
for r in recs:
    t=r["spec"]["tag"]["table"]; tabs[t]+=1
    for p in r.get("probe",[]):
        if p.get("kind")=="steal" and p.get("bot")=="hero" and p.get("fired") and p["hand_num"]>=300:
            tot+=1; k=(p["group"],p["rank"]); c[k]+=1
            rel=p["net"]+(50 if p["rank"]==1 and p.get("owed")==50 else 0)
            nets[k].append(rel); allf[k].append(1.0 if p.get("all_fold") else 0.0)
print(tabs)
print("late (hand>=300) fired steals:",tot)
tn=[]; 
for k,n in c.most_common():
    print(k,n,"table V_cont %.1f"%STEAL_TABLE[k][2],"realised rel-net mean %.0f"%statistics.fmean(nets[k]),"allfold %.2f"%statistics.fmean(allf[k]))
    tn+=nets[k]
print("overall realised mean rel net per late steal %.0f"%statistics.fmean(tn))
