"""Run the state bench: every build on all 48 states x 2 deck seeds (3001, 3002), 200 hands, stacks restored before every hand. At most 6 matches at once.
From season2-handoff/: PYTHONHASHSEED=0 nice -n 19 .venv/bin/python results/experiments/statebench/run_states.py
Records results/runs/sb_<build>[_retry1]/matches.jsonl. Bad = status != ok or any bot error; re-run once; counts in exclusions.json."""
import json, sys, time
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec
from bench.reset_runner import run_specs_reset
HERE = Path(__file__).parent
BUILDS = {"ev8t": "results/experiments/ev3/frozen/ev8t", "ev3g_t": "results/experiments/statebench/builds/ev3g_t", "ev8c_t": "results/experiments/statebench/builds/ev8c_t",
          "ev8f_t": "results/experiments/statebench/builds/ev8f_t", "ev9e_t": "results/experiments/statebench/builds/ev9e_t"}
SEEDS = (3001, 3002); HANDS = 200; BLOCK = 12
def bad(r): return r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())
def spec(st, seed, build):
    bots = [str((S2 / b).resolve()) for b in st["bots"]]
    bots[st["hero_index"]] = str((S2 / BUILDS[build]).resolve())
    stt = {"alive": st["alive"], "stacks": st["stacks"], "button": st["button"]}
    return MatchSpec(bots=bots, ids=st["ids"], seed=seed, hands=HANDS, match_id="sb_st%d_d%d" % (st["id"], seed),
                     tag={"state": stt, "state_id": st["id"], "seed": seed, "arm": build, "table": "state"})
def main():
    states = json.loads((HERE / "states.json").read_text())["states"]
    assert not any(f in json.dumps(s["bots"]) for s in states for f in ("t02", "t04", "t07", "t10"))
    stats = {b: {"matches": 0, "first_pass_bad": 0, "still_bad": 0} for b in BUILDS}
    for i in range(0, len(states), BLOCK):
        for b in BUILDS:
            specs = [spec(st, sd, b) for st in states[i:i + BLOCK] for sd in SEEDS]
            recs = run_specs_reset(specs, "sb_" + b, reset=True, workers=6)
            todo = [(s, r) for s, r in zip(specs, recs) if bad(r)]
            stats[b]["matches"] += len(recs); stats[b]["first_pass_bad"] += len(todo)
            if todo:
                rr = run_specs_reset([s for s, _ in todo], "sb_%s_retry1" % b, reset=True, workers=6)
                stats[b]["still_bad"] += sum(1 for r in rr if bad(r))
            print(time.strftime("%H:%M:%S"), b, "states", i, "-", i + BLOCK - 1, flush=True)
    (HERE / "exclusions.json").write_text(json.dumps(stats, indent=1)); print("DONE", json.dumps(stats))
main()
