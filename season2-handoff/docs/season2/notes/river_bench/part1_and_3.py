from rsolver import *
import random, statistics as st
random.seed(5)
ts=[]
for _ in range(20):
    board=random.sample(range(52),5); combos=all_combos(board)
    t=time.perf_counter(); rank_combos(board,combos); ts.append((time.perf_counter()-t)*1000)
print("PART1 combos",len(combos),"median ms",round(st.median(ts),2),"min",round(min(ts),2),"max",round(max(ts),2))
# Part 3: tiny tree, one river card, N=1035 uniform, measure ms/iter and iters to <1%/0.3%
P,S=1000,2000
for P_,lbl in ((1000,"P=1000"),(3000,"P=3000 (bigger pot, S=2000 stays)")):
    nodes=build_tree(P_,S,[0.75])
    board=random.sample(range(52),5); combos=all_combos(board); ranks=rank_combos(board,combos)
    # river-card subgame: 4 board cards + river => 5 board; hole combos 1081 here (turn would have 1035 per river card)
    g=Game(board,combos,ranks,nodes); w=np.ones(g.N)
    sol=Solver(g,w,w)
    t=time.perf_counter()
    for _ in range(100): sol.iterate()
    ms=(time.perf_counter()-t)/100*1000
    sol=Solver(g,w,w); 
    for _ in range(200): sol.iterate()
    e=sol.exploit()/P_*100
    print("PART3 tiny tree",lbl,"nodes",len(nodes),"ms/iter",round(ms,2),"expl%% after 200 iters",round(e,3))
