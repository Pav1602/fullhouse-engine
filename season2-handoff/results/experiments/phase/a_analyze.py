"""Question A tables from a_real_matches.json (made by a_real.py). Record set: real S1 logs, data/real_s1/public, status complete, 6 bots."""
import json,collections,statistics as st
R=json.load(open('results/experiments/phase/a_real_matches.json'))
def grp(name,ms):
    print(f'\n### {name}: matches={len(ms)} tracked={sum(m["tracked"] for m in ms)}')
    bc=collections.Counter(m['busts'] for m in ms)
    print('busts dist',dict(sorted(bc.items())),'mean busts %.2f'%st.mean(m['busts'] for m in ms),
          'zero-finish share %.3f'%(sum(m['busts'] for m in ms)/(6*len(ms))))
    print('exactly5 busts: %d of %d'%(bc[5],len(ms)))
    print('largest final stack share mean %.3f median %.3f'%(st.mean(m['fin'][0]/60000 for m in ms),st.median(m['fin'][0]/60000 for m in ms)))
    T=[m for m in ms if m['tracked']]
    for N in (100,200,300,400,600,800):
        c=collections.Counter()
        for m in T:
            if m['target']<N: continue
            if not (m['full'] or m['ended']): continue
            if len(m['series'])>=N: s=m['series'][N-1]; c[sum(1 for v in s.values() if v>0)]+=1
            elif m['ended']: c[1]+=1
        n=sum(c.values())
        if n: print(f'after {N} hands n={n}: '+' '.join(f'{k}p:{c[k]}' for k in (6,5,4,3,2,1))+'  mean %.2f'%(sum(k*v for k,v in c.items())/n))
    hc=collections.Counter(); hp=collections.defaultdict(float); tot_prof=0; per=[]
    for m in T:
        wid=m['winner_id']; prev=10000; ser=m['series']
        start={b:10000 for b in ser[0]}
        mprof=collections.defaultdict(float)
        for i,s in enumerate(ser):
            n=m['alive'][i]
            if n>=2:
                hc[n]+=1
                d=s[wid]-start[wid]; mprof[n]+=d; hp[n]+=d
            start=s
        tot=ser[-1][wid]-10000; tot_prof+=tot
        per.append({k:v/tot for k,v in mprof.items()} if tot>0 else None)
    nh=sum(hc.values())
    print('hands by players (tracked, played):',' '.join(f'{k}:{hc[k]} ({hc[k]/nh:.3f})' for k in (6,5,4,3,2)))
    print('winner profit by players, ratio of totals:',' '.join(f'{k}:{hp[k]/tot_prof:.3f}' for k in (6,5,4,3,2)),' total',tot_prof)
    print('winner profit by players, mean per-match share:',' '.join(f'{k}:{st.mean(p.get(k,0) for p in per if p):.3f}' for k in (6,5,4,3,2)))
    print('winner final profit mean %.0f'%(tot_prof/len(T)))
for L in (400,800):
    ms=[m for m in R if m['target']==L]
    grp(f'target {L} all',ms)
    if L==800: grp('target 800 official only',[m for m in ms if m['cat']=='official'])
print('\nRECOUNT 800-target complete matches')
M=[m for m in R if m['target']==800]; O=[m for m in M if m['cat']=='official']
for nm,ms in (('all',M),('official',O)):
    print(nm,len(ms),'5 busts',sum(m['busts']==5 for m in ms),'full800hands',sum(m['full'] for m in ms),'full&5busts',sum(m['full'] and m['busts']==5 for m in ms),'<800 hands & 5 busts',sum((not m['full']) and m['busts']==5 for m in ms),'<800 hands & <5 busts',sum((not m['full']) and m['busts']<5 for m in ms))
print('\nEXTRA')
Q=[m for m in M if m['tourn']=='Fullhouse 2026 Qualifier II']
print('Q2 only',len(Q),'5busts',sum(m['busts']==5 for m in Q))
e=[m['hands_file'] for m in M if m['busts']==5]
print('800-target ended (5 busts): n',len(e),'median hands',st.median(e),'mean',st.mean(e),'quartiles',st.quantiles(e,n=4))
print('800-target 5-bust: hands>=400',sum(x>=400 for x in e))
