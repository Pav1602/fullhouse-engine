import json, gzip, statistics
from collections import defaultdict, Counter
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
def load(n): return [json.loads(l) for l in gzip.open(S2+"/results/experiments/ev3/runs/"+n+".jsonl.gz","rt")]
recs=load("meas_sq_probe")
role=defaultdict(lambda: Counter()); bad=0; tot=0
kdist=Counter()
af=defaultdict(lambda:[0,0])
for r in recs:
    pop="reference" if r["spec"]["tag"]["table"]=="reference_bots" else "house"
    for p in r.get("probe",[]):
        if not (p.get("kind")=="sq" and p.get("bot")=="hero" and p["base"] in ("fold","call") and p["our"] not in ("fold","call","check") and p.get("resp") is not None): continue
        tot+=1
        live=p["live"]; ot=p["open_to"]; pot=p["pot"]; bet=p["bet"]
        # dead blinds: 150 total posted; callers each put open_to (approx)
        nc=round((pot-150-ot)/ot) if bet==0 else None
        if bet>0:
            # hero is a blind; pot = 150 + ot + nc*ot (if other blind not caller)
            nc=round((pot-150-ot)/ot)
        if nc is None or nc<1 or nc>len(live)-1:
            bad+=1; continue
        nto=len(live)-1-nc
        resp=dict((b,a) for b,a in p["resp"])
        # resp may have duplicate ids? use list order
        rl=p["resp"]
        kdist[(pop,len(live))]+=1
        af[(pop,len(live))][0]+=bool(p["all_fold"]); af[(pop,len(live))][1]+=1
        names=["opener"]+["toact"]*nto+["caller"]*nc
        # first answers only: once someone raises, later answers face another raise
        raised=False
        answered={}
        for b,a in rl:
            if b in answered: continue
            answered[b]=(a,raised)
            if a in ("raise","all_in"): raised=True
        for b,nm in zip(live,names):
            if b in answered:
                a,after=answered[b]
                role[(pop,nm,"after_raise" if after else "first")][a]+=1
print("rows",tot,"unclassified",bad)
for k in sorted(role):
    c=role[k]; n=sum(c.values())
    print(k,n,"fold %.3f"%(c["fold"]/n),dict(c))
for k in sorted(kdist): print(k,kdist[k],"allfold %.3f"%(af[k][0]/af[k][1]))
