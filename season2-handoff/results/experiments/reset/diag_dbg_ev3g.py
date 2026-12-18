"""ev8b_debug hero, rival seed 1501 rotation 0: counters in reset vs standard loop. BENCH_COLLECT_DBG=1 is set here."""
import json, os, sys
from pathlib import Path
os.environ["BENCH_COLLECT_DBG"] = "1"
S2 = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "results/experiments/reset"))
src = (S2 / "results/experiments/reset/run_reset.py").read_text().replace("\nmain()\n", "\n"); ns = {"__file__": str(S2 / "results/experiments/reset/run_reset.py"), "__name__": "rr"}; exec(compile(src, "rr", "exec"), ns)
from bench.reset_runner import run_specs_reset
hero = str(S2 / "results/experiments/ev3/frozen/ev3g_debug")
spec = [s for s in ns["make_specs"]("rival", [1501], hero, "ev8b_debug") if s.tag["rot"] == 0]
out = {}
for mode in (True, False):
    r = run_specs_reset(spec, "reset_dbg3g_%s" % ("reset" if mode else "std"), reset=mode, workers=1, resume=False)[0]
    c = r["dbg"]["hero"]["counts"]; out[mode] = c
    print("reset" if mode else "standard", r["status"], "hero level", r["chip_delta"]["hero"] / 400)
ks = sorted(set(out[True]) | set(out[False]))
print("%-45s %10s %10s" % ("counter", "reset", "standard"))
for k in ks:
    a, b = out[True].get(k, 0), out[False].get(k, 0)
    if any(t in k for t in ("self", "skip", "consume", "chain", "tracker", "eqc.view", "opp", "model", "fired", "narrow", "update")) or abs(a - b) > 50: print("%-45s %10s %10s" % (k, a, b))
