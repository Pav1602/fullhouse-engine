"""Exploration check of ev_steal=v2 (per-rank record) on ghost4 seeds 1-10 (NOT a bar seed): x_b_ghost minus x_base_ghost, and the steal firings by rank. From season2-handoff/."""
import sys, statistics, collections
sys.path.insert(0, "results/experiments/ev3")
from lib3 import *
A, B = load(sys.argv[1] if len(sys.argv) > 1 else "x_b_ghost"), load("x_base_ghost")
assert check(A) + check(B) == 0
T = UNITS["ghost4"]
print("diff", ci(paired(A, B, T)), "level", ci(level(B, T)), "->", ci(level(A, T)))
for lab, recs in (("ev2g", B), ("new", A)):
    fl = [p for r, p in rows(recs, "steal", T) if p["fired"]]
    by = collections.defaultdict(list)
    for p in fl: by[p["rank"]].append(p)
    print(lab, {k: (len(v), round(statistics.fmean(p["net"] for p in v), 1)) for k, v in sorted(by.items())})
