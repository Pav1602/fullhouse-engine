"""Question C. Hero first preflop decision with effective stack <= 30 BB, from full hand records (bust/raw, bust/raw2; hero ev3g_debug).
eff = min(hero hand-start stack, largest hand-start stack among opponents not folded before the decision). First-in = all earlier actions folds.
Facing one open = exactly one earlier non-fold action and it is a raise or all_in; rest folds. Response all_in = hero stack_after == 0 (or action all_in).
Net = hero final - hand-start stack, BB. Solver shares parsed from results/experiments/solver/stage2/SUMMARY.md."""
import json,gzip,glob,re,csv,collections,sys
import numpy as np
BB=100; OUT='results/experiments/phase/'
rows=[]; nhands=collections.Counter(); matches=collections.Counter()
for dn,tag in (('bust/raw','bust'),('bust/raw2','rec2')):
  for f in sorted(glob.glob(f'results/experiments/{dn}/*.json.gz')):
    d=json.load(gzip.open(f)); fam=d['tag']['family']; key=f'{tag}_{fam}'; mid=d['match_id']
    matches[key]+=1
    for h in d['hands']:
        al=h['alive']
        if 'hero' not in al or len(al)<2: continue
        nhands[key]+=1
        ev=h['ev']; seatmap=h['seat']; hs=seatmap['hero']; inv={v:k for k,v in seatmap.items()}
        blinds=[e for e in ev if e[0]=='b']
        if len(blinds)<2 or not h['dec']: continue
        sb,bbs=blinds[0][1],blinds[1][1]
        pre=[e for e in ev if e[0]=='a' and e[2]=='preflop']
        j=next((i for i,e in enumerate(pre) if e[1]==hs),None)
        if j is None: continue
        prior=pre[:j]; hr=pre[j]
        actseats=sorted(seatmap[b] for b in al)
        # positions: cyclic order after BB
        order=[s for s in actseats if s>bbs]+[s for s in actseats if s<=bbs]   # UTG.. BB last (includes SB, BB)
        rest=[s for s in order if s not in (sb,bbs)]
        n=len(al)
        if n==2: pos={sb:'SB',bbs:'BB'}
        else:
            nm=['BTN','CO','HJ','UTG']; pos={sb:'SB',bbs:'BB'}
            for k,s in enumerate(reversed(rest)): pos[s]=nm[k] if k<4 else 'UTG'
        folded={e[1] for e in prior if e[3]=='fold'}
        live_opp=[s for s in actseats if s!=hs and s not in folded]
        st={seatmap[b]:h['start'][b] for b in al}
        eff=min(st[hs],max(st[s] for s in live_opp)) if live_opp else st[hs]
        nonfold=[e for e in prior if e[3]!='fold']
        if not nonfold: kind='first_in'
        elif len(nonfold)==1 and nonfold[0][3] in ('raise','all_in'): kind='vs_open'
        else: kind='other'
        allin=(hr[6]==0) or hr[3]=='all_in'
        resp='fold' if hr[3]=='fold' else 'call' if hr[3] in ('call','check') else ('allin' if allin else 'raise')
        d0=h['dec'][0]
        net=h['final']['hero']-h['start']['hero']
        opener_allin=(kind=='vs_open' and (nonfold[0][3]=='all_in' or nonfold[0][6]==0))
        rows.append(dict(set=key,mid=mid,hand=h['n'],pos=pos[hs],kind=kind,resp=resp,eff_bb=eff/BB,hs_bb=st[hs]/BB,net_bb=net/BB,bust=int(h['final']['hero']==0),inv_bb=d0['inv']/BB,nplay=n,opener_allin=int(opener_allin),opener_pos=pos.get(nonfold[0][1],'') if kind=='vs_open' else ''))
