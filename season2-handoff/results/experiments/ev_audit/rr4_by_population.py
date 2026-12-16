import json, gzip, statistics, sys
from collections import defaultdict, Counter
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
def load(n): return [json.loads(l) for l in gzip.open(S2+"/results/experiments/ev3/runs/"+n+".jsonl.gz","rt")]
recs=load("meas_probe_min")
m=lambda v: (statistics.fmean(v) if v else float('nan'))
rows=[]
for r in recs:
    pop="reference" if r["spec"]["tag"]["table"]=="reference_bots" else "house"
    for p in r.get("probe",[]):
        if p.get("kind")=="rr4" and p.get("bot")=="hero" and p["base"] in ("fold","call") and p["our"] not in ("fold","call","check") and p.get("x_resp") is not None:
            rows.append((pop,p))
print("sample row:", rows[0][1])
def cost(p):
    a=p["our"]; to=p["hero_stack"]+p["bet"] if a=="all_in" else a
    return to-p["bet"]
for pop in ("house","reference"):
    rs=[p for q,p in rows if q==pop]
    f=[p for p in rs if p["x_resp"]=="fold"]; c=[p for p in rs if p["x_resp"]!="fold"]
    print(pop,"n",len(rs),"fold share %.3f"%(len(f)/len(rs)),"pot %.0f"%m([p["pot"] for p in rs]),"cost %.0f"%m([cost(p) for p in rs]),
          "| fold: out %.0f pot %.0f"%(m([p["net"]+p["bet"] for p in f]),m([p["pot"] for p in f])),
          "| cont: out %.0f cost %.0f pot %.0f ratio out/cost %.3f"%(m([p["net"]+p["bet"] for p in c]),m([cost(p) for p in c]),m([p["pot"] for p in c]), m([p["net"]+p["bet"] for p in c])/m([cost(p) for p in c])),
          "allin share %.3f"%m([1.0 if p["our"]=="all_in" else 0.0 for p in rs]), Counter(p["x_resp"] for p in rs))
    # by x response
    for resp in ("call","raise","all_in"):
        cc=[p for p in c if p["x_resp"]==resp]
        if cc: print("    resp",resp,"n",len(cc),"out %.0f cost %.0f"%(m([p["net"]+p["bet"] for p in cc]),m([cost(p) for p in cc])))
allr=[p for q,p in rows]
print("row-weighted pot %.0f cost %.0f"%(m([p["pot"] for p in allr]),m([cost(p) for p in allr])))
# bins of x_to / open
print(Counter(k for q,p in rows for k in p.keys()).most_common(40))
