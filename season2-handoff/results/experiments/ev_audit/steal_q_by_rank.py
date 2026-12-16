import json, gzip, sys
from collections import defaultdict, Counter
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import os
for arm in ("steal","ev2"):
    p=S2+"/results/experiments/ev2/%s/matches.jsonl.gz"%arm
    if not os.path.exists(p): print("missing",p); continue
    agg=defaultdict(lambda: [0,0.0,0,0.0])   # (pop, rank) -> fired n, sum q, allfold, sum net-rel
    shown=False
    keys=Counter()
    for l in gzip.open(p,"rt"):
        r=json.loads(l)
        tag=r["spec"]["tag"]
        if tag.get("arm") not in (None,"A") : 
            pass
        pop="reference" if "reference" in str(tag.get("table")) else ("house" if str(tag.get("table")).startswith("develop") else str(tag.get("table")))
        for x in r.get("probe",[]):
            if x.get("kind")!="steal": continue
            keys.update(x.keys())
            if not shown and x.get("fired"):
                print(arm,"tag",tag); print("row",x); shown=True
            if x.get("fired") and x.get("rank") is not None:
                a=agg[(pop,x["rank"])]
                a[0]+=1; a[1]+=(x.get("q_milli") or 0)/1000.0
                if "all_fold" in x: a[2]+=bool(x["all_fold"])
                elif "resp" in x: a[2]+= all(v=="fold" for _,v in x["resp"]) if x["resp"] else 0
    print(arm, keys.most_common(30))
    for k in sorted(agg):
        a=agg[k]
        print("  ",k,"fired",a[0],"mean Q %.3f"%(a[1]/a[0]),"allfold %.3f"%(a[2]/a[0]))
