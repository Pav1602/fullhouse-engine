"""A4 test: two concurrent run_specs calls, 20 workers each, BENCH_SLOTS=N (default 8): never more than N matches alive.

  PYTHONHASHSEED=0 .venv/bin/python -m tools.bench_slots_test [--slots 8] [--specs 60] [--hands 30] [--off]

Parent starts two child processes (each a run_specs with 20 workers over its own specs, records under
results/experiments/benchspeed/slots_runs/) and counts live `bench.runner --worker` processes every 0.5 s from /proc.
--off repeats it without BENCH_SLOTS to show the uncapped peak. Writes results/experiments/benchspeed/slots_test.json.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

S2 = Path(__file__).resolve().parent.parent
OUT = S2 / "results" / "experiments" / "benchspeed"


def live_workers():
    n = 0
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                c = open("/proc/%s/cmdline" % d, "rb").read().split(b"\0")
            except OSError:
                continue
            if b"bench.runner" in c and b"--worker" in c and any(b"slots_runs" in x for x in c):      # only this test's workers (other runs may be alive)
                n += 1
    return n


def child(tag, n_specs, hands, workers):
    sys.path.insert(0, str(S2))
    from bench import runner as R
    R.RUNS_ROOT = OUT / "slots_runs"
    bots = [str(S2 / "bots" / b) for b in ("aggressor", "mathematician", "ref_bot_2", "shark", "template", "skantbot8")]
    specs = [R.MatchSpec(bots=bots, seed=7000 + i + (1000 if tag == "b" else 0), hands=hands, match_id="slots_%s_%d" % (tag, i)) for i in range(n_specs)]
    recs = R.run_specs(specs, run_id="slots_%s_%d" % (tag, int(time.time())), workers=workers, mode="subprocess", progress=False, resume=False)
    print(json.dumps({"tag": tag, "ok": sum(r["status"] == "ok" for r in recs), "n": len(recs)}), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slots", type=int, default=8)
    ap.add_argument("--specs", type=int, default=60)
    ap.add_argument("--hands", type=int, default=30)
    ap.add_argument("--workers", type=int, default=20)
    ap.add_argument("--off", action="store_true", help="BENCH_SLOTS=0 (uncapped)")
    ap.add_argument("--default", action="store_true", help="BENCH_SLOTS unset: the default cap of 20 (bench/slots.py)")
    ap.add_argument("--child", nargs=1)
    a = ap.parse_args()
    if a.child:
        return child(a.child[0], a.specs, a.hands, a.workers)
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2)}
    env.pop("BENCH_SLOTS", None)
    if a.off:
        env["BENCH_SLOTS"] = "0"
    elif not a.default:
        env["BENCH_SLOTS"] = str(a.slots)
    cmds = [[sys.executable, "-m", "tools.bench_slots_test", "--child", t, "--specs", str(a.specs), "--hands", str(a.hands), "--workers", str(a.workers)] for t in ("a", "b")]
    procs = [subprocess.Popen(c, cwd=str(S2), env=env, stdout=subprocess.PIPE, text=True) for c in cmds]
    samples, t0 = [], time.time()
    while any(p.poll() is None for p in procs):
        samples.append(live_workers())
        time.sleep(0.5)
    res = [json.loads(p.stdout.read().strip().splitlines()[-1]) for p in procs]
    out = {"slots": 0 if a.off else (20 if a.default else a.slots), "workers_each": a.workers, "specs_each": a.specs, "hands": a.hands, "wall_s": round(time.time() - t0, 1),
           "peak_live": max(samples), "samples": len(samples), "mean_live": round(sum(samples) / len(samples), 2), "children": res,
           "load_after": open("/proc/loadavg").read().split()[:3]}
    print(json.dumps(out))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / ("slots_test_off.json" if a.off else ("slots_test_default.json" if a.default else "slots_test.json"))).write_text(json.dumps(out, indent=1))
    cap = 20 if a.default else a.slots
    if not a.off and out["peak_live"] > cap:
        sys.exit("FAIL: %d matches alive with %d slots" % (out["peak_live"], cap))


if __name__ == "__main__":
    main()
