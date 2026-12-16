import json, gzip, statistics, sys, csv, math
from collections import defaultdict, Counter
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
m=lambda v:(statistics.fmean(v) if v else float('nan'))
# 1. dispersion of true per-(match,opener) fold rates under the crude probe (house)
d=defaultdict(lambda:[0,0])
for r in csv.DictReader(open(S2+"/results/experiments/probe_reraise/attempts_P1.csv")):
    if r["opener_response"]=="none" or float(r["opener_stack_bb"])<6: continue
    k=(r["match"],r["scenario"],r["opener_id"])
    d[k][0]+= r["opener_response"]=="fold"; d[k][1]+=1
big=[(f/n,n) for f,n in d.values() if n>=20]
rates=[x for x,_ in big]
print("P1 house: (match,opener) pairs with n>=20:",len(big),"mean %.3f sd %.3f"%(m(rates),statistics.pstdev(rates)),"expected binomial sd at mean n: %.3f"%math.sqrt(m(rates)*(1-m(rates))/m([n for _,n in big])))
qs=sorted(rates); print("quantiles 1%% %.2f 5%% %.2f 25%% %.2f 50%% %.2f 75%% %.2f"%(qs[len(qs)//100],qs[len(qs)//20],qs[len(qs)//4],qs[len(qs)//2],qs[3*len(qs)//4]),"share<0.6: %.3f"%m([x<0.6 for x in rates]))
# stack dependence of fold
sd=defaultdict(lambda:[0,0])
for r in csv.DictReader(open(S2+"/results/experiments/probe_reraise/attempts_P1.csv")):
    if r["opener_response"]=="none": continue
    s=float(r["opener_stack_bb"]); b="<6" if s<6 else ("6-15" if s<15 else ("15-30" if s<30 else ("30-60" if s<60 else ">=60")))
    sd[b][0]+= r["opener_response"]=="fold"; sd[b][1]+=1
print("fold by opener stack:",{k:(round(v[0]/v[1],3),v[1]) for k,v in sd.items()})
# 2. v12 run: held rows, the same opener's realised fold share on fired rows in the same match
p=S2+"/results/experiments/ev2/r12/matches.jsonl.gz"
res=[]; ab=Counter()
heldq=[]; 
for l in gzip.open(p,"rt"):
    r=json.loads(l); tag=r["spec"]["tag"]
    if tag.get("arm")!="A" or str(tag.get("table")) not in ("0","1","2","3","4"): continue
    per=defaultdict(lambda:{"fired":[], "held":[]})
    for x in r.get("probe",[]):
        if x.get("kind","rr")!="rr" or not x.get("opp"): continue
        if x.get("fired"): per[x["opener"]]["fired"].append(x)
        elif not x.get("guard"): per[x["opener"]]["held"].append(x)
    for op,v in per.items():
        fr=v["fired"]; hd=[h for h in v["held"] if h.get("p_milli",0)<700]
        nf=sum(1 for x in fr if x.get("opener_resp")=="fold")
        if hd:
            res.append((len(hd),len(fr),nf))
            # last fired hand vs held hands after it
            lastf=max([x["hand_num"] for x in fr],default=-1)
            ab["pairs_with_lowq_holds"]+=1
            if all(h["hand_num"]>lastf for h in hd) and len(hd)>=5: ab["abandoned(>=5 holds after last fire)"]+=1
        ab["pairs"]+=1
tot_h=sum(a for a,_,_ in res); 
print("v12 house: (match,opener) pairs",ab)
print("low-q held rows:",tot_h,"; openers' realised fold share on the fired rows of the same match (weighted by holds): %.3f"%(sum(a*(nf/n) for a,n,nf in res if n>0)/sum(a for a,n,nf in res if n>0)),"; holds in pairs with zero fires:",sum(a for a,n,nf in res if n==0))
b=Counter()
for a,n,nf in res:
    k="n_fired=0" if n==0 else ("1-2" if n<=2 else ("3-9" if n<10 else ">=10"))
    b[k]+=a
print("low-q holds by number of fires vs that opener in the match:",dict(b))
