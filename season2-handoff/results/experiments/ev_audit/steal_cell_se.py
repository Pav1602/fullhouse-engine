import csv, statistics, math, sys
from collections import defaultdict
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0,S2)
from s9.ev_steal_tables import STEAL_TABLE
rows=defaultdict(list)
for r in csv.DictReader(open(S2+"/results/experiments/atlas/attempts_steal_all.csv")):
    if r["base_action"]!="fold" or r["kind"] in ("no_response","all_fold") or not r["min_behind_bb"] or float(r["min_behind_bb"])<3: continue
    rk={"SB":1,"BTN":2,"CO":3,"HJ":4,"UTG":5}.get(r["position"])
    if rk is None: continue
    rows[(r["population"],int(r["group"]),rk)].append(float(r["net"])+(50 if rk==1 else 0))
print("table V_cont +/- blended standard error (house rows, reference rows) per cell")
for rk in range(1,6):
    line=[]
    for g in range(1,11):
        h=rows.get(("house",g,rk),[]); r=rows.get(("reference",g,rk),[])
        if len(h)>1 and len(r)>1:
            se=math.sqrt((0.5*statistics.pstdev(h)/math.sqrt(len(h)))**2+(0.5*statistics.pstdev(r)/math.sqrt(len(r)))**2)
        else:
            se=float('nan')
        line.append("g%d:%.0f+/-%.0f(nh%d,nr%d)"%(g,STEAL_TABLE[(g,rk)][2],se,len(h),len(r)))
    print("rank",rk," ".join(line))
