"""Does the net per probe attempt depend on effective stack depth? Reads probe_reraise/attempts_P1.csv."""
import csv, math, statistics, json
from collections import defaultdict
rows=list(csv.DictReader(open('results/experiments/probe_reraise/attempts_P1.csv')))
edges=[0,10,15,20,25,30,40,50,70,100,150,10**9]
def b(x):
    for i in range(len(edges)-1):
        if edges[i]<=x<edges[i+1]: return "%d-%s"%(edges[i], edges[i+1] if edges[i+1]<10**9 else "inf")
out={}
for name,fn in [("eff=min(hero,opener)",lambda r:min(float(r['hero_stack_bb']),float(r['opener_stack_bb']))),("hero",lambda r:float(r['hero_stack_bb'])),("opener",lambda r:float(r['opener_stack_bb']))]:
    g=defaultdict(list); f=defaultdict(int)
    for r in rows:
        k=b(fn(r)); g[k].append(float(r['hero_net_chips'])); f[k]+= r['opener_response']=='fold'
    print(name)
    out[name]={}
    for k in sorted(g,key=lambda s:int(s.split('-')[0])):
        v=g[k]; m=statistics.fmean(v); se=statistics.pstdev(v)/math.sqrt(len(v))
        print("  %-8s n=%6d net=%7.1f se=%5.1f fold=%.3f"%(k,len(v),m,se,f[k]/len(v)))
        out[name][k]=[len(v),m,se,f[k]/len(v)]
json.dump(out,open('results/experiments/ev1/stack_depth.json','w'),indent=1)
