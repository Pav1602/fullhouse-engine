#!/usr/bin/env python3
"""Choose kappa (pooling) and temper (likelihood tempering) on FIT only: types refit on 80% of FIT matches
(k fixed at the CV choice), replay the other 20%. Writes results/oppmodel/dials.json."""
import json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *   # noqa
import numpy as np
import fit_types, evaluate
real = load_real(); fit, test = split_real(real)
k = json.load(open(os.path.join(S2, "s9data", "types_v0.json")))["chosen_k"]
ids = sorted(m["match_id"] for m in fit); random.Random(77).shuffle(ids)
val = set(ids[:len(ids) // 5])
fa = [m for m in fit if m["match_id"] not in val]; fv = [m for m in fit if m["match_id"] in val]
out = os.path.join(RES, "types_fitA.json")
fit_types.main(fit_override=fa, kfixed=k, out=out)
spec = json.load(open(out))
res = {}
for temper in (1.0, 0.5, 0.25):
    for kappa in (0.0, 0.5, 1.0, 2.0):
        rows = evaluate.replay(fv, spec, kappa, temper)
        m = rows["seen"] <= 50
        lm, lm2 = -rows["lp_M"][m].mean(), -rows["lp_MT"][m].mean()
        res["t%.2f_k%.1f" % (temper, kappa)] = {"M_le50": float(lm), "MT_le50": float(lm2), "B2_le50": float(-rows["lp_B2"][m].mean()),
                                                "MT_all": float(-rows["lp_MT"].mean()), "B2_all": float(-rows["lp_B2"].mean())}
        print(temper, kappa, res["t%.2f_k%.1f" % (temper, kappa)], flush=True)
json.dump(res, open(os.path.join(RES, "dials.json"), "w"), indent=1)
