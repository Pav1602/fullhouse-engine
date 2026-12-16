"""Loaders: each record set -> list of matches; match = list of hero-hand rows (n players dealt, hero stack, max opp stack, net) in chips.
Record sets (all our own bench records, hero = ev3g build or its debug twin; chips -> BB by /100):
  rc2_strong, rc2_field : results/runs/rc2_ev3g_dbg_develop_{strong,field}/matches.jsonl  (container, real entries; per_hand_net only)
  bust_ghost, bust_house: results/experiments/bust/raw/*.json.gz   (324 matches, families from tag.family; full hand records)
  rec2_ghost, rec2_house: results/experiments/bust/raw2/*.json.gz  (648 matches)
  v5_20bb               : results/experiments/format/runs/fmt_V5_main/matches.jsonl arm A (hero ev2g_debug, 2000 chips each) -- NOT ev3g
"""
import json,gzip,glob,collections
BB=100
def from_per_hand(rec,hero='hero'):
    sp=rec['spec']; ids=sp['ids']; ph=rec['per_hand_net']
    ss=sp.get('start_stacks'); S0={b:(ss[i] if ss else 10000) for i,b in enumerate(ids)}
    n=max(len(v) for v in ph.values()); st=dict(S0); rows=[]
    for i in range(n):
        alive=[b for b in ids if st[b]>0]
        if hero in alive and len(alive)>=2:
            opp=max(st[b] for b in alive if b!=hero)
            rows.append(dict(i=i,n=len(alive),hs=st[hero],opp=opp,net=ph[hero][i] if i<len(ph[hero]) else 0))
        for b in ids: st[b]+=ph[b][i] if i<len(ph[b]) else 0
    ok=all(st[b]==rec['final_stacks'][b] for b in ids)
    return rows,ok
def from_jsonl(path,filt=None):
    out=[];bad=0
    for l in open(path):
        r=json.loads(l)
        if r.get('status')!='ok' or (filt and not filt(r)): continue
        rows,ok=from_per_hand(r)
        if not ok: bad+=1
        out.append(rows)
    return out,bad
def from_raw(dirn,family):
    out=[]
    for f in sorted(glob.glob(dirn+'/*.json.gz')):
        d=json.load(gzip.open(f))
        if d['tag']['family']!=family: continue
        rows=[]
        for h in d['hands']:
            al=h['alive']
            if 'hero' in al and len(al)>=2:
                rows.append(dict(i=h['n'],n=len(al),hs=h['start']['hero'],opp=max(h['start'][b] for b in al if b!='hero'),net=h['final']['hero']-h['start']['hero']))
        out.append(rows)
    return out
def sets():
    P='results/'
    S={}
    S['rc2_strong'],b1=from_jsonl(P+'runs/rc2_ev3g_dbg_develop_strong/matches.jsonl')
    S['rc2_field'],b2=from_jsonl(P+'runs/rc2_ev3g_dbg_develop_field/matches.jsonl')
    for fam in ('ghost','house'):
        S['bust_'+fam]=from_raw(P+'experiments/bust/raw',fam)
        S['rec2_'+fam]=from_raw(P+'experiments/bust/raw2',fam)
    S['v5_20bb'],b3=from_jsonl(P+'experiments/format/runs/fmt_V5_main/matches.jsonl',lambda r:r['spec']['tag']['arm']=='A')
    print('conservation mismatches rc2 strong/field/v5:',b1,b2,b3)
    return S
