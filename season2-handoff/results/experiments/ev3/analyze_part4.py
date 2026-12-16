"""Part 4. .venv/bin/python results/experiments/ev3/analyze_part4.py LO-HI BASE_ARM NEW_ARM SHIFT_BASE_ARM SHIFT_NEW_ARM   (new minus base, rung-three build as base; seeds LO-HI; shifted tables use the same seed range)"""
import sys, statistics, collections, json
sys.path.insert(0, "/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/results/experiments/ev3")
from lib3 import *
lo, hi = [int(x) for x in sys.argv[1].split("-")]
base, new, sbase, snew = sys.argv[2:6]
def cut(recs): return [r for r in recs if lo <= r["spec"]["tag"]["seed"] <= hi]
B, A = cut(load(base)), cut(load(new))
SB, SA = (cut(load(sbase)), cut(load(snew))) if sbase != "-" else (None, None)
assert check(A) + check(B) == 0
units = {k: v for k, v in UNITS.items() if k in ("mirror_ev2g", "crude_reraisers", "defender_call", "defender_raise", "ghost4", "house5ref")}
units.update(SHIFTS)
print("| unit | new - base [95%] | level base -> new | firings/100 by band 1-100, 101-200, 201-300, 301-400 | firings | all-fold when fired | net per firing |\n|---|---|---|---|---|---|---|")
out = {}
mean_d = []
for u, T in units.items():
    a, b = (SA, SB) if u in SHIFTS else (A, B)
    if a is None: continue
    d = paired([r for r in a if r["spec"]["tag"]["table"] in T], [r for r in b if r["spec"]["tag"]["table"] in T], T)
    bands = [band_rate(a, "sq", l, h, T)[0] for l, h in BAND]
    fr = [p for r, p in rows(a, "sq", T) if p.get("fired")]
    fo = [p for p in fr if p.get("all_fold") is not None]
    out[u] = d; mean_d.append(d[0])
    print("| %s | %s | %s -> %s | %s | %d | %s | %s |" % (u, ci(d), f1(level(b, T)[0]), f1(level(a, T)[0]), " / ".join("%.2f" % x for x in bands), len(fr),
          "%.3f" % statistics.fmean(p["all_fold"] for p in fo) if fo else "-", f1(statistics.fmean(p["net"] for p in fr)) if fr else "-"))
print("\nmean of unit differences %.2f; min %.1f; screen (no unit below -2): %s" % (statistics.fmean(mean_d), min(mean_d), "PASS" if min(mean_d) >= -2 else "FAIL"))
g = {k: v for k, v in out.items() if k == "ghost4"}
if g: print("Q1 ghosts pooled >= +1 with lower > 0: %s (%s)" % ("PASS" if out["ghost4"][0] >= 1 and out["ghost4"][1] > 0 else "FAIL", ci(out["ghost4"])))
print("\nfirings by number of players still in the hand (k = live others at the decision, from the row), all tables of this run")
rows_all = [p for r, p in rows(A, "sq", None) if p.get("fired")] + ([p for r, p in rows(SA, "sq", None) if p.get("fired")] if SA else [])
trig = [p for r, p in rows(A, "sq", None)] + ([p for r, p in rows(SA, "sq", None)] if SA else [])
print("| k in hand | triggers | firings | fire share | all-fold when fired | net per firing | outcome rel. to folding (net+bet) |\n|---|---|---|---|---|---|---|")
for k in range(2, 6):
    t = [p for p in trig if len(p.get("live", [])) == k]
    f = [p for p in rows_all if len(p.get("live", [])) == k]
    fo = [p for p in f if p.get("all_fold") is not None]
    print("| %d | %d | %d | %.3f | %s | %s | %s |" % (k, len(t), len(f), len(f) / len(t) if t else float("nan"), "%.3f" % statistics.fmean(p["all_fold"] for p in fo) if fo else "-",
          f1(statistics.fmean(p["net"] for p in f)) if f else "-", f1(statistics.fmean(p["net"] + p["bet"] for p in f)) if f else "-"))
