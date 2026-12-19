"""Gate 2 (attempt 2) G2-7: heads-up 300 BB (30,000 chips, 50/100, 200 hands, both seat orders) against the 24 opponents of the endgame bench, on FRESH seeds 811-820,
for ev3g_debug and <build>_debug, with the endgame bench's own functions (results/experiments/fmt2/endgame_run.py, read, not edited; its OUT and seeds are replaced here).
Records: results/gate2/<name>/endgame/matches.jsonl (resumable), excluded.jsonl (errors/time-outs, re-run up to 2 more times by the bench's own loop).
Usage: python -m tools.gate2.endgame_g2 BUILD_FOLDER [--workers 6]"""
import argparse, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "results/experiments/fmt2"))
import endgame_run as E                                            # noqa: E402

SEEDS = range(811, 821)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("build"); ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    b = Path(a.build).resolve(); name = b.name
    E.OUT = S2 / "results/gate2" / name / "endgame"
    (E.OUT / "work").mkdir(parents=True, exist_ok=True)
    E.FORMATS["hu300"]["seeds"] = SEEDS
    E.HEROES[name] = Path(str(b) + "_debug")
    js = [j for j in E.jobs(["ev3g", name]) if j["fmt"] == "hu300"]
    jl = E.OUT / "matches.jsonl"
    done = {json.loads(l)["key"] for l in jl.read_text().splitlines() if json.loads(l).get("ok")} if jl.exists() else set()
    todo = [j for j in js if E.key(j) not in done]
    print("endgame todo %d of %d" % (len(todo), len(js)), flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(E.run_one, todo):
            with open(jl, "a") as f:
                f.write(json.dumps(r) + "\n")
    print("endgame done", name, flush=True)


if __name__ == "__main__":
    main()
