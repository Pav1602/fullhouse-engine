import json, gzip, statistics, sys, csv, math
from collections import defaultdict, Counter
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
m=lambda v:(statistics.fmean(v) if v else float('nan'))
# house P1 mean net per cell (re-raise any hand), and rec base-call mean net per cell
cell=defaultdict(list)
for r in csv.DictReader(open(S2+"/results/experiments/probe_reraise/attempts_P1.csv")):
    if r["opener_response"]=="none" or float(r["opener_stack_bb"])<6: continue
    cell[(int(r["group"]),r["hero_pos"])].append(float(r["hero_net_chips"]))
P1={k:m(v) for k,v in cell.items()}
diag=json.load(open(S2+"/results/experiments/ev11/tables_diag.json"))
VC={}
for k,v in diag.items():
    g,p=k.split("|"); 
    VC[(int(g),p)]=v["vcall_house"][0]
BL={"small_blind":-50,"big_blind":-100}
p=S2+"/results/experiments/ev2/r12/matches.jsonl.gz"
hands=0; gain=defaultdict(float); cnt=Counter()
for l in gzip.open(p,"rt"):
    r=json.loads(l); tag=r["spec"]["tag"]
    if tag.get("arm")!="A" or str(tag.get("table")) not in ("0","1","2","3","4"): continue
    s=10000;n=0
    for d in r["per_hand_net"][tag["hero"]]:
        n+=1; s+=d
        if s<=0: break
    hands+=n
    for x in r.get("probe",[]):
        if x.get("kind","rr")!="rr" or not x.get("opp") or x.get("fired") or x.get("guard"): continue
        k=(x["group"],x["pos"]); q=x.get("p_milli",0)/1000
        band="q<0.7" if q<0.7 else "q>=0.7"
        if x["base"]=="call":
            base_v=VC.get(k)
            if base_v is None: continue
        else:
            base_v=BL.get(x["pos"],0)
        g=P1[k]-base_v
        gain[(x["base"],band)]+=g; cnt[(x["base"],band)]+=1
        gain[(x["base"],band,"actual_base_net")]+= x["net"]
print("hero hands",hands)
tot=0
for k in sorted(cnt):
    print(k,"rows/100 %.2f"%(100*cnt[k]/hands),"mean (P1 cell net - base value) %.0f chips"%(gain[k]/cnt[k]),"=> BB/100 %.2f"%(gain[k]/hands), "| actual base net on these rows %.0f"%(gain[k+("actual_base_net",)]/cnt[k]))
    tot+=gain[k]/hands
print("total BB/100 left on held rows (house, if these openers fold like the house average):",round(tot,2))
