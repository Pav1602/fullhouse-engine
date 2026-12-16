"""Solve n=3..6, S=2..12 with pfsolve (<= 6 threads, nice 19). Pools are shared per n; logs one line per game.
  nice -n 19 .venv/bin/python tools/solver/run_all.py [--n 4] [--S 8] [--iters 300] [--m 30000000]"""
import argparse, os, subprocess, sys, time
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
BIN = str(S2 / "tools/solver/pfsolve")
W = S2 / "results/experiments/solver/work"
ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, nargs="*", default=[3, 4, 5, 6]); ap.add_argument("--S", type=int, nargs="*", default=list(range(2, 13)))
ap.add_argument("--iters", type=int, default=300); ap.add_argument("--m", type=int, default=0); ap.add_argument("--tag", default="")
ap.add_argument("--keep-key", action="store_true", help="n=4,S=8 gets 5x the iterations")
a = ap.parse_args()
W.mkdir(parents=True, exist_ok=True)
env = {**os.environ, "OMP_NUM_THREADS": "6"}
for n in a.n:
    m = a.m or {3: 30_000_000, 4: 30_000_000, 5: 15_000_000, 6: 15_000_000}[n]
    for kind, seed in (("tr", 1000 + n), ("ho", 2000 + n)):
        p = W / ("pool%d_%s_%d.pool" % (n, kind, m))
        if not p.exists():
            subprocess.check_call(["nice", "-n", "19", BIN, "gen", str(n), str(m), str(seed), str(p)], env=env)
    for S in a.S:
        it = a.iters * (5 if (n == 4 and S == 8 and a.keep_key) else 1)
        out = W / ("strat_n%d_S%d%s.strat" % (n, S, a.tag))
        t0 = time.time()
        r = subprocess.run(["nice", "-n", "19", BIN, "solve", str(W / ("pool%d_tr_%d.pool" % (n, m))), str(n), str(S), str(it), "0", "1", str(out),
                            str(W / ("pool%d_ho_%d.pool" % (n, m))), "6"], env=env, capture_output=True, text=True)
        (W / ("log_n%d_S%d%s.txt" % (n, S, a.tag))).write_text(r.stdout + r.stderr)
        fin = [l for l in r.stdout.splitlines() if l.startswith("FINAL")]
        print("n=%d S=%d iters=%d m=%d %.0fs | %s" % (n, S, it, m, time.time() - t0, " || ".join(fin)), flush=True)
