import json, glob, os, collections
runs=sorted(glob.glob('results/runs/g1_*')+glob.glob('results/runs/sealed_*'))
print('## Opponent error scan')
tot=0; topp=0; thero=0
print('run | ok matches | opp-error matches | hero-error matches | share >=1 opp positive | mean opp busts | mean opp exactly 0')
for r in runs:
    p=r+'/matches.jsonl'
    if not os.path.exists(p): continue
    seen={}; 
    for line in open(p):
        if not line.strip(): continue
        m=json.loads(line)
        if m.get('status')!='ok': continue
        mid=m['spec'].get('match_id') or json.dumps(m['spec'].get('tag'))
        seen.setdefault(mid,m)
    n=len(seen); oe=he=pos=0; busts=zeros=0; oc=collections.Counter(); hc=collections.Counter()
    for m in seen.values():
        be=m.get('bot_errors') or {}
        o=[e for k,v in be.items() if k!='hero' and v for e in v]
        h=be.get('hero') or []
        if o: oe+=1; oc.update(str(x)[:100] for x in o)
        if h: he+=1; hc.update(str(x)[:100] for x in h)
        opp=[v for k,v in m['chip_delta'].items() if k!='hero']
        pos+= any(v>0 for v in opp); busts+=sum(v==-10000 for v in opp); zeros+=sum(v==0 for v in opp)
    tot+=n; topp+=oe; thero+=he
    print(f'{os.path.basename(r)} | {n} | {oe} | {he} | {pos/n:.3f} | {busts/n:.2f} | {zeros/n:.2f}' if n else r+' empty')
    if oc: print('   top opp errors:',oc.most_common(3))
    if hc: print('   top hero errors:',hc.most_common(3))
print(f'TOTAL scanned {tot}; matches with opponent error {topp}; with hero error {thero}')
