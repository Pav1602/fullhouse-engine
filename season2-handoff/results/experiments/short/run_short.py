"""Run short-start matches (pool/scenarios/short_v0.json, develop_short_* only). Run from S2.
  .venv/bin/python results/experiments/short/run_short.py --b bots/variants/base_flags_off --arms B --mode hu --seeds 10 --run-id short_base_hu --stats
  .venv/bin/python results/experiments/short/run_short.py --a bots/variants/sh_steal_all_debug --b bots/variants/base_flags_off --arms A --mode all --seeds 10 --run-id short_sh_steal_all --collect
--arms A runs only the probe arm (the base arm B comes from its own run: same specs, same match ids, so records pair on (scenario, seed, rot)).
Output: results/runs/<run-id>/matches.jsonl (resumable). subprocess mode."""
import argparse, os, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2)); os.chdir(S2)
ap = argparse.ArgumentParser()
ap.add_argument("--a"); ap.add_argument("--b", required=True)
ap.add_argument("--arms", default="AB"); ap.add_argument("--mode", default="all", choices=["hu", "3h", "all"])
ap.add_argument("--seeds", type=int, default=10); ap.add_argument("--workers", type=int, default=6)
ap.add_argument("--run-id", required=True); ap.add_argument("--stats", action="store_true", help="heads-up behaviour counters")
ap.add_argument("--collect", action="store_true", help="debug counters + per-firing opponent responses (needs a *_debug variant)")
ap.add_argument("--ev", action="store_true", help="debug counters + per-decision ev_reraise/ev_steal evidence (bench/evcollect.py); needs an ev2*_debug variant")
ap.add_argument("--family", default=None)
a = ap.parse_args()
if a.stats:
    os.environ["BENCH_SHORT_STATS"] = "1"
if a.collect:
    os.environ["BENCH_COLLECT_DBG"] = "1"; os.environ["BENCH_ATLAS_COLLECT"] = "1"
if a.ev:
    os.environ["BENCH_COLLECT_DBG"] = "1"; os.environ["BENCH_EV_COLLECT"] = "1"
from bench import short_start
from bench.runner import run_specs
sc = [s for s in short_start.load_short(S2 / "pool/scenarios/short_v0.json")
      if (a.mode == "all" or s["mode"] == a.mode) and (a.family is None or s["family"] == a.family)]
assert all(s["name"].startswith("develop_short_") for s in sc)
specs = short_start.build_specs(str((S2 / (a.a or a.b)).resolve()), str((S2 / a.b).resolve()), sc, list(range(1, a.seeds + 1)), arms=a.arms)
recs = run_specs(specs, run_id=a.run_id, workers=a.workers, mode="subprocess", progress=False)
bad = [r for r in recs if r["status"] != "ok"]
print(a.run_id, "matches", len(recs), "failed", len(bad), [(r["spec"]["match_id"], r["detail"]) for r in bad][:3])
