"""Checks field_v0.json lineups: five distinct bots, scenario_eligible, right split, never sealed, optional --hero-family exclusion. python3 -I"""
import json, os, sys, collections
S2=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))
reg={('pool/staged/'+''.join(c if c.isalnum() or c in '._-' else '_' for c in e['id'])):e for e in json.load(open(f'{S2}/pool/registry.json'))}
d=json.load(open(f'{S2}/pool/scenarios/field_v0.json')); hero_fam=sys.argv[1] if len(sys.argv)>1 else None
bad=0
for s in d['scenarios']:
    seeds=len(s['lineups']); fam_hist=collections.Counter()
    for sd,L in s['lineups'].items():
        e=[reg[p] for p in L]
        ok=len(set(L))==5 and all(x['scenario_eligible'] and x['split']==s['split'] and x['split']!='sealed' for x in e) and all(os.path.isdir(f'{S2}/{p}') for p in L)
        if hero_fam and any(x['family']==hero_fam for x in e): ok=False
        bad+=not ok; fam_hist[len({x['family'] for x in e})]+=1
        if not ok: print('BAD',s['name'],sd)
    print(s['name'],seeds,'seeds; distinct families per table:',dict(sorted(fam_hist.items())))
print('violations',bad)
