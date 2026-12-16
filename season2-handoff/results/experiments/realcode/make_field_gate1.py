"""Builds pool/scenarios/field_v0.json (+ realism tables in pool/scenarios/field_v0_realism.json).
Host-only analysis of registry + measured behaviour statistics; never runs a bot. python3 -I on the .venv python (needs numpy/scipy).
Family-first sampling: seats are drawn family by family (without replacement, weights w_f), then a bot uniformly inside the family.
Weights w_f minimise  sum_s [ ((mu_s(w)-m_s)/sd_s)^2 + ((sig_s(w)-sd_s)/sd_s)^2 ] + 1*sum_f w_f^2   subject to sum w=1, 0.2/|F| <= w_f <= CAP, sum over one repo <= REPOCAP,
where m_s, sd_s are the mean and spread over REAL bots with >=300 hands (stat counted only with >=5 opportunities, same rule for pool and real; a statistic is FITTED only if >=30% of the split's measured bots have it, otherwise it is reported as unmatchable) and mu_s, sig_s are the weighted mean and
spread over pool bots (bot weight = w_f / n_f, bots missing a statistic dropped and weights renormalised).
Sealed: this builder refuses to touch the sealed split unless --unseal "<reason>" is given (it appends to SEALED_LOG.md); it never emits sealed scenarios."""
import argparse, collections, datetime, hashlib, json, math, os, random, sys
import numpy as np
from scipy.optimize import minimize
S2='/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff'
ap=argparse.ArgumentParser(); ap.add_argument('--unseal',default=None); ap.add_argument('--splits',default='develop,validate'); ap.add_argument('--seeds',type=int,default=120); ap.add_argument('--sims',type=int,default=3000)
a=ap.parse_args()
if 'sealed' in a.splits.split(','):
    if not a.unseal: sys.exit('REFUSED: sealed split requested. Pass --unseal "<reason>"; the look is appended to SEALED_LOG.md.')
    open(f'{S2}/SEALED_LOG.md','a').write('%s | field_v0 builder | splits=%s | cmd=%s | reason: %s\n'%(datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'),a.splits,' '.join(sys.argv),a.unseal))
    sys.exit('logged; field_v0 defines no sealed scenarios (no sealed statistics were computed), nothing built')
STATS=['vpip','pfr','threebet','fold_to_3bet','cbet','fold_to_cbet','steal','fold_to_steal','limp','allin_rate','aggression']
OPP={'threebet':'t3','fold_to_3bet':'f3','cbet':'cb','fold_to_cbet':'fcb','steal':'steal','fold_to_steal':'fsteal','limp':'limp'}
MINOPP=5; CAP=0.12; REPOCAP=0.55; LAM=1.0; FLOORF=0.2   # floor = FLOORF/|families| so every family can appear
reg={e['id']:e for e in json.load(open(f'{S2}/pool/registry.json'))}
beh=json.load(open(f'{S2}/pool/behaviour_stats.json')); real=json.load(open(f'{S2}/pool/qual/real_field_stats.json'))
def val(r,s):
    if s in OPP and r['opps'][OPP[s]]<MINOPP: return None
    v=r.get(s)
    if v is None: return None
    return min(v,8.0) if s=='aggression' else v
# real targets
rv={s:[x for x in (val(v['rates'],s) for v in real.values() if v['counts']['hands']>=300) if x is not None] for s in STATS}
T={s:(float(np.mean(rv[s])),float(np.std(rv[s])),len(rv[s])) for s in STATS}
def rng_for(name,seed): return random.Random(int(hashlib.sha256(('%s|%d'%(name,seed)).encode()).hexdigest()[:16],16))
def fit(split):
    bots=[i for i,v in beh.items() if reg[i]['split']==split and not v['needs_hands'] and v['errors']==0]
    fam=collections.defaultdict(list)
    for i in bots: fam[reg[i]['family']].append(i)
    F=sorted(fam); nF=len(F)
    X=np.full((nF,len(STATS)),np.nan); 
    # per family per stat: list of bot values handled at bot level below
    bv={i:[val(beh[i],s) for s in STATS] for i in bots}
    idx={f:k for k,f in enumerate(F)}
    cover={s:sum(1 for i in bots if bv[i][STATS.index(s)] is not None) for s in STATS}
    FIT=[s for s in STATS if cover[s]>=0.3*len(bots)]
    def moments(w):
        mu=[];sg=[]
        for j,s in enumerate(STATS):
            ws=[];xs=[]
            for f in F:
                for i in fam[f]:
                    x=bv[i][j]
                    if x is not None: ws.append(w[idx[f]]/len(fam[f])); xs.append(x)
            ws=np.array(ws); xs=np.array(xs)
            if ws.sum()<=0 or len(xs)==0: mu.append(np.nan); sg.append(np.nan); continue
            ws=ws/ws.sum(); m=(ws*xs).sum(); mu.append(m); sg.append(math.sqrt((ws*(xs-m)**2).sum()))
        return np.array(mu),np.array(sg)
    def obj(w):
        mu,sg=moments(w); o=0
        for j,s in enumerate(STATS):
            m,sd,_=T[s]
            if s in FIT and not np.isnan(mu[j]): o+=((mu[j]-m)/sd)**2+((sg[j]-sd)/sd)**2
        return o+LAM*float((w**2).sum())
    repos=sorted({reg[f and fam[f][0]]['source_repo'] for f in F})
    cons=[{'type':'eq','fun':lambda w:w.sum()-1}]
    for r in repos:
        mask=np.array([1.0 if reg[fam[f][0]]['source_repo']==r else 0.0 for f in F])
        if 0<mask.sum()<nF and mask.sum()>0: cons.append({'type':'ineq','fun':lambda w,m=mask:REPOCAP-(m*w).sum()})
    cap=max(CAP,1.0/nF*1.5)
    best=None; rs=np.random.RandomState(7)
    for t in range(12):
        w0=rs.dirichlet(np.ones(nF)*2) if t else np.ones(nF)/nF
        w0=np.minimum(w0,cap); w0/=w0.sum()
        res=minimize(obj,w0,method='SLSQP',bounds=[(FLOORF/nF,cap)]*nF,constraints=cons,options=dict(maxiter=300,ftol=1e-9))
        if res.success or True:
            if best is None or res.fun<best.fun: best=res
    w=np.clip(best.x,0,None); w/=w.sum()
    return F,fam,dict(zip(F,w)),moments(np.ones(nF)/nF),moments(w),best.fun,cover,FIT
def draw_table(fw,fam,rng,n=5):
    chosen=[]
    for _ in range(n):
        av=[f for f in fw if f not in chosen and fw[f]>0]
        if not av: av=[f for f in fw if f not in chosen]
        chosen.append(rng.choices(av,weights=[max(fw[f],1e-9) for f in av])[0])
    pick=[rng.choice(fam[f]) for f in chosen]; rng.shuffle(pick); return pick
def path(i): return 'pool/staged/'+''.join(c if c.isalnum() or c in '._-' else '_' for c in i)
scn=[]; real_tab={}; meta={}
for split in ('develop','validate'):
    F,fam,fw,mu_u,mu_w,fv,cover,FIT=fit(split)
    # realised moments by simulation of tables
    rng=rng_for(split+'_sim',0); seats=[]
    for _ in range(a.sims): seats+=draw_table(fw,fam,rng)
    tab={}
    for j,s in enumerate(STATS):
        xs=[x for x in (val(beh[i],s) for i in seats) if x is not None]
        if not xs: xs=[float('nan')]
        m,sd,n=T[s]; um=mu_u[0][j]; usd=mu_u[1][j]; wm=mu_w[0][j]; wsd=mu_w[1][j]
        tab[s]=dict(fitted=s in FIT,pool_bots_measurable=cover[s],real_mean=m,real_sd=sd,real_bots=n,uniform_pool_mean=None if np.isnan(um) else float(um),uniform_pool_sd=None if np.isnan(usd) else float(usd),
                    fitted_mean=float(wm),fitted_sd=float(wsd),seat_mean=float(np.nanmean(xs)),seat_sd=float(np.nanstd(xs)),
                    d_mean_in_real_sd=float((np.nanmean(xs)-m)/sd),sd_ratio=float(np.nanstd(xs)/sd) if sd else None)
    real_tab[split]=tab
    meta[split]=dict(fit_stats=FIT,families=len(F),bots=sum(len(v) for v in fam.values()),objective=fv,weights={f:round(w,4) for f,w in fw.items()},family_sizes={f:len(v) for f,v in fam.items()})
    # (a) field
    L={str(s):[path(i) for i in draw_table(fw,fam,rng_for(split+'_field',s))] for s in range(1,a.seeds+1)}
    scn.append(dict(name=f'{split}_field',split=split,kind='listed',recipe='family-first draw, weights fitted to real field statistics (field_v0_realism.json)',lineups=L))
    # (c) clones: 3 seats from one family (distinct bots), rest drawn from field weights, other families
    elig=collections.defaultdict(list)
    for i,e in reg.items():
        if e['split']==split and e['scenario_eligible'] and e['family'] in fw: elig[e['family']].append(i)
    ksz=3 if any(len(v)>=3 for v in elig.values()) else max(len(v) for v in elig.values())
    big=[f for f in F if len(elig[f])>=ksz]; Lc={}
    for s in range(1,a.seeds+1):
        r=rng_for(split+'_clones',s)
        f=r.choice(big); cl=r.sample(sorted(elig[f]),ksz)
        rest_fw={g:w for g,w in fw.items() if g!=f}
        rest=draw_table(rest_fw,fam,r,n=5-len(cl)); t=cl+rest; r.shuffle(t); Lc[str(s)]=[path(i) for i in t]
    scn.append(dict(name=f'{split}_clones',split=split,kind='listed',recipe=('%d seats = %d distinct bots of one family (drawn uniformly among families with >=%d eligible bots; measured or not), %d seats field-weighted from other families'%(ksz,ksz,ksz,5-ksz))+('' if ksz==3 else '. Only 2-clone tables are possible in VALIDATE'),lineups=Lc))
    meta[split]['clone_families']=big
# (b) strong
def pid(frag): 
    m=[i for i in reg if i.endswith(frag)]; assert len(m)==1,(frag,m); return m[0]
dev_strong=[pid('hellopockerFH:hero_bots/bot_v16_squeeze_C_metacap/bot'),pid('hellopockerFH:hero_bots/bot_v16_ship/bot'),pid('tumbleweed:bots/gunslinger/bot'),pid('tumbleweed:bots/tumbleweeddutch_v21/bot'),pid('tumbleweed:bots/tumbleweed_q1/bot')]
for i in dev_strong: assert reg[i]['split']=='develop' and reg[i]['scenario_eligible'],i
scn.append(dict(name='develop_strong',split='develop',kind='listed',recipe='fixed five identified real finishers (see notes); seat order shuffled by seed',
   identified=dict(zip(dev_strong,['5th International (submitted v16_squeeze_C_metacap)','qualified from 500+ (v16_ship, qualifier entry)','4th International, 5.53 BB/100 (Gunslinger)','Qualifier 2 #14, qualified (Dutch)','Qualifier 1 #28'])),
   lineups={str(s):[path(i) for i in rng_for('develop_strong',s).sample(dev_strong,5)] for s in range(1,a.seeds+1)}))
goku=pid('goku:bots/bot'); gk_fam=[i for i in reg if reg[i]['family']==reg[goku]['family'] and reg[i]['scenario_eligible']]
upper=sorted(i for i in reg if 'generated-pool/gen_upper' in i and reg[i]['scenario_eligible'] and reg[i]['split']=='validate')
Lv={}
for s in range(1,a.seeds+1):
    r=rng_for('validate_strong',s); Lv[str(s)]=[path(i) for i in r.sample(gk_fam,len(gk_fam))+r.sample([u for u in upper if u not in gk_fam],5-len(gk_fam))]
    r.shuffle(Lv[str(s)])
scn.append(dict(name='validate_strong_partial',split='validate',kind='listed',recipe='only goku (UK 3rd, 7.57 BB/100) and its family sibling are identified as high finishers in VALIDATE; remaining seats are gen_upper_* bots, which are the goku author\'s own upper-tier label, NOT a real result',
   identified={goku:'UK national 3rd, 7.57 BB/100 over 117 matches (Q2 41st)'},lineups=Lv))
doc=dict(version='field_v0',built=datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'),
  split_rule={'develop':'linxkon/hellopockerFH, TimoJanssen1/tumbleweed, advitrocks9/fullhouse-bot (+ NousResearch Husky once adapted)','validate':'clarkechong/fullhouse-2026-goku, rdimitrescu/fullhouse-bot-arena','sealed':'ZealousEar/PokerBot (both refs), txnujk09/fullhouse-poker-bot, luv-barnwal/crimsonbot-fullhouse-poker-bot (no scenario built)'},
  note='kind "listed": lineups[seed] is the list of five opponent directories (relative to season2-handoff), a pure function of (scenario name, seed) via sha256-seeded random.Random, precomputed by pool/scenarios/make_field_v0.py. bench/scenarios.py lineup() returns them.',
  targets={s:dict(mean=T[s][0],sd=T[s][1],bots=T[s][2]) for s in STATS},fit_meta=meta,scenarios=scn)
json.dump(doc,open(f'{S2}/results/experiments/realcode/field_gate1_v0.json','w'),indent=1)
json.dump(real_tab,open(f'{S2}/results/experiments/realcode/field_gate1_v0_realism.json','w'),indent=1)
for split,tab in real_tab.items():
    print(split,meta[split]['families'],'families',meta[split]['bots'],'bots')
    for s,r in tab.items(): print(f"  {'F' if r['fitted'] else '-'} n={r['pool_bots_measurable']:3d} {s:13s} real {r['real_mean']:.3f}±{r['real_sd']:.3f} | uniform {r['uniform_pool_mean'] if r['uniform_pool_mean'] is None else round(r['uniform_pool_mean'],3)} | seats {r['seat_mean']:.3f}±{r['seat_sd']:.3f}  dmean {r['d_mean_in_real_sd']:+.2f}sd  sdratio {r['sd_ratio']:.2f}")
