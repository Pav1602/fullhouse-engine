"""Question B. Hero hands by (a) players dealt in, (b) hero start stack in BB, (c) effective stack vs largest opponent. Prints markdown; writes b_tables.md.
Bootstrap: resample matches (2000, seed 1) within a record set; cell CI only if >=30 matches have >=1 hand in the cell. 'contrib' = cell net BB per 100 of ALL hero hands in the set."""
import sys,numpy as np
sys.path.insert(0,'results/experiments/phase')
from phase_lib import *
S=sets()
edges=[10,20,40,100,200,1e9]; names=['<=10','10-20','20-40','40-100','100-200','>200']
def sbin(x):
    for i,e in enumerate(edges):
        if x<=e: return i
rng=np.random.default_rng(1)
def table(rows_by_match,keyf,labels):
    M=len(rows_by_match); K=len(labels)
    H=np.zeros((M,K)); N=np.zeros((M,K))
    for m,rows in enumerate(rows_by_match):
        for r in rows:
            k=keyf(r); H[m,k]+=1; N[m,k]+=r['net']/BB
    B=2000; idx=rng.integers(0,M,(B,M))
    out=[]
    Ht=H.sum(0); Nt=N.sum(0); Hall=H.sum()
    bh=np.stack([H[idx[b]].sum(0) for b in range(B)]); bn=np.stack([N[idx[b]].sum(0) for b in range(B)])
    ball=bh.sum(1)
    for k in range(K):
        nm=int((H[:,k]>0).sum())
        if Ht[k]==0: out.append((labels[k],0,0,None,None,None,None,None)); continue
        rate=100*Nt[k]/Ht[k]; contrib=100*Nt[k]/Hall
        ci=ci2=None
        if nm>=30:
            with np.errstate(all='ignore'):
                rr=100*bn[:,k]/bh[:,k]; cc=100*bn[:,k]/ball
            rr=rr[np.isfinite(rr)]
            ci=(np.percentile(rr,2.5),np.percentile(rr,97.5)); ci2=(np.percentile(cc,2.5),np.percentile(cc,97.5))
        out.append((labels[k],int(Ht[k]),nm,100*Ht[k]/Hall,rate,ci,contrib,ci2))
    tot=100*Nt.sum()/Hall
    return out,tot,int(Hall)
def fmt(o):
    lab,h,nm,sh,rate,ci,con,ci2=o
    if h==0: return f'| {lab} | 0 | 0 | - | - | - |'
    c=f'[{ci[0]:+.1f}, {ci[1]:+.1f}]' if ci else 'n/a (<30 matches)'
    c2=f'{con:+.2f} [{ci2[0]:+.2f}, {ci2[1]:+.2f}]' if ci2 else f'{con:+.2f}'
    return f'| {lab} | {h} | {nm} | {sh:.1f}% | {rate:+.1f} {c} | {c2} |'
out=[]
dims=[('a players dealt in',lambda r:6-r['n'] if r['n']<=6 else 0,['6','5','4','3','2']),
      ('b hero start stack, BB',lambda r:sbin(r['hs']/BB),names),
      ('c effective stack vs largest opponent, BB',lambda r:sbin(min(r['hs'],r['opp'])/BB),names)]
for dn,kf,lab in dims:
    out.append(f'\n## B({dn})\n| record set | cell | hero hands | matches | share of hero hands | net BB/100 [95% CI over matches] | contribution, BB per 100 of all hero hands |\n|---|---|---|---|---|---|---|')
    for sn,ms in S.items():
        res,tot,Hall=table(ms,kf,lab)
        for o in res: out.append(fmt(o).replace('| ',f'| {sn} | ',1))
        out.append(f'| {sn} | ALL | {Hall} | {len(ms)} | 100% | {tot:+.1f} | {tot:+.2f} |')
txt='\n'.join(out); open('results/experiments/phase/b_tables.md','w').write(txt); print(txt)
