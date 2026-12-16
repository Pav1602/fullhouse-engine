import json, sys, os
os.environ["BENCH_COLLECT_DBG"]="1"; os.environ["BENCH_EV_COLLECT"]="1"
sys.path.insert(0,'.')
from bench.runner import MatchSpec, run_specs
from pathlib import Path
T=json.load(open('results/experiments/ev1/tables_develop.json'))
ti=int(sys.argv[1]) if len(sys.argv)>1 else 0
opp=[str(Path(x).resolve()) for x in T[ti]]
hero=str(Path('bots/variants/ev1_debug').resolve())
ids=[Path(o).name for o in opp]
from bench.runner import dedupe_ids
ids=dedupe_ids(ids)
specs=[MatchSpec(bots=opp[:r]+[hero]+opp[r:], ids=ids[:r]+['ev1_debug']+ids[r:], seed=3, hands=200, match_id="smoke_t%d_r%d"%(ti,r), tag={"hero":"ev1_debug","arm":"A"}) for r in (0,3)]
recs=run_specs(specs, run_id="ev1_smoke", workers=2)
for r in recs:
    print(r["status"], r.get("detail"))
    if r["status"]=="ok":
        print(r["chip_delta"]["ev1_debug"], r["n_hands_played"], {k:v for k,v in r["dbg"]["ev1_debug"]["counts"].items() if k.startswith("ev") or "error" in k or "guard" in k})
        pr=r.get("probe",[])
        print(len(pr), pr[:3])
