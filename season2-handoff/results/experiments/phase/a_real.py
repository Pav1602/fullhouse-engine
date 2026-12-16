"""Question A: phase profile of real season 1 logs. Reads data/real_s1/public/*/*.json (parsed as data) via tools.real_logs.reconstruct_match.
Output: results/experiments/phase/a_real_matches.csv (row-level, per match) and a_real_summary.json"""
import json,glob,sys,csv,collections,os
sys.path.insert(0,'.')
from tools.real_logs import reconstruct_match
OUT='results/experiments/phase/'
rows=[];perhand=[]
for f in sorted(glob.glob('data/real_s1/public/*/*.json')):
    d=json.load(open(f))
    if d['status']!='complete' or not d['hands'] or len(d['bots'])!=6: continue
    tgt=d['n_hands_target']; nh=len(d['hands'])
    fin={b['bot_id']:b['final_stack'] for b in d['bots']}
    busts=sum(1 for v in fin.values() if v==0)
    tourn=str(d['tournament'])
    cat='official' if tourn.startswith('Fullhouse 2026') else 'internal'
    hs=[h for h in reconstruct_match(f)]
    mism=[h for h in hs if h.hand_num==-1]
    real=[h for h in hs if h.hand_num!=-1]
    tracked=not mism and not any(i for h in real for i in h.issues if not i.startswith('match_over'))
    played=[h for h in real if h.seats]
    rows.append(dict(file=os.path.basename(f),cat=cat,tourn=tourn,target=tgt,hands_file=nh,hands_played=len(played),busts=busts,tracked=tracked,
      fin=sorted(fin.values(),reverse=True),ended=(busts==5),full=(nh>=tgt),
      alive=[len(h.seats) for h in real], stack_end=[sorted(h.stack_end.values(),reverse=True) for h in real] if tracked else None,
      winner_id=max(fin,key=fin.get), series=[{k:v for k,v in h.stack_end.items()} for h in real] if tracked else None))
json.dump(rows,open(OUT+'a_real_matches.json','w'))
print(len(rows))
