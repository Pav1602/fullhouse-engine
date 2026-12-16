"""Exact pricing on bench decisions (true equity, calls and folds).  .venv/bin/python tools/real_analysis/bpr_bench_price.py"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from bpr_common import *   # noqa
rows = json.load(open(os.path.join(OUT, "bpr_bench_rows.json")))
allr = [json.loads(l) for l in open(os.path.join(S2, "results/experiments/survival/decisions.jsonl"))]
allr = [r for r in allr if "kind" in r]
mt = [json.loads(l) for l in open(os.path.join(S2, "results/experiments/survival/matches.jsonl"))]
rng = np.random.default_rng(3)
out = {}
for arm in ("base", "ev2"):
    for grp in ("house", "ref"):
        hd = defaultdict(int)
        for m in mt:
            if m["arm"] == arm and m["grp"] == grp: hd[m["seed"]] += m["hands_dealt"]
        seeds = sorted(hd); H = sum(hd.values())
        na = sum(1 for r in allr if r["arm"] == arm and r["grp"] == grp)
        rs = [r for r in rows if r["arm"] == arm and r["grp"] == grp]
        print("\n%s %s: decisions in file %d (%.3f per 100 hands), priced %d (terminal, one opponent; %.3f per 100 hands), hands %d, seeds %d" % (arm, grp, na, 100*na/H, len(rs), 100*len(rs)/H, H, len(seeds)))
        si = {s: i for i, s in enumerate(seeds)}
        val = np.array([r["true"]*(r["pot"]+r["call"])-r["call"] for r in rs])
        isc = np.array([r["kind"] == "call" for r in rs]); tr = np.array([r["true"] for r in rs])
        sd = np.array([si[r["seed"]] for r in rs])
        def pol(k):
            if k == "actual": return isc
            if k == "oracle": return val > 0
            return np.array([r[k] > r["price"] if k in r else c for r, c in zip(rs, isc)])
        def bb(mask_call):  # BB per 100 hands, bootstrap over seeds
            g = np.where(mask_call, val, 0.0)
            n = np.bincount(sd, weights=g, minlength=len(seeds)); h = np.array([hd[s] for s in seeds], float)
            ix = rng.integers(0, len(seeds), (2000, len(seeds)))
            f = lambda a, b: a.sum()/b.sum()*100/BB
            return f(n, h), n, h, ix
        base_c = pol("actual"); _, nb, h, ix = bb(base_c)
        for k in ("actual", "F", "E", "R", "B", "oracle"):
            if k == "F": print("  F: not priced (needs bench frequencies; no tape exists for these matches)"); continue
            if k == "B" and not any("B" in r for r in rs): continue
            c = pol(k); v, n, _, _ = bb(c)
            d = (n - nb); est = d.sum()/h.sum()*100/BB
            bs = d[ix].sum(1)/h[ix].sum(1)*100/BB
            rem = isc & ~c; add = ~isc & c
            print("  %-6s value %7.2f BB/100  minus actual %6.2f [%6.2f, %6.2f]  removes %3d (mean true p %s)  adds %3d (mean true p %s)" % (k, v, est, np.percentile(bs, 2.5), np.percentile(bs, 97.5), rem.sum(), "%.2f" % tr[rem].mean() if rem.any() else "-", add.sum(), "%.2f" % tr[add].mean() if add.any() else "-"))
