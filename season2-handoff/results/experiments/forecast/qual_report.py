import json,sys
print("| bot | status | hands | errors (kinds) | timeouts | illegal replies | slowest decision s | peak mem MB | chips |"); print("|---|---|---|---|---|---|---|---|---|")
from collections import Counter
for run in sys.argv[1:]:
  for l in open('results/runs/%s/matches.jsonl'%run):
    r=json.loads(l); c=r['spec']['tag']['cand']; e=r['bot_errors'].get(c,[]) if r['status']=='ok' else ['FAILED']
    k=Counter(x.split(':')[0] for x in e); oth={b:len(v) for b,v in r.get('bot_errors',{}).items() if v and b!=c}
    print("| %s | %s | %s | %s | %d | %s | %s | %s | %s |"%(c,r['status'],r.get('n_hands_played'),dict(k) or '-',k.get('timeout',0),r.get('illegal',{}).get(c,'-'),r['host_decision'].get(c,{}).get('max_s'),r.get('peak_mem_mb',{}).get(c),round(r['chip_delta'][c]) if r['status']=='ok' else '-')+(" refs errs %s"%oth if oth else ""))
