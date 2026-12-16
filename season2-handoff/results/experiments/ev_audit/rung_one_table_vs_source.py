import csv, sys
from collections import defaultdict
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0,S2)
from s9.ev_tables12 import EV_TABLE12 as T
BL={"small_blind":50,"big_blind":100}
m=lambda v: (sum(v)/len(v) if v else float('nan'))
rows=[r for r in csv.DictReader(open(S2+"/results/experiments/probe_reraise/attempts_P1.csv")) if r["opener_response"]!="none" and float(r["opener_stack_bb"])>=6]
print("house P1 rows",len(rows))
print("pos | n | actual W(pot-bet) | formula V_fold | true V_fold | formula V_cont | true V_cont | BE formula | BE true(thr 0) | BE true (thr -blind) | fold rate")
for pos in ("big_blind","small_blind","button","cutoff","earlier"):
    b=BL.get(pos,0)
    fv=[];tv=[];fc=[];tc=[];Ws=[];n=0;nf=0
    for r in rows:
        if r["hero_pos"]!=pos: continue
        n+=1
        g=int(r["group"]); ot=float(r["open_to"])
        # actual W in play = pot - bet. If opener is SB the pot is 100+open_to, else 150+open_to
        pot = (100+ot) if r["opener_pos"]=="small_blind" else (150+ot)
        W=pot-b
        rt=r["reraise_to"]; cost=(float(rt) if rt!="all_in" else float(r["hero_stack_bb"])*100)-b
        c=T[(g,pos)]
        vf=c[1]*W/c[3]; vc=c[2]*cost/c[4]
        net=float(r["hero_net_chips"])
        Ws.append(W)
        if r["opener_response"]=="fold":
            nf+=1; fv.append(vf); tv.append(net)
        else:
            fc.append(vc); tc.append(net)
    # formula means over all rows for V_fold/V_cont
    FV=m(fv); TV=m(tv); FC=m(fc); TC=m(tc)
    be_f=-FC/(FV-FC); be_t=-TC/(TV-TC); be_tb=(-b-TC)/(TV-TC)
    print("%-11s %6d  W %.0f | Vf formula %.0f true %.0f (ratio %.2f) | Vc formula %.0f true %.0f (ratio %.2f) | BE formula %.3f  true@0 %.3f  true@-blind %.3f | fold %.3f"%(pos,n,m(Ws),FV,TV,FV/TV,FC,TC,FC/TC,be_f,be_t,be_tb,nf/n))
print(sorted(set(r["opener_pos"] for r in rows)))
# fold rate by opener type
d=defaultdict(lambda:[0,0])
for r in rows:
    d[r["opener_type"]][0]+= r["opener_response"]=="fold"; d[r["opener_type"]][1]+=1
for k,v in sorted(d.items()): print(k, v[1], "fold %.3f"%(v[0]/v[1]))
