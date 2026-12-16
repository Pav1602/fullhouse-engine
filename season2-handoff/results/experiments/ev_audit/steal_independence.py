import csv, statistics
from collections import defaultdict, Counter
import os; S2=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
rows=list(csv.DictReader(open(S2+"/results/experiments/atlas/attempts_steal_all.csv")))
for pop in ("house","reference"):
    print("=====",pop)
    cond=defaultdict(lambda: [0,0]); cond2=defaultdict(lambda:[0,0]); marg=defaultdict(lambda:[0,0])
    allf=defaultdict(lambda:[0,0])
    for r in rows:
        if r["population"]!=pop or r["kind"]=="no_response": continue
        if not r["min_behind_bb"] or float(r["min_behind_bb"])<3: continue
        resp=[x.split(":") for x in r["behind_resp"].split(";") if x]
        pos=r["position"]
        prev_all_fold=True
        for role,typ,a in resp:
            if a.startswith("after_raise"): break
            f = (a=="fold")
            marg[(pos,role)][0]+=f; marg[(pos,role)][1]+=1
            if prev_all_fold:
                cond[(pos,role)][0]+=f; cond[(pos,role)][1]+=1
            else:
                cond2[(pos,role)][0]+=f; cond2[(pos,role)][1]+=1
            if not f: prev_all_fold=False
        allf[pos][0]+= (r["kind"]=="all_fold"); allf[pos][1]+=1
    for pos in ("SB","BTN","CO","HJ","UTG"):
        roles=[k[1] for k in marg if k[0]==pos]
        order=[x for x in ("HJ","CO","BTN","SB","BB") if x in roles]
        prod_m=1.0; prod_c=1.0; s=[]
        for role in order:
            a,b=marg[(pos,role)]; c,d=cond[(pos,role)]; e,f=cond2[(pos,role)]
            prod_m*=a/b; prod_c*= (c/d if d else 1)
            s.append("%s marg %.3f |prevfold %.3f (n%d) |prevcont %.3f (n%d)"%(role,a/b,c/d if d else float('nan'),d,e/f if f else float('nan'),f))
        print(pos,"allfold %.3f n=%d"%(allf[pos][0]/allf[pos][1],allf[pos][1]),"prod marg %.3f prod cond %.3f"%(prod_m,prod_c), " || ".join(s))
