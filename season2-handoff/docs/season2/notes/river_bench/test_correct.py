from rsolver import *
import random, sys
random.seed(1); np.random.seed(1)
P,S=1000,2000
nodes=build_tree(P,S,[0.5,1.0])
print("tree nodes",len(nodes),"decision",sum(n.kind=="dec" for n in nodes))
worst=0
for trial in range(6):
    board=random.sample(range(52),5)
    combos=all_combos(board); ranks=rank_combos(board,combos)
    g=Game(board,combos,ranks,nodes)
    ok,sg=g.dense()
    for _ in range(3):
        r=np.random.rand(g.N)*(np.random.rand(g.N)<0.6)
        fast=g.sd_unit(r); ref=sg@r
        f2=g.compat(r); r2=ok@r
        worst=max(worst,np.abs(fast-ref).max(),np.abs(f2-r2).max())
print("N=",g.N,"max abs diff fast vs dense (sd and fold), unit weights in [0,1]:",worst)
