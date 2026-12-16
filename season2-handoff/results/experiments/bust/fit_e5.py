"""Generator of E5 (the postflop_pricing rule-A2 table, 480 cells) per fitting family, from results/experiments/postflop_pricing/dec/*.json.gz (seeds 301-306, hero ev3g, true equity vs the bettor's actual hand).
Cell = (street, bettor bet-frequency band (<.15,<.30,<.50,more), size band owed/pot-before (<.5,<.75,<1.3,more), hero strength decile (ghost percentile)); k=5; chain (st,fb,sb,pd)->(st,fb,pd)->(st,pd)->(pd)->root.
Outputs e5_<fam>.json {val (flat 3x4x4x10), n, pop (population bet rates of that family's opponents), rows}, and e5_pop_<fam>.json = pop rates measured on the OTHER family (what a match of <fam> uses)."""
import glob, gzip, json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
import e5 as E5
fams = {"ghost": [], "house": []}
for f in sorted(glob.glob(str(S2 / "results/experiments/postflop_pricing/dec/*.json.gz"))):
    d = json.load(gzip.open(f, "rt"))
    fam = d["tag"]["family"]
    if fam in fams: fams[fam].append(d)
K = E5.K
def table(rows):
    s = defaultdict(lambda: [0.0, 0])
    for c, y in rows:
        st, fb, sb, pd = c
        for key in ((st, fb, sb, pd), (st, fb, pd), (st, pd), (pd,), ("root",)):
            v = s[key]; v[0] += y; v[1] += 1
    root = s[("root",)][0] / s[("root",)][1]
    val = np.zeros((3, 4, 4, 10)); N = np.zeros((3, 4, 4, 10), int)
    for st in range(3):
        for fb in range(4):
            for sb in range(4):
                for pd in range(10):
                    p = root
                    for key in reversed([(st, fb, sb, pd), (st, fb, pd), (st, pd), (pd,)]):
                        v = s.get(key); n = v[1] if v else 0
                        p = ((v[0] if v else 0.0) + K * p) / (n + K)
                    val[st, fb, sb, pd] = p; N[st, fb, sb, pd] = s[(st, fb, sb, pd)][1] if (st, fb, sb, pd) in s else 0
    return val, N, root
pops = {}
for fam, ds in fams.items():
    P = defaultdict(lambda: [0, 0])
    for d in ds:
        for k, v in d["pop"].items(): P[k][0] += v[0]; P[k][1] += v[1]
    pops[fam] = {k: v[0] / v[1] for k, v in P.items() if v[1] > 0 and k.startswith("bet|")}
for fam, ds in fams.items():
    rows = []
    for d in ds:
        for r in d["A"]:
            if r.get("teq") is None: continue
            x, n = r["cnt"]; m = pops[fam].get("bet|%s|%s" % (r["role"], "flop" if r["street"] == "flop" else "late"), 0.3)
            f = (x + m * E5.C) / (n + E5.C)
            rows.append(([E5.STI[r["street"]], E5.band(f, E5.F_EDGES), E5.band(r["r"], E5.R_EDGES), min(9, int(r["pct"] * 10))], r["teq"]))
    val, N, root = table([(tuple(c), y) for c, y in rows])
    json.dump({"shape": [3, 4, 4, 10], "k": K, "val": [round(float(x), 5) for x in val.ravel()], "n": [int(x) for x in N.ravel()], "root": root, "pop": pops[fam], "rows": len(rows), "matches": len(ds)}, open(BUST / ("e5_%s.json" % fam), "w"))
    print(fam, "matches", len(ds), "rows", len(rows), "cells filled", int((N > 0).sum()), "of 480; root mean", round(root, 3))
for fam in fams: json.dump(pops["house" if fam == "ghost" else "ghost"], open(BUST / ("e5_pop_%s.json" % fam), "w"))
