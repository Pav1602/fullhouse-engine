import json, gzip, statistics
from collections import defaultdict, Counter
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
def load(n): return [json.loads(l) for l in gzip.open(S2+"/results/experiments/ev3/runs/"+n+".jsonl.gz","rt")]
m=lambda v: (statistics.fmean(v) if v else float('nan'))
for arm in ("conf_min_ind","meas_rec"):
    recs=load(arm)
    c=Counter(); byt=defaultdict(Counter)
    ex=[]
    for r in recs:
        t=r["spec"]["tag"]["table"]
        for p in r.get("probe",[]):
            if p.get("kind")!="rr4" or p.get("bot")!="hero": continue
            if p["base"] not in ("fold","call"): continue
            c["trig"]+=1; byt[t]["trig"]+=1
            dx=p.get("dx",{})
            mx=p["hero_stack"]+p["bet"]
            xt=p["x_start"]   # X's stack at start of hand
            mn=p["min_raise_to"]
            allin = mn>=mx or mn>0.4*min(mx,xt)
            if allin:
                c["allin_mode"]+=1; byt[t]["allin_mode"]+=1
                if xt<mx: c["allin_mode_x_shorter"]+=1; byt[t]["allin_x_shorter"]+=1
                if len(ex)<3: ex.append((t,p["hand_num"],mx,xt,mn,p["pot"],dx))
            if dx.get("ev4.allin"): c["dx_allin"]+=1
            if p.get("fired"):
                c["fired"]+=1; byt[t]["fired"]+=1
                if allin: c["fired_allin"]+=1; byt[t]["fired_allin"]+=1
            if xt< 40*100: c["x_under_40bb"]+=1
    print(arm,dict(c))
    for t in sorted(byt): print("   ",t,dict(byt[t]))
    for e in ex: print("   ex",e)
