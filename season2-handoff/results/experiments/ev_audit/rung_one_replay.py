import json, gzip, statistics, sys, csv, math
from collections import defaultdict, Counter
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0,S2)
from s9.ev_tables12 import EV_TABLE12 as T, M_PRIOR12 as M
m=lambda v:(statistics.fmean(v) if v else float('nan'))
BL={"small_blind":50,"big_blind":100}
def load(path): return [json.loads(l) for l in gzip.open(path,"rt")]
def hero_hands(rec,hero):
    s,n=10000,0
    for d in rec["per_hand_net"][hero]:
        n+=1; s+=d
        if s<=0: break
    return n
# corrected constants from P1/R1 (per-population normalised)
def rd(fn):
    acc=defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader(open(S2+"/results/experiments/probe_reraise/"+fn)):
        if r["opener_response"]=="none" or float(r["opener_stack_bb"])<6: continue
        p=r["hero_pos"]; b=BL.get(p,0); ot=float(r["open_to"])
        pot=(100+ot) if r["opener_pos"]=="small_blind" else (150+ot)
        W=pot-b; rt=r["reraise_to"]; cost=(float(rt) if rt!="all_in" else float(r["hero_stack_bb"])*100)-b
        net=float(r["hero_net_chips"]); g=int(r["group"])
        if r["opener_response"]=="fold":
            acc[("f",p)]["net"].append(net); acc[("f",p)]["W"].append(W)
        else:
            for k in (("c",p),("c",p,g)):
                acc[k]["net"].append(net); acc[k]["cost"].append(cost)
    return acc
H=rd("attempts_P1.csv"); R=rd("attempts_R1.csv")
POS=("big_blind","small_blind","button","cutoff","earlier")
lam={p: m(H[("f",p)]["net"])/m(H[("f",p)]["W"]) for p in POS}
def kap(A,key,b): return (m(A[key]["net"])+b)/m(A[key]["cost"])
kap_r={p:kap(R,("c",p),BL.get(p,0)) for p in POS}; kap_hpos={p:kap(H,("c",p),BL.get(p,0)) for p in POS}
def vcont_new(pos,g,cost):
    b=BL.get(pos,0)
    kh=kap(H,("c",pos,g),b) if len(H[("c",pos,g)]["net"])>=10 else kap_hpos[pos]
    return -b + (0.5*kh+0.5*kap_r[pos])*cost
diag=json.load(open(S2+"/results/experiments/ev11/tables_diag.json"))
def sim(path, label, vcall_key):
    VC={}
    for k,v in diag.items():
        g,p=k.split("|"); VC[(int(g),p)]=v[vcall_key][0]
    recs=load(path)
    out=defaultdict(float); fires=Counter(); hands=0; nrows=0
    for rec in recs:
        t=rec["spec"]["tag"]
        if t["arm"]!="B": continue
        hands+=hero_hands(rec,t["hero"])
        rows=[x for x in rec.get("probe",[]) if x.get("pos") is not None and x.get("opener_start") is not None and not x.get("opener_allin") and x.get("base") in ("fold","call") and x.get("opener_resp") in ("fold","call","raise","all_in") and x["opener_start"]>=600]
        rows.sort(key=lambda x:x["hand_num"])
        variants=("crude","current","vfold_only","vfold+thr","values","values+pool","current+pool","vcont_only","thr_only")
        cnt={v:defaultdict(lambda:[0.0,0.0]) for v in variants}
        for x in rows:
            nrows+=1
            pos=x["pos"]; g=x["group"]; b=BL.get(pos,0)
            W=x["pot"]-b; mn=x["min_raise_to"]; mx=x["hero_stack"]+b; amt=mn if mn<mx else mx; cost=amt-b
            cell=T[(g,pos)]; op=x["opener"]
            vcall=cell[5]
            hold_pay = -b if x["base"]=="fold" else (VC.get((g,pos)) if VC.get((g,pos)) is not None else cell[5])
            fire_pay = x["net"]
            isfold = x["opener_resp"]=="fold"
            for v in variants:
                c=cnt[v]
                if v=="crude": fire=True
                else:
                    f,n=c[op]
                    if "pool" in v:
                        fo=sum(a for k,(a,_) in c.items() if k!=op); no=sum(bn for k,(_,bn) in c.items() if k!=op)
                        mm=(fo+M*2.0)/(no+2.0)
                    else: mm=M
                    q=(f+mm*2.0)/(n+2.0)
                    vf_old=cell[1]*W/cell[3]; vc_old=cell[2]*cost/cell[4]; vf_new=lam[pos]*W; vc_new=vcont_new(pos,g,cost)
                    t0=0.0 if x["base"]=="fold" else vcall; t1=-b if x["base"]=="fold" else vcall
                    if v.startswith("current"): thr,e=t0,q*vf_old+(1-q)*vc_old
                    elif v=="vfold_only": thr,e=t0,q*vf_new+(1-q)*vc_old
                    elif v=="vfold+thr": thr,e=t1,q*vf_new+(1-q)*vc_old
                    elif v=="vcont_only": thr,e=t0,q*vf_old+(1-q)*vc_new
                    elif v=="thr_only": thr,e=t1,q*vf_old+(1-q)*vc_old
                    else: thr,e=t1,q*vf_new+(1-q)*vc_new
                    fire = (thr is not None) and e>thr
                if fire:
                    out[v]+=fire_pay; fires[v]+=1
                    c[op][0]+=isfold; c[op][1]+=1
                else:
                    out[v]+=hold_pay
            out["oracle_hold_all"]+=hold_pay
    print(label,"hero hands",hands,"rows",nrows)
    base=out["oracle_hold_all"]
    for v in ("crude","current","thr_only","vfold_only","vcont_only","vfold+thr","values","current+pool","values+pool"):
        print("   %-14s fires/100 %.2f   BB/100 vs never firing %+.2f"%(v,100*fires[v]/hands,(out[v]-base)/hands))
sim(S2+"/results/experiments/ev11/rec_dev/matches.jsonl.gz","HOUSE (5 develop tables, seeds 1-10)","vcall_house")
sim(S2+"/results/experiments/ev11/rec_ref/matches.jsonl.gz","REFERENCE bots (seeds 1-10)","vcall_ref")
