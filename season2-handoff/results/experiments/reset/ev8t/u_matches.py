"""ev8u2_debug live matches (hero decisions logged, hero requests stored): std = standard loop rival 501-504 (24 matches, compare with dec_ev8t_debug of T1), reset = reset loop rival 1501 six rotations for ev8t_debug and ev8u2_debug.
From season2-handoff/: PYTHONHASHSEED=0 nice -n 19 .venv/bin/python results/experiments/reset/ev8t/u_matches.py std|reset --workers 4"""
import argparse, os, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "results/experiments/ev3"))
os.environ["PYTHONHASHSEED"] = "0"; os.environ["BENCH_COLLECT_DBG"] = "1"
ap = argparse.ArgumentParser(); ap.add_argument("part", choices=["std", "reset"]); ap.add_argument("--workers", type=int, default=4); a = ap.parse_args(); assert a.workers <= 4
U = Path(__file__).parent / "u"; F = S2 / "results/experiments/ev3/frozen"
if a.part == "std":
    src = (S2 / "results/experiments/ev8/run_ev8.py").read_text().replace("\nmain()\n", "\n")
    ns = {"__file__": str(S2 / "results/experiments/ev8/run_ev8.py"), "__name__": "run_ev8"}; exec(compile(src, "run_ev8.py", "exec"), ns)
    from bench.runner import run_specs
    name = "ev8u2_debug"; (U / "dec_std").mkdir(exist_ok=True); (U / "states_std").mkdir(exist_ok=True)
    os.environ["BENCH_DEC_LOG"] = str(U / "dec_std"); os.environ["BENCH_STATE_LOG"] = str(U / "states_std")
    specs = ns["make_specs"]("rival", [501, 502, 503, 504], str(F / name), name)
    recs = run_specs(specs, run_id="ev8u2_std_" + name, workers=a.workers, mode="subprocess", progress=False)
    print(name, len(recs), [r["status"] for r in recs].count("ok"), flush=True)
else:
    src = (S2 / "results/experiments/reset/run_reset.py").read_text().replace("\nmain()\n", "\n")
    ns = {"__file__": str(S2 / "results/experiments/reset/run_reset.py"), "__name__": "rr"}; exec(compile(src, "rr", "exec"), ns)
    from bench.reset_runner import run_specs_reset
    for name in ("ev8t_debug", "ev8u2_debug"):
        (U / ("dec_reset_" + name)).mkdir(exist_ok=True); os.environ["BENCH_DEC_LOG"] = str(U / ("dec_reset_" + name))
        specs = ns["make_specs"]("rival", [1501], str(F / name), name)
        recs = run_specs_reset(specs, "ev8u2_reset_" + name, reset=True, workers=a.workers)
        print(name, len(recs), [r["status"] for r in recs].count("ok"), flush=True)
