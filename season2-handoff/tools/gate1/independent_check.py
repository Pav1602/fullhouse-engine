import json, glob, os, collections
import numpy as np
R='results/runs/'
fams={'house':['g1_sub_%s_house'],'ghost':['g1_sub_%s_ghost'],'container':[]}
arms={'skb8':'skb8','ev2g':'ev2g'}
cont=['validate_field','validate_clones','validate_strong_partial']
def runs(fam,arm):
    if fam=='container': return ['g1_%s_%s'%(arm,s) for s in cont]
    return [fams[fam][0]%arm]
data={}  # (fam,arm)-> {(scen,seed,rot): delta}
notes=[]
for fam in fams:
    for arm in arms:
        d={}; dup=0; nonok=0; bad=0; nokey=0; raw=0
        for r in runs(fam,arm):
            for line in open(R+r+'/matches.jsonl'):
                if not line.strip(): continue
                m=json.loads(line); raw+=1
                if m.get('status')!='ok': nonok+=1; continue
                t=m['spec']['tag']; k=(t['scenario'],m['spec']['seed'],t['rot'])
                cd=m['chip_delta']
                if 'hero' not in cd: nokey+=1; continue
                if abs(sum(cd.values()))>1e-9: bad+=1
                assert m['spec']['hands']==400, m['spec']['hands']
                if k in d:
                    dup+=1
                    if d[k]!=cd['hero']: notes.append('conflicting dup %s'%(k,))
                    continue
                d[k]=cd['hero']
        data[(fam,arm)]=d
        scs=collections.Counter(k[0] for k in d)
        print(f'{fam} {arm}: raw lines {raw}, non-ok {nonok}, duplicate ok specs {dup}, distinct ok {len(d)}, nonzero-sum {bad}, no hero key {nokey}; per scenario {dict(scs)}')
# check same spec sets across arms, 6 rotations per seed
for fam in fams:
    a=set(data[(fam,'skb8')]); b=set(data[(fam,'ev2g')])
    print(fam,'spec sets equal:',a==b,'missing in skb8',len(b-a),'missing in ev2g',len(a-b))
    c=collections.Counter((k[0],k[1]) for k in a)
    print(fam,'rotations per (scen,seed) distinct counts:',set(c.values()))
rng=np.random.default_rng(12345)
def seedmeans(fam,arm):
    d=data[(fam,arm)]; acc=collections.defaultdict(list)
    for (s,seed,rot),v in d.items(): acc[(s,seed)].append(v/100/400*100)
    return {k:np.mean(v) for k,v in acc.items()}
def boot(diffs,B=4000):
    n=len(diffs); idx=rng.integers(0,n,(B,n)); return diffs[idx].mean(1)
res={}; fam_boot={}; fam_pt={}
scen_below=0; nscen=0
for fam in fams:
    A=seedmeans(fam,'skb8'); E=seedmeans(fam,'ev2g')
    scs=sorted(set(k[0] for k in A))
    print('\n##',fam)
    for s in scs:
        seeds=sorted(k[1] for k in A if k[0]==s)
        dif=np.array([E[(s,x)]-A[(s,x)] for x in seeds])
        bs=boot(dif); lo,hi=np.percentile(bs,[2.5,97.5])
        print(f'{s:28s} n={len(seeds)} skb8 {np.mean([A[(s,x)] for x in seeds]):+.1f} ev2g {np.mean([E[(s,x)] for x in seeds]):+.1f} diff {dif.mean():+.1f} [{lo:+.1f},{hi:+.1f}]')
        nscen+=1; scen_below+= dif.mean()< -5
    allseeds=sorted(set(k[1] for k in A))
    fd=np.array([np.mean([E[(s,x)]-A[(s,x)] for s in scs if (s,x) in A]) for x in allseeds])
    bs=boot(fd); fam_boot[fam]=bs; fam_pt[fam]=fd.mean()
    lo,hi=np.percentile(bs,[2.5,97.5])
    print(f'FAMILY {fam}: seeds {len(allseeds)} diff {fd.mean():+.2f} [{lo:+.2f},{hi:+.2f}]')
ov=np.mean(list(fam_pt.values())); ob=np.mean([fam_boot[f] for f in fams],axis=0)
lo,hi=np.percentile(ob,[2.5,97.5])
print(f'\nOVERALL (equal-weight mean of families): {ov:+.2f} [{lo:+.2f},{hi:+.2f}]')
print('\n## bust rates (hero delta == -10000)')
tot={'skb8':[0,0],'ev2g':[0,0]}
for fam in fams:
    for arm in arms:
        v=list(data[(fam,arm)].values()); b=sum(x==-10000 for x in v)
        tot[arm][0]+=b; tot[arm][1]+=len(v)
        print(f'{fam} {arm}: {b}/{len(v)} = {b/len(v):.3f}')
for arm in arms: print(f'pooled {arm}: {tot[arm][0]}/{tot[arm][1]} = {tot[arm][0]/tot[arm][1]:.3f}')
print(f'\nscenarios with diff < -5: {scen_below} of {nscen}')
print('notes:',notes)