with open(OUT+'c_rows.csv','w',newline='') as fh:
    w=csv.DictWriter(fh,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
# solver
txt=open('results/experiments/solver/stage2/SUMMARY.md').read()
solver={}
for sec in re.split(r'\n## S = ',txt)[1:]:
    S=int(sec.split()[0]); d={'open':{},'face':{}}
    m=re.search(r'Opening share.*?\n\n(\|.*?)\n\n',sec,re.S)
    for l in m.group(1).split('\n')[2:]:
        c=[x.strip() for x in l.strip('|').split('|')]; d['open'][c[0]]=float(c[3])   # solved total (raise+all-in); raise=c[1], allin=c[2]
        d['open'][c[0]+'_allin']=float(c[2])
    m=re.search(r'Mean over opener/hero pairs.*?\n\n(\|.*?)\n\n',sec+'\n\n',re.S)
    for l in m.group(1).split('\n')[2:]:
        c=[x.strip() for x in l.strip('|').split('|')]; d['face'][c[0]]=(float(c[2]),float(c[3]))  # fold, allin
    solver[S]=d
json.dump(solver,open(OUT+'c_solver.json','w'))

R=[r for r in rows if r['eff_bb']<=30]
for r in R:
    r['bin']='<=20' if r['eff_bb']<=20 else '20-30'; r['ng']='4-6' if r['nplay']>=4 else '2-3'
tot=sum(nhands.values())
print('hero hands all depths',dict(nhands),'matches',dict(matches))
print('decisions with eff<=30:',len(R),collections.Counter(r['kind'] for r in R))
def F(L,**kw): return [r for r in L if all((r[k] in v) if isinstance(v,(set,tuple,list)) else r[k]==v for k,v in kw.items())]
def sh(L,k): return sum(r['resp']==k for r in L)/len(L)
o=[]
fi=F(R,kind='first_in')
o.append('\n### C1 first-in (hero first action, all earlier folds), eff <=30 BB, pooled bust+rec2 ghost+house\n| players dealt | eff bin | position | n | fold | call(limp) | raise | all-in | open total (raise+all-in) | solver open total (S=15,20 for <=20; S=25,30 for 20-30) |\n|---|---|---|---|---|---|---|---|---|---|')
for ng in ('4-6','2-3'):
  for b in ('<=20','20-30'):
    Ss=(15,20) if b=='<=20' else (25,30)
    for p in ('UTG','HJ','CO','BTN','SB'):
        x=F(fi,bin=b,pos=p,ng=ng)
        if not x: continue
        sv=', '.join(f"{solver[S]['open'][p]:.2f}" for S in Ss)
        o.append(f"| {ng} | {b} | {p} | {len(x)} | {sh(x,'fold'):.2f} | {sh(x,'call'):.2f} | {sh(x,'raise'):.2f} | {sh(x,'allin'):.2f} | {1-sh(x,'fold')-sh(x,'call'):.2f} | {sv} |")
vo=F(R,kind='vs_open')
grp=lambda p:'BB' if p=='BB' else 'SB' if p=='SB' else 'non-blind'
for r in vo: r['g']=grp(r['pos'])
o.append('\n### C2 facing one open (earlier actions: folds + one raise/all-in), eff <=30 BB, by hero seat group; opener all-in opens excluded\n| players dealt | eff bin | hero | n | fold | call | re-raise below all-in | all-in | solver fold / call / all-in (mean of S=15,20 or 25,30) |\n|---|---|---|---|---|---|---|---|---|')
for ng in ('4-6','2-3'):
  for b in ('<=20','20-30'):
    Ss=(15,20) if b=='<=20' else (25,30)
    for g in ('non-blind','SB','BB'):
        x=F(vo,bin=b,g=g,opener_allin=0,ng=ng)
        if not x: continue
        f=np.mean([solver[S]['face'][g if g!='non-blind' else 'non-blind hero'][0] for S in Ss]); a=np.mean([solver[S]['face'][g if g!='non-blind' else 'non-blind hero'][1] for S in Ss])
        o.append(f"| {ng} | {b} | {g} | {len(x)} | {sh(x,'fold'):.2f} | {sh(x,'call'):.2f} | {sh(x,'raise'):.2f} | {sh(x,'allin'):.2f} | {f:.2f} / {1-f-a:.2f} / {a:.2f} |")
o.append(f"\nopener all-in opens (hero eff<=30): {sum(r['opener_allin'] for r in vo)} of {len(vo)} vs-open decisions")
x=F(vo,opener_allin=0)
rng=np.random.default_rng(2)
mids=sorted({r['mid'] for r in x}); idx={m:i for i,m in enumerate(mids)}
def bootmean(v,mi,B=1000):
    M=len(mids); s_=np.bincount(mi,weights=v,minlength=M); c=np.bincount(mi,minlength=M).astype(float); r=[]
    for _ in range(B):
        ii=rng.integers(0,M,M); cc=c[ii].sum()
        if cc>0: r.append(s_[ii].sum()/cc)
    return np.percentile(r,2.5),np.percentile(r,97.5)
o.append('\n### C3 facing one open, eff <=30 BB: mean net per decision by response (BB, whole hand) and gain over folding (net + chips already posted), 95% CI over matches (only if >=30 matches)\n| scope | response | n | share | mean net BB [CI] | mean gain vs fold BB [CI] | hero busted in the hand |\n|---|---|---|---|---|---|---|')
for scope,xx in (('all hero seats',x),('non-blind',[r for r in x if r['pos'] in ('UTG','HJ','CO','BTN')]),('SB',F(x,pos='SB')),('BB',F(x,pos='BB'))):
    for rsp in ('fold','call','raise','allin'):
        y=F(xx,resp=rsp)
        if not y: o.append(f'| {scope} | {rsp} | 0 | 0 | - | - | - |'); continue
        net=np.array([r['net_bb'] for r in y]); g=net+np.array([r['inv_bb'] for r in y]); mi=np.array([idx[r['mid']] for r in y])
        ok=len({r['mid'] for r in y})>=30
        c1=' [%+.2f, %+.2f]'%bootmean(net,mi) if ok else ' (<30 matches)'; c2=' [%+.2f, %+.2f]'%bootmean(g,mi) if ok else ''
        o.append(f'| {scope} | {rsp} | {len(y)} | {len(y)/len(xx):.2f} | {net.mean():+.2f}{c1} | {g.mean():+.2f}{c2} | {np.mean([r["bust"] for r in y]):.3f} |')
o.append('\n### C4 contribution per 100 of ALL hero hands (all depths); decisions with eff<=30\n| set | hero hands | first-in decisions | vs-open decisions | re-raise (below all-in) vs open | re-raise per 100 hero hands | re-raise total net BB per 100 | re-raise gain vs folding BB per 100 | all vs-open total net per 100 | all first-in total net per 100 |\n|---|---|---|---|---|---|---|---|---|---|')
def line(k,L,N):
    v=F(L,kind='vs_open'); rr=[r for r in v if r['resp']=='raise' and not r['opener_allin']]; Fi=F(L,kind='first_in')
    sm=lambda Z,f:sum(f(r) for r in Z)
    return f"| {k} | {N} | {len(Fi)} | {len(v)} | {len(rr)} | {100*len(rr)/N:.2f} | {100*sm(rr,lambda r:r['net_bb'])/N:+.2f} | {100*sm(rr,lambda r:r['net_bb']+r['inv_bb'])/N:+.2f} | {100*sm(v,lambda r:r['net_bb'])/N:+.2f} | {100*sm(Fi,lambda r:r['net_bb'])/N:+.2f} |"
for k in sorted(nhands): o.append(line(k,F(R,set=k),nhands[k]))
o.append(line('pooled',R,tot))
s_='\n'.join(o); open(OUT+'c_tables.md','w').write(s_); print(s_)
