"""One arm on a mirror table. From season2-handoff/:
  .venv/bin/python results/experiments/mirror/mirror_run.py RUN_ID TABLE HERO_DIR [--seeds 1-20] [--hands 400] [--workers 8] [--collect ev|atlas|dbg|none] [--opp-dir DIR]
TABLE = bundle name x (scenario develop_mirror_x). --opp-dir overrides the five opponent dirs (e.g. frozen/ev2g_debug for counters).
Specs: seeds x rotations 0-5; match id mir_<RUN_ID>_s<seed>_r<rot>; run folder results/runs/mir_<RUN_ID>; gz copy results/experiments/mirror/runs/<RUN_ID>.jsonl.gz.
Subprocess mode only (all bots are our own code)."""
import argparse, gzip, json, os, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_specs, dedupe_ids      # noqa: E402
from bench.compare import hero_id                                # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("run_id"); ap.add_argument("table"); ap.add_argument("hero")
ap.add_argument("--seeds", default="1-20"); ap.add_argument("--hands", type=int, default=400)
ap.add_argument("--workers", type=int, default=5); ap.add_argument("--collect", default="none", choices=["ev", "atlas", "dbg", "none"])
ap.add_argument("--opp-dir", default=None)
a = ap.parse_args()
name = "develop_mirror_" + a.table
assert name.startswith("develop_mirror_") and not name.startswith(("validate_", "sealed_"))
d = json.load(open(S2 / "pool/scenarios/mirror_v0.json"))
scn = {s["name"]: s for s in d["scenarios"]}[name]
assert scn["split"] == "develop"
lo, hi = [int(x) for x in a.seeds.split("-")]
os.environ["BENCH_COLLECT_DBG"] = "1" if a.collect != "none" else ""
if a.collect == "ev": os.environ["BENCH_EV_COLLECT"] = "1"
if a.collect == "atlas": os.environ["BENCH_ATLAS_COLLECT"] = "1"
if not os.environ["BENCH_COLLECT_DBG"]: del os.environ["BENCH_COLLECT_DBG"]
hero = str((S2 / a.hero).resolve())
specs = []
for seed in range(lo, hi + 1):
    table = [str((S2 / (a.opp_dir or p)).resolve()) for p in scn["lineups"][str(seed)]]
    opp_ids = dedupe_ids([Path(t).name for t in table]); hid = hero_id(hero, opp_ids)
    for rot in range(6):
        specs.append(MatchSpec(bots=table[:rot] + [hero] + table[rot:], ids=opp_ids[:rot] + [hid] + opp_ids[rot:], seed=seed, hands=a.hands,
                               match_id="mir_%s_s%d_r%d" % (a.run_id, seed, rot),
                               tag={"arm": a.run_id, "table": a.table, "rot": rot, "hero": hid, "seed": seed}))
recs = run_specs(specs, run_id="mir_" + a.run_id, workers=min(a.workers, 8), mode="subprocess", progress=False)
bad = [r for r in recs if r["status"] != "ok"]
out = S2 / "results/experiments/mirror/runs"; out.mkdir(parents=True, exist_ok=True)
with gzip.open(out / (a.run_id + ".jsonl.gz"), "wt") as f:
    for r in recs: f.write(json.dumps(r) + "\n")
print("DONE", a.run_id, len(recs), "failed", len(bad), [(r["spec"]["match_id"], r.get("detail")) for r in bad][:3])
