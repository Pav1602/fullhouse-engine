"""T5: one 100-hand match in --mode docker (official sandbox container): the ev_reraise counters are above zero.
Run from season2-handoff/:  .venv/bin/python results/experiments/ev1/t5_docker.py"""
import json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
os.environ["BENCH_COLLECT_DBG"] = "1"
from bench.runner import MatchSpec, run_specs, dedupe_ids
tables = json.loads((ROOT / "results/experiments/ev1/tables_develop.json").read_text())
opps = [str((ROOT / p).resolve()) for p in tables[0]]
ids = dedupe_ids([Path(o).name for o in opps])
hero = str(ROOT / "bots/variants/ev1_debug")
spec = MatchSpec(bots=[hero] + opps, ids=["ev1_debug"] + ids, seed=int(sys.argv[1]) if len(sys.argv) > 1 else 9401, hands=100, match_id="ev1_T5_dock", tag={"arm": "dbg"})
rec = run_specs([spec], run_id="ev1_T5", workers=1, mode="docker", timeout_s=1500, progress=False)[0]
out = {"status": rec["status"], "n_hands_played": rec.get("n_hands_played"), "bot_errors": rec.get("bot_errors", {}).get("ev1_debug"),
       "counters": {k: v for k, v in rec["dbg"]["ev1_debug"]["counts"].items() if k.startswith("ev") or k in ("dbg.decisions", "live.hands_tracked", "live.error", "guard.exception", "guard.feature_error")},
       "chip_delta": rec.get("chip_delta", {}).get("ev1_debug")}
Path(ROOT / "results/experiments/ev1/T5_docker.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
c = out["counters"]
assert rec["status"] == "ok" and c.get("ev.opp", 0) > 0 and c.get("ev.fired", 0) > 0, "T5 FAIL"
print("T5 PASS")
