import json,glob,collections,hashlib
rows=[]
for f in sorted(glob.glob('data/real_s1/public/*/*.json')):
    d=json.load(open(f))
    hs=d['hands']
    fin=[b['final_stack'] for b in d['bots']]
    rows.append((f.split('/')[-2][:8],f[-13:],d['match_id'][:8],str(d['tournament'])[:40],d['status'],d['n_hands_target'],len(hs),len(d['bots']),sum(1 for x in fin if x==0)))
for r in rows: print(r)
print(len(rows),len({r[2] for r in rows}))
