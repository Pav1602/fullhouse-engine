"""Forecast-field driver. Run from season2-handoff with the container shim first on PATH.
  fc.py qual RUN_ID name1 name2 ...        part 1: each candidate vs the five reference bots, seed 1, 400 hands
  fc.py specs RUN_ID SPECS.json [--workers 4]   generic: SPECS.json = list of {bots:[paths], ids:[..], seed, match_id, tag}
"""
import sys, json, time, os
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rc                                     # patches the pool slot to start fcworker.py
from rc import S2
from bench.runner import MatchSpec, run_specs

CAND = {"aurelien_v2": "pool/src/aurelien-blanquet__Hackathon-Fullhouse/bots/v2"}
def cand_path(n): return CAND.get(n) or "pool/forecast/" + n
def refs(): return [l.strip() for l in (S2 / "pool/forecast/KIT/ref_bots.txt").read_text().split() if l.strip()]

def run(specs, rid, workers=4):
    t0 = time.time(); recs = run_specs(specs, run_id=rid, workers=workers, mode="docker-pool", progress=False)
    bad = [r for r in recs if r["status"] != "ok"]
    print("DONE %s matches %d failed %d wall %.0fs load %.1f" % (rid, len(recs), len(bad), time.time() - t0, os.getloadavg()[0]), flush=True)

if __name__ == "__main__":
    cmd = sys.argv[1]; rid = sys.argv[2]
    if cmd == "qual":
        rf = [str(Path(p).resolve().parent) for p in refs()]
        rids = [Path(p).name for p in rf]
        specs = []
        for n in sys.argv[3:]:
            c = str((S2 / cand_path(n)).resolve())
            specs.append(MatchSpec(bots=[c] + rf, ids=[n] + rids, seed=1, hands=400, match_id="fcq_" + n, tag={"cand": n}))
        run(specs, rid, 4)
    else:
        raw = json.loads(Path(sys.argv[3]).read_text())
        w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
        specs = [MatchSpec(bots=[str((S2 / b).resolve()) for b in s["bots"]], ids=s["ids"], seed=s["seed"], hands=400, match_id=s["match_id"], tag=s["tag"]) for s in raw]
        run(specs, rid, w)
