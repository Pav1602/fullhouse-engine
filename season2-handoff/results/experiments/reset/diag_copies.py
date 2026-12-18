"""(a) six copies of ev3g, reset mode, 2 seeds; (c-check) ev8b_debug in reset vs standard loop counters. Run: PYTHONHASHSEED=0 nice -n 19 .venv/bin/python results/experiments/reset/diag_copies.py"""
import json, sys, os
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(S2))
from bench.runner import MatchSpec
from bench.reset_runner import run_specs_reset
g = str(S2 / "results/experiments/ev3/frozen/ev3g")
specs = [MatchSpec(bots=[g] * 6, ids=["c%d" % i for i in range(6)], seed=s, hands=400, match_id="rs_copies_s%d" % s) for s in (1701, 1702)]
recs = run_specs_reset(specs, "reset_copies6", reset=True, workers=2, resume=False)
tot = [0] * 6
for r in recs:
    print(r["spec"]["seed"], r["status"], r["bot_errors"] and {k: v for k, v in r["bot_errors"].items() if v}, {k: round(v / 400, 1) for k, v in r["chip_delta"].items()}, "sum", sum(r["chip_delta"].values()))
    for i in range(6): tot[i] += r["chip_delta"]["c%d" % i] / 800
print("both seeds, BB/100 per seat:", [round(x, 1) for x in tot], "sum", round(sum(tot), 6))
