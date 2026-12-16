from rsolver import *
import sys, json, random
P,S=1000,2000
def make_game(board,w_oop,w_ip,nodes,combos,ranks):
    keep=np.where((w_oop>0)|(w_ip>0))[0]
    cs=[combos[i] for i in keep]
    g=Game(board,cs,ranks[keep],nodes)
    # map weights to sorted order
    order=np.argsort(ranks[keep],kind="stable")
    return g,w_oop[keep][order],w_ip[keep][order]
def top_k(w,k):
    out=np.zeros_like(w); idx=np.argsort(-w,kind="stable")[:k]; out[idx]=w[idx]; return out
def ranges(kind,rng,ranks):
    n=len(ranks)
    if kind=="random300-600":
        ws=[]
        for _ in range(2):
            k=int(rng.integers(300,601)); w=np.zeros(n); idx=rng.choice(n,k,replace=False); w[idx]=rng.random(k)+0.05; ws.append(w)
        return ws
    if kind=="uniform_all": return [np.ones(n),np.ones(n)]
    if kind=="strength_biased":  # OOP condensed/medium, IP polarised: weights depend on hand strength percentile
        pct=np.argsort(np.argsort(ranks,kind="stable"),kind="stable")/(n-1)
        return [np.exp(-((pct-0.6)/0.25)**2)+0.02, 0.1+ (pct>0.8)*1.0+(pct<0.25)*0.6]
def timed_solve(sol,thresholds,maxit,maxsec,every=5):
    """run; exclude BR time from clock; return time-to-threshold (iters, wall, cpu)."""
    res={th:None for th in thresholds}; wall=cpu=0.0; it=0; hist=[]
    while it<maxit and wall<maxsec and any(v is None for v in res.values()):
        w0=time.perf_counter();c0=time.process_time()
        for _ in range(every): sol.iterate()
        wall+=time.perf_counter()-w0;cpu+=time.process_time()-c0; it+=every
        e=sol.exploit()/P*100
        for th in thresholds:
            if res[th] is None and e<th: res[th]=(it,wall,cpu)
        hist.append((it,e))
    return res,hist,wall,cpu,it
if __name__=="__main__":
    kind=sys.argv[1]; cut=int(sys.argv[2]); seed=int(sys.argv[3]) if len(sys.argv)>3 else 0
    maxsec=float(sys.argv[4]) if len(sys.argv)>4 else 25
    rng=np.random.default_rng(seed); random.seed(seed)
    nodes=build_tree(P,S,[0.5,1.0])
    board=random.sample(range(52),5)
    combos=all_combos(board); ranks=rank_combos(board,combos)
    w=ranges(kind,rng,ranks)
    if cut: w=[top_k(x,cut) for x in w]
    g,wo,wi=make_game(board,w[0],w[1],nodes,combos,ranks)
    sol=Solver(g,wo,wi)
    # ms/iter (pure iterate), 40 iterations on a fresh solver
    t0=time.perf_counter();c0=time.process_time()
    for _ in range(40): sol.iterate()
    ms=(time.perf_counter()-t0)/40*1000; cms=(time.process_time()-c0)/40*1000
    sol=Solver(g,wo,wi)
    # checkpoints
    chk={}; done=0; 
    for target in (25,50,100,200,500):
        while done<target: sol.iterate(); done+=1
        chk[target]=sol.exploit()/P*100
    # time to threshold on a fresh solver
    sol=Solver(g,wo,wi)
    res,hist,wall,cpu,it=timed_solve(sol,[1.0,0.3],100000,maxsec)
    out=dict(kind=kind,cut=cut,seed=seed,board=[DECK[i] for i in board],N=g.N,ms_iter_wall=ms,ms_iter_cpu=cms,expl_pct_at=chk,thresholds={str(k):v for k,v in res.items()},ran_iters=it,ran_wall=wall)
    print(json.dumps(out))
