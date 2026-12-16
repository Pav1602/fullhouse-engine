import json, gzip, statistics
from collections import defaultdict
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
m=lambda v:(statistics.fmean(v) if v else float('nan'))
BL={"small_blind":50,"big_blind":100}
d=defaultdict(lambda: defaultdict(list))
for l in gzip.open(S2+"/results/experiments/ev11/rec_dev/matches.jsonl.gz","rt"):
    rec=json.loads(l); t=rec["spec"]["tag"]
    if t["arm"]!="B": continue
    for x in rec.get("probe",[]):
        if x.get("pos") is None or x.get("opener_start") is None or x.get("opener_allin") or x.get("opener_resp") not in ("fold","call","raise","all_in") or x["opener_start"]<600: continue
        b=BL.get(x["pos"],0); mn=x["min_raise_to"]; cost=mn-b; W=x["pot"]-b
        k=(x["pos"],x["base"])
        d[k]["n"].append(1); d[k]["fold"].append(1.0 if x["opener_resp"]=="fold" else 0.0); d[k]["open"].append(x["open_to"])
        if x["opener_resp"]=="fold": d[k]["fnet"].append(x["net"]); d[k]["fW"].append(W)
        else: d[k]["cnet"].append(x["net"]+b); d[k]["ccost"].append(cost)
for k in sorted(d):
    v=d[k]
    print(k,"n",len(v["n"]),"open_to %.0f"%m(v["open"]),"opener fold %.3f"%m(v["fold"]),"V_fold/W %.3f"%(m(v["fnet"])/m(v["fW"]) if v["fnet"] else float('nan')),"cont loss per chip (rel fold) %.3f"%(m(v["cnet"])/m(v["ccost"]) if v["cnet"] else float('nan')))
