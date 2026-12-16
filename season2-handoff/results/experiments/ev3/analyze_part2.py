"""Part 2 analysis. From season2-handoff/:
  .venv/bin/python results/experiments/ev3/analyze_part2.py sel   BASE_ARMS NEW_ARM [NEW_ARM ...]   (arms comma lists are merged; seeds restricted to --seeds)
Unit differences = NEW minus BASE, BB/100, cluster = (table, seed), 95% bootstrap over clusters; units as in lib3.UNITS (pooled units are pooled over their tables and seeds).
Screen rule (results/experiments/ev3/part2_rule.txt): mirror_ev2g and crude_reraisers >= +5 (point), every other unit >= -2 (point); confirmation adds: lower end of the interval > 0 at the two."""
import argparse, json, statistics, sys
sys.path.insert(0, "results/experiments/ev3")
from lib3 import *
ap = argparse.ArgumentParser()
ap.add_argument("mode"); ap.add_argument("base"); ap.add_argument("new", nargs="+")
ap.add_argument("--seeds", default="21-30")
a = ap.parse_args()
lo, hi = [int(x) for x in a.seeds.split("-")]
B = load_multi(a.base.split(","))
assert B is not None, "base arm missing"
B = [r for r in B if lo <= r["spec"]["tag"]["seed"] <= hi]
summ = {}
for name in a.new:
    A = load_multi(name.split(","))
    if A is None:
        print(name, "not run"); continue
    A = [r for r in A if lo <= r["spec"]["tag"]["seed"] <= hi]
    assert check(A) + check(B) == 0
    row, flags = {}, []
    for u, T in UNITS.items():
        d = paired([r for r in A if r["spec"]["tag"]["table"] in T], [r for r in B if r["spec"]["tag"]["table"] in T], T)
        row[u] = d
        if u in ("mirror_ev2g", "crude_reraisers"):
            ok = d[0] >= 5 and (a.mode == "sel" or d[1] > 0)
        else:
            ok = d[0] >= -2
        flags.append(ok)
    summ[name] = {"units": row, "pass": all(flags), "mean_diff": statistics.fmean(v[0] for v in row.values())}
    print("\n### %s  (seeds %d-%d)  screen/bars %s, mean of unit differences %.2f" % (name, lo, hi, "PASS" if all(flags) else "FAIL", summ[name]["mean_diff"]))
    print("| unit | diff [95%] | bar | ok |\n|---|---|---|---|")
    for (u, d), ok in zip(row.items(), flags):
        bar = ">= +5%s" % (", lower > 0" if a.mode != "sel" else "") if u in ("mirror_ev2g", "crude_reraisers") else ">= -2"
        print("| %s | %s | %s | %s |" % (u, ci(d), bar, "yes" if ok else "NO"))
    print("\nrung three firings per 100 hero hands by hundred-hand band, and X's fold rate when it fired")
    print("| unit | 1-100 | 101-200 | 201-300 | 301-400 | firings | X folded | base fold/call at trigger |\n|---|---|---|---|---|---|---|---|")
    for u, T in UNITS.items():
        bands = [band_rate(A, "rr4", lo_, hi_, T) for lo_, hi_ in BAND]
        fl = [p for r, p in rows(A, "rr4", T) if p.get("fired") or p["our"] not in ("fold", "call", "check")]
        fl = [p for p in fl if p.get("x_resp") is not None]
        fr = statistics.fmean(p["x_resp"] == "fold" for p in fl) if fl else float("nan")
        trig = [p for r, p in rows(A, "rr4", T)]
        print("| %s | %s | %d | %.3f | trig %d: %s |" % (u, " | ".join("%.2f" % b[0] for b in bands), len(fl), fr, len(trig), json.dumps({b: sum(1 for p in trig if p["base"] == b) for b in ("fold", "call", "raise")})))
json.dump(summ, open("results/experiments/ev3/part2_%s_summary.json" % a.mode, "w"), indent=1, default=str)
