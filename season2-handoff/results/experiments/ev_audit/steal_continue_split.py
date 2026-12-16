import csv, statistics
from collections import defaultdict
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
rows=[r for r in csv.DictReader(open(S2+"/results/experiments/atlas/attempts_steal_all.csv")) if r["base_action"]=="fold" and r["kind"]!="no_response" and r["min_behind_bb"] and float(r["min_behind_bb"])>=3 and r["position"] in ("SB","BTN","CO","HJ","UTG")]
RK={"SB":1,"BTN":2,"CO":3,"HJ":4,"UTG":5}
m=lambda v:(sum(v)/len(v) if v else float('nan'))
d=defaultdict(list)
for r in rows:
    rk=RK[r["position"]]; rel=float(r["net"])+(50 if rk==1 else 0)
    d[(r["population"],rk,r["kind"])].append(rel)
    d[(r["population"],"all",r["kind"])].append(rel)
for pop in ("house","reference"):
    for rk in (1,2,3,4,5,"all"):
        s=[]
        tot=sum(len(d[(pop,rk,k)]) for k in ("all_fold","called_one","called_many","reraised"))
        for k in ("all_fold","called_one","called_many","reraised"):
            v=d[(pop,rk,k)]
            s.append("%s n=%d (%.2f) mean %.0f"%(k,len(v),len(v)/max(1,tot),m(v)))
        cont=[x for k in ("called_one","called_many","reraised") for x in d[(pop,rk,k)]]
        print(pop,rk," | ".join(s),"| cont mean %.0f"%m(cont))
# by group for called_one, house
print("house called_one mean rel-net by group (all ranks):")
g=defaultdict(list); gr=defaultdict(list)
for r in rows:
    if r["population"]!="house": continue
    rk=RK[r["position"]]; rel=float(r["net"])+(50 if rk==1 else 0)
    if r["kind"]=="called_one": g[int(r["group"])].append(rel)
    if r["kind"]=="reraised": gr[int(r["group"])].append(rel)
print(" ".join("g%d:%.0f(n%d)"%(k,m(g[k]),len(g[k])) for k in sorted(g)))
print("house reraised by group:"," ".join("g%d:%.0f(n%d)"%(k,m(gr[k]),len(gr[k])) for k in sorted(gr)))
