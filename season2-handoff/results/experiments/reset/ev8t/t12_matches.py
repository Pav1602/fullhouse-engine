"""T1 (standard loop, seeds 501-504) and T2 (reset loop, seeds 1501-1502) matches of the two debug twins, rival develop field, six rotations, PYTHONHASHSEED=0.
Records results/runs/ev8t_<t1|t2>_<build>/matches.jsonl (counters under "dbg"); T1 also logs every hero reply to results/experiments/reset/ev8t/dec_<build>/<match>.jsonl.
From season2-handoff/: PYTHONHASHSEED=0 nice -n 19 .venv/bin/python results/experiments/reset/ev8t/t12_matches.py t1|t2 --workers 2"""
import argparse, os, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "results/experiments/ev3"))
os.environ["PYTHONHASHSEED"] = "0"; os.environ["BENCH_COLLECT_DBG"] = "1"
ap = argparse.ArgumentParser(); ap.add_argument("part", choices=["t1", "t2"]); ap.add_argument("--workers", type=int, default=2); a = ap.parse_args()
assert a.workers <= 4
HERE = Path(__file__).parent
BUILDS = {"ev8b_debug": S2 / "results/experiments/ev3/frozen/ev8b_debug", "ev8t_debug": S2 / "results/experiments/ev3/frozen/ev8t_debug"}
if a.part == "t1":
    src = (S2 / "results/experiments/ev8/run_ev8.py").read_text().replace("\nmain()\n", "\n")
    ns = {"__file__": str(S2 / "results/experiments/ev8/run_ev8.py"), "__name__": "run_ev8"}; exec(compile(src, "run_ev8.py", "exec"), ns)
    from bench.runner import run_specs
    for name, d in BUILDS.items():
        os.environ["BENCH_DEC_LOG"] = str(HERE / ("dec_" + name)); (HERE / ("dec_" + name)).mkdir(exist_ok=True)
        specs = ns["make_specs"]("rival", [501, 502, 503, 504], str(d), name)
        recs = run_specs(specs, run_id="ev8t_t1_" + name, workers=a.workers, mode="subprocess", progress=False)
        print(name, len(recs), [r["status"] for r in recs].count("ok"), flush=True)
else:
    src = (S2 / "results/experiments/reset/run_reset.py").read_text().replace("\nmain()\n", "\n")
    ns = {"__file__": str(S2 / "results/experiments/reset/run_reset.py"), "__name__": "rr"}; exec(compile(src, "rr", "exec"), ns)
    from bench.reset_runner import run_specs_reset
    for name, d in BUILDS.items():
        specs = ns["make_specs"]("rival", [1501, 1502], str(d), name)
        recs = run_specs_reset(specs, "ev8t_t2_" + name, reset=True, workers=a.workers)
        print(name, len(recs), [r["status"] for r in recs].count("ok"), flush=True)
