import os
for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[k]="1"
import numpy as np, eval7, itertools, time, random

RANKS="23456789TJQKA"; SUITS="cdhs"
DECK=[r+s for r in RANKS for s in SUITS]          # card index = position here
CARDOBJ=[eval7.Card(c) for c in DECK]

def all_combos(board_idx):
    live=[c for c in range(52) if c not in board_idx]
    return list(itertools.combinations(live,2))

def rank_combos(board_idx, combos):
    b=[CARDOBJ[i] for i in board_idx]
    ev=eval7.evaluate
    return np.array([ev(b+[CARDOBJ[a],CARDOBJ[c]]) for a,c in combos],dtype=np.int64)

# ---------------- betting tree ----------------
class Node:
    __slots__=("player","kids","kind","stake","folder","id")
def build_tree(P, S, open_sizes, raise_allin=True):
    """open_sizes: list of multiples of P (bets); all-in always added. Returns list of nodes, root=0."""
    nodes=[]
    def new(**kw):
        n=Node(); n.player=kw.get("player",-1); n.kids=[]; n.kind=kw.get("kind","dec")
        n.stake=kw.get("stake",0.0); n.folder=kw.get("folder",-1); n.id=len(nodes); nodes.append(n); return n
    sizes=sorted(set([min(S,int(round(m*P))) for m in open_sizes]+[S]))
    def rec(player, x, facing, checked):
        # x = [x_oop, x_ip] extras
        if not facing:
            n=new(player=player); n.kids=[]
            # check
            if checked:
                n.kids.append(new(kind="sd",stake=P/2+x[0]).id)
            else:
                n.kids.append(rec(1-player,x,False,True).id)
            for b in sizes:
                y=list(x); y[player]=b
                n.kids.append(rec(1-player,y,True,False).id)
            return n
        else:
            me=player; opp=1-player
            n=new(player=me)
            n.kids.append(new(kind="fold",folder=me,stake=P/2+x[me]).id)
            y=list(x); y[me]=x[opp]
            n.kids.append(new(kind="sd",stake=P/2+x[opp]).id)
            if raise_allin and x[opp]<S:
                y=list(x); y[me]=S
                n.kids.append(rec(opp,y,True,False).id)
            return n
    rec(0,[0,0],False,False)
    return nodes
# note: root node is created first? rec creates node n first -> id 0 is root.
def tree_describe(nodes,P):
    out=[]
    def rec(i,ind,label):
        n=nodes[i]
        if n.kind=="dec":
            out.append("  "*ind+f"{label}: {'OOP' if n.player==0 else 'IP'} to act ({len(n.kids)} actions)")
        elif n.kind=="fold": out.append("  "*ind+f"{label}: {'OOP' if n.folder==0 else 'IP'} folds (loses {n.stake:.0f})")
        else: out.append("  "*ind+f"{label}: showdown for {n.stake:.0f} each way")
        for k in n.kids: rec(k,ind+1,"")
    rec(0,0,"root"); return "\n".join(out)

