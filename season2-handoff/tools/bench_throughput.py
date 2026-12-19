"""A5: matches per minute, old path against new path, at 8, 16 and 20 concurrent matches.

  PYTHONHASHSEED=0 .venv/bin/python -m tools.bench_throughput [--units house,rival1,gen2] [--conc 8,16,20] [--n 48] [--reps 1]

old = mode subprocess, no thread variables; new = mode inproc with BENCH_ONE_THREAD=1 (and BENCH_INPROC_COPY as in the
environment, default json). Each cell plays the SAME n stored matches (sampled as in tools/bench_equiv.py, held-back ids
excluded) with `conc` matches alive at once, calling bench.runner.run_one directly (records go to
results/experiments/benchspeed/tp_runs/, nothing in results/runs/). Machine rules: a cell does not start until the 1-minute
load is under --start-load (default 13); a match is not started while the load is above --brake (default 26); the load before,
at the end and the peak seen are written beside every cell. Cells alternate old/new and the order flips on every repetition.
Output: results/experiments/benchspeed/throughput.json (appended per cell) and a table on stdout.
"""
import argparse
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_one                       # noqa: E402
from tools.bench_equiv import UNITS, candidates, sample           # noqa: E402

OUT = S2 / "results" / "experiments" / "benchspeed"
PATHS = {"old": ("subprocess", {"BENCH_FAST": "0"}), "new": ("inproc", {"BENCH_ONE_THREAD": "1"})}
UNIT_MAP = {"house": "house", "rival1": "rival1", "gen2": "gen2"}


def load1():
    return float(open("/proc/loadavg").read().split()[0])


def cell(unit, conc, path, recs, start_load, brake, tag):
    while load1() > start_load:
        time.sleep(3)
    mode, env = PATHS[path]
    saved = {k: os.environ.get(k) for k in ("BENCH_ONE_THREAD", "BENCH_FAST")}
    os.environ.pop("BENCH_ONE_THREAD", None)
    os.environ.pop("BENCH_FAST", None)
    os.environ.update(env)
    peak, braked, stop = [load1()], [0], threading.Event()

    def sampler():
        while not stop.is_set():
            peak[0] = max(peak[0], load1())
            time.sleep(1)

    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    l0 = load1()

    def one(r):
        while load1() > brake:
            braked[0] += 1
            time.sleep(1)
        return run_one(MatchSpec(**r["spec"]), OUT / "tp_runs" / tag, mode, 1500.0)

    t0 = time.time()
    try:
        with ThreadPoolExecutor(conc) as ex:
            res = list(ex.map(one, recs))
    finally:
        wall = time.time() - t0
        stop.set()
        for k, v in saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
    ok = [r for r in res if r["status"] == "ok"]
    return {"unit": unit, "conc": conc, "path": path, "n": len(recs), "ok": len(ok), "wall_s": round(wall, 1), "per_min": round(60 * len(ok) / wall, 1),
            "load_before": l0, "load_end": load1(), "load_peak": round(peak[0], 1), "braked_s": braked[0],
            "mean_match_wall_s": round(sum(r["wall_s"] for r in ok) / max(1, len(ok)), 2),
            "per_hand_net_sha": __import__("hashlib").sha1(json.dumps([r["per_hand_net"] for r in ok], sort_keys=True).encode()).hexdigest()[:12]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", default="house,rival1,gen2")
    ap.add_argument("--conc", default="8,16,20")
    ap.add_argument("--n", type=int, default=48)
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--start-load", type=float, default=13.0)
    ap.add_argument("--brake", type=float, default=26.0)
    ap.add_argument("--out", default=str(OUT / "throughput.json"))
    a = ap.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0":
        sys.exit("run with PYTHONHASHSEED=0")
    OUT.mkdir(parents=True, exist_ok=True)
    cells = []
    outp = Path(a.out)
    if outp.exists():
        cells = json.loads(outp.read_text())
    for u in a.units.split(","):
        recs = sample(candidates(UNITS[UNIT_MAP[u]][1]), a.n, seed=424242)
        for rep in range(a.reps):
            for conc in [int(x) for x in a.conc.split(",")]:
                order = ["old", "new"] if (rep + conc) % 2 == 0 else ["new", "old"]
                for p in order:
                    c = cell(u, conc, p, recs, a.start_load, a.brake, "%s_%d_%s_%d" % (u, conc, p, rep))
                    c["rep"] = rep
                    cells.append(c)
                    outp.write_text(json.dumps(cells, indent=1))
                    print(json.dumps(c), flush=True)
    print("\n| unit | conc | old per min | new per min | speedup | load old (before/peak) | load new (before/peak) |\n|---|---|---|---|---|---|---|")
    keyed = {}
    for c in cells:
        keyed.setdefault((c["unit"], c["conc"]), {}).setdefault(c["path"], []).append(c)
    for (u, k), d in keyed.items():
        if "old" in d and "new" in d:
            o, n = sum(x["per_min"] for x in d["old"]) / len(d["old"]), sum(x["per_min"] for x in d["new"]) / len(d["new"])
            print("| %s | %d | %.0f | %.0f | %.2fx | %s/%s | %s/%s |" % (u, k, o, n, n / o, d["old"][-1]["load_before"], d["old"][-1]["load_peak"], d["new"][-1]["load_before"], d["new"][-1]["load_peak"]))


if __name__ == "__main__":
    main()
