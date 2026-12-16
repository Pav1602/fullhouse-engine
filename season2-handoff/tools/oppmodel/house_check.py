#!/usr/bin/env python3
"""House check: tables of agents NOT used for fitting (results/oppmodel/val.jsonl). Reports when M beats B2 and pooling gain."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *   # noqa
import numpy as np
import evaluate
spec = json.load(open(os.path.join(S2, "s9data", "types_v0.json")))
val = load_jsonl("val")
out = {}
for name, sel in (("one_type", [m for m in val if m["match_id"].startswith("valone")]), ("mixed", [m for m in val if m["match_id"].startswith("valmix")])):
    for kappa in (0.0, 0.5, 1.0, 2.0):
        rows = evaluate.replay(sel, spec, kappa, 1.0)
        nm = len(sel)
        seen = rows["seen"]
        res = {}
        edges = [0, 10, 25, 50, 100, 200, 400]
        for lo, hi in zip(edges[:-1], edges[1:]):
            mk = (seen >= lo) & (seen < hi)
            res["%d-%d" % (lo, hi)] = {"B2_minus_M": evaluate.boot_diff(rows, mk, "B2", "M", nm), "M_minus_MT": evaluate.boot_diff(rows, mk, "M", "MT", nm),
                                       "B2": evaluate.boot_loss(rows, mk, "B2", nm), "M": evaluate.boot_loss(rows, mk, "M", nm), "MT": evaluate.boot_loss(rows, mk, "MT", nm)}
        # cumulative: first n such that mean (B2-M) over rows with seen<n is > 0
        cum = {}
        for n in (5, 10, 15, 20, 30, 40, 50, 75, 100):
            mk = seen < n
            cum[n] = evaluate.boot_diff(rows, mk, "B2", "M", nm)
        # per-seat view: rows with seen<=n restricted to the first n hands of each seat
        out["%s|kappa=%.1f" % (name, kappa)] = {"windows": res, "cumulative_B2_minus_M": cum, "n_matches": nm}
        f = lambda x: "n/a" if x is None else "%.4f[%.4f,%.4f]" % (x[0], x[1], x[2])
        print(name, "kappa", kappa, "| B2-M by window:", {w: f(v["B2_minus_M"]) for w, v in res.items()})
        print("   M-MT by window:", {w: f(v["M_minus_MT"]) for w, v in res.items()})
        print("   cumulative B2-M (first n hands of a seat):", {n: f(v) for n, v in cum.items()})
json.dump(out, open(os.path.join(RES, "eval_house.json"), "w"), indent=1)