# ---------------- game data ----------------
class Game:
    def __init__(self, board_idx, combos, ranks, nodes):
        order=np.argsort(ranks,kind="stable")
        self.combos=[combos[i] for i in order]; self.ranks=ranks[order]
        N=len(self.combos); self.N=N
        c=np.array(self.combos); self.c1=c[:,0]; self.c2=c[:,1]
        r=self.ranks
        self.gs=np.searchsorted(r,r,side="left"); self.ge=np.searchsorted(r,r,side="right")
        self.cmat=np.zeros((52,N)); self.cmat[self.c1,np.arange(N)]=1; self.cmat[self.c2,np.arange(N)]=1
        self.CS=np.zeros((52,N+1))
        self.nodes=nodes
    def tot_by_card(self,r):
        return np.bincount(self.c1,r,52)+np.bincount(self.c2,r,52)
    def compat(self,r):
        T=self.tot_by_card(r)
        return r.sum()-T[self.c1]-T[self.c2]+r
    def sd_unit(self,r):
        """sum over non-colliding opp combos of r_j*sign(win) for each own combo (rank-sorted order)"""
        N=self.N; cs=np.empty(N+1); cs[0]=0; np.cumsum(r,out=cs[1:])
        CS=self.CS; np.cumsum(self.cmat*r,axis=1,out=CS[:,1:])
        gs,ge,c1,c2=self.gs,self.ge,self.c1,self.c2
        tot=cs[N]
        below=cs[gs]; above=tot-cs[ge]
        Tc=CS[:,N]
        bc=CS[c1,gs]+CS[c2,gs]
        ac=Tc[c1]-CS[c1,ge]+Tc[c2]-CS[c2,ge]
        return (below-bc)-(above-ac)
    def term_value(self,n,p,r):
        if n.kind=="sd": return n.stake*self.sd_unit(r)
        s=self.compat(r)*n.stake
        return -s if n.folder==p else s
    # dense references
    def dense(self):
        N=self.N; share=(self.c1[:,None]==self.c1[None,:])|(self.c1[:,None]==self.c2[None,:])|(self.c2[:,None]==self.c1[None,:])|(self.c2[:,None]==self.c2[None,:])
        ok=~share
        sg=np.sign(self.ranks[:,None]-self.ranks[None,:])*ok
        return ok.astype(float),sg.astype(float)

# ---------------- CFR+ ----------------
class Solver:
    def __init__(self,game,w_oop,w_ip):
        self.g=game; self.nodes=game.nodes; N=game.N
        self.w=[w_oop/w_oop.sum(),w_ip/w_ip.sum()]
        self.reg={};self.ssum={}
        for n in self.nodes:
            if n.kind=="dec":
                A=len(n.kids); self.reg[n.id]=np.zeros((A,N)); self.ssum[n.id]=np.zeros((A,N))
        self.t=0
    def strat(self,nid):
        r=self.reg[nid]; s=r.sum(0)
        A=r.shape[0]
        with np.errstate(divide="ignore",invalid="ignore"):
            out=np.where(s>0,r/np.where(s>0,s,1),1.0/A)
        return out
    def cfr(self,nid,p,own,opp,wt):
        n=self.nodes[nid]
        if n.kind!="dec": return self.g.term_value(n,p,opp)
        sig=self.strat(nid)
        if n.player==p:
            vals=np.empty_like(sig)
            for a,k in enumerate(n.kids): vals[a]=self.cfr(k,p,own*sig[a],opp,wt)
            v=(sig*vals).sum(0)
            r=self.reg[nid]; r+=vals-v; np.maximum(r,0,out=r)
            self.ssum[nid]+=wt*own*sig
            return v
        v=0
        for a,k in enumerate(n.kids): v=v+self.cfr(k,p,own,opp*sig[a],wt)
        return v
    def iterate(self):
        self.t+=1
        for p in (0,1):
            self.cfr(0,p,self.w[p],self.w[1-p],float(self.t))
    def avg(self,nid):
        s=self.ssum[nid]; t=s.sum(0); A=s.shape[0]
        return np.where(t>0,s/np.where(t>0,t,1),1.0/A)
    def br(self,nid,p,opp):
        n=self.nodes[nid]
        if n.kind!="dec": return self.g.term_value(n,p,opp)
        if n.player==p:
            return np.max([self.br(k,p,opp) for k in n.kids],axis=0)
        sg=self.avg(nid); v=0
        for a,k in enumerate(n.kids): v=v+self.br(k,p,opp*sg[a])
        return v
    def exploit(self):
        """sum of both players' best-response gains, in chips (ranges normalised to sum 1)"""
        tot=0.0
        for p in (0,1):
            tot+=float((self.w[p]*self.br(0,p,self.w[1-p])).sum())
        return tot
