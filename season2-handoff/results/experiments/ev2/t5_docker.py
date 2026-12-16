"""T5: one 100-hand match in --mode docker (official sandbox container): the counters of BOTH rungs (ev_reraise v1.2, ev_steal) are above zero.
Run from season2-handoff/:  .venv/bin/python results/experiments/ev2/t5_docker.py [seed]   (default 9501; first table of tables_develop.json)"""
import json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
os.environ["BENCH_COLLECT_DBG"] = "1"
from bench.runner import MatchSpec, run_specs, dedupe_ids
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 9501
tables = json.loads((ROOT / "results/experiments/ev11/tables_develop.json").read_text())
opps = [str((ROOT / p).resolve()) for p in tables[0]]
ids = dedupe_ids([Path(o).name for o in opps])
hero = str(ROOT / "bots/variants/ev2_debug")
spec = MatchSpec(bots=[hero] + opps, ids=["ev2_debug"] + ids, seed=seed, hands=100, match_id="ev2_T5_dock", tag={"arm": "dbg"})
rec = run_specs([spec], run_id="ev2_T5_%d" % seed, workers=1, mode="docker", timeout_s=1500, progress=False)[0]
out = {"seed": seed, "mode": rec.get("mode"), "status": rec["status"], "n_hands_played": rec.get("n_hands_played"), "bot_errors": rec.get("bot_errors", {}).get("ev2_debug"),
       "counters": {k: v for k, v in rec["dbg"]["ev2_debug"]["counts"].items() if k.startswith(("ev.", "evs.")) or k in ("dbg.decisions", "live.hands_tracked", "live.error", "guard.exception", "guard.feature_error")},
       "chip_delta": rec.get("chip_delta", {}).get("ev2_debug")}
Path(ROOT / ("results/experiments/ev2/T5_docker_seed%d.json" % seed)).write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
c = out["counters"]
print("T5 PASS" if rec["status"] == "ok" and rec.get("mode") == "docker" and c.get("ev.opp", 0) > 0 and c.get("ev.fired", 0) > 0 and c.get("evs.opp", 0) > 0 and c.get("evs.fired", 0) > 0 else "T5 FAIL")
