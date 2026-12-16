import json, gzip, statistics, sys
from collections import defaultdict, Counter
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
def load(n): return [json.loads(l) for l in gzip.open(S2+"/results/experiments/ev3/runs/"+n+".jsonl.gz","rt")]
m=lambda v: (statistics.fmean(v) if v else float('nan'))
def cost(p):
    a=p["our"]; to=p["hero_stack"]+p["bet"] if a=="all_in" else a
    return to-p["bet"]
out=lambda p: p["net"]+p["bet"]
# ---- rr4 by group
recs=load("meas_probe_min")
rows=[]
for r in recs:
    pop="reference" if r["spec"]["tag"]["table"]=="reference_bots" else "house"
    for p in r.get("probe",[]):
        if p.get("kind")=="rr4" and p.get("bot")=="hero" and p["base"] in ("fold","call") and p["our"] not in ("fold","call","check") and p.get("x_resp") is not None:
            rows.append((pop,p))
print("RR4 per group: house cont out/cost/ratio | ref cont out/cost/ratio")
for g in range(1,11):
    h=[p for q,p in rows if q=="house" and p["group"]==g and p["x_resp"]!="fold"]
    r=[p for q,p in rows if q=="reference" and p["group"]==g and p["x_resp"]!="fold"]
    print(g, len(h), "%.0f %.0f %.3f"%(m([out(p) for p in h]),m([cost(p) for p in h]),m([out(p) for p in h])/m([cost(p) for p in h])), "|", len(r), "%.0f %.0f %.3f"%(m([out(p) for p in r]),m([cost(p) for p in r]),m([out(p) for p in r])/m([cost(p) for p in r])))
# X 3-bet size relative to open, fold rate by size
print("RR4 house: X fold rate by x_to/open_to bin")
b=defaultdict(list)
for q,p in rows:
    if q!="house": continue
    ratio=p["x_to"]/max(1,p["open_to"])
    k="min(<=2.05)" if ratio<=2.05 else ("2.05-3.25" if ratio<3.25 else ("3.25-4.25" if ratio<4.25 else ">4.25"))
    b[k].append(p)
for k,v in b.items():
    c=[p for p in v if p["x_resp"]!="fold"]
    print("  ",k,len(v),"fold %.3f"%m([1.0 if p["x_resp"]=="fold" else 0.0 for p in v]),"pot %.0f cost %.0f"%(m([p["pot"] for p in v]),m([cost(p) for p in v])),"cont out %.0f"%m([out(p) for p in c]))
# by table
print("RR4 fold share by table")
bt=defaultdict(list)
for r in recs:
    for p in r.get("probe",[]):
        if p.get("kind")=="rr4" and p.get("bot")=="hero" and p["base"] in ("fold","call") and p["our"] not in ("fold","call","check") and p.get("x_resp") is not None:
            bt[r["spec"]["tag"]["table"]].append(p)
for k,v in bt.items():
    c=[p for p in v if p["x_resp"]!="fold"]
    print("  ",k,len(v),"fold %.3f"%m([1.0 if p["x_resp"]=="fold" else 0.0 for p in v]),"cont out %.0f cost %.0f"%(m([out(p) for p in c]),m([cost(p) for p in c])))
# ---- squeeze
recs=load("meas_sq_probe")
rows=[]
for r in recs:
    pop="reference" if r["spec"]["tag"]["table"]=="reference_bots" else "house"
    for p in r.get("probe",[]):
        if p.get("kind")=="sq" and p.get("bot")=="hero" and p["base"] in ("fold","call") and p["our"] not in ("fold","call","check") and p.get("resp") is not None:
            rows.append((pop,p))
print("SQ sample:", rows[0][1])
for pop in ("house","reference"):
    rs=[p for q,p in rows if q==pop]
    f=[p for p in rs if p["all_fold"]]; c=[p for p in rs if not p["all_fold"]]
    print(pop,"n",len(rs),"allfold %.3f"%(len(f)/max(1,len(rs))),"pot %.0f cost %.0f"%(m([p["pot"] for p in rs]),m([cost(p) for p in rs])),"| fold out %.0f pot %.0f"%(m([out(p) for p in f]),m([p["pot"] for p in f])),"| cont out %.0f cost %.0f ratio %.3f"%(m([out(p) for p in c]),m([cost(p) for p in c]),m([out(p) for p in c])/m([cost(p) for p in c])))
