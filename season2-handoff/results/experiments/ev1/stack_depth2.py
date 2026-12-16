"""Finer look at the short-stack region and by hand group (probe_reraise/attempts_P1.csv)."""
import csv, math, statistics
from collections import defaultdict
rows=list(csv.DictReader(open('results/experiments/probe_reraise/attempts_P1.csv')))
def stat(v): return len(v), statistics.fmean(v), statistics.pstdev(v)/math.sqrt(len(v))
g=defaultdict(list); fo=defaultdict(list)
for r in rows:
    o=float(r['opener_stack_bb']); k=min(int(o),12) if o<12 else 12
    g[k].append(float(r['hero_net_chips'])); fo[k].append(r['opener_response']=='fold')
print("opener stack (bb, int part) at hand start")
for k in sorted(g):
    n,m,se=stat(g[k]); print(" %2d n=%5d net=%7.1f se=%5.1f fold=%.3f"%(k,n,m,se,statistics.fmean(fo[k])))
print("by group, opener<8bb vs >=15bb  (net, n)")
for grp in range(1,11):
    a=[float(r['hero_net_chips']) for r in rows if int(r['group'])==grp and float(r['opener_stack_bb'])<8]
    b=[float(r['hero_net_chips']) for r in rows if int(r['group'])==grp and float(r['opener_stack_bb'])>=15]
    print(" g%d short n=%4d net=%7.1f | deep n=%6d net=%7.1f"%(grp,len(a),statistics.fmean(a),len(b),statistics.fmean(b)))
# response mix when short
c=defaultdict(int)
for r in rows:
    if float(r['opener_stack_bb'])<8: c[r['opener_response']]+=1
print(dict(c))
