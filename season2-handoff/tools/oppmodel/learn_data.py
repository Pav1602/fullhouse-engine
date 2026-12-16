#!/usr/bin/env python3
"""Inputs for the pay-to-learn study (1 process, light). Writes results/experiments/learn_index/inputs.json:
cells (G, C, V_alt) with occurrence weights, Beta fit on real FIT bots, real TEST bot fold-to-re-raise, opportunities per opener per match.
Run from season2-handoff/:  .venv/bin/python tools/oppmodel/learn_data.py"""
import json, os, sys, math
from collections import defaultdict, Counter
import numpy as np
from scipy.optimize import minimize
from scipy.special import gammaln, betaln
S2 = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, S2); sys.path.insert(0, os.path.join(S2, "tools", "oppmodel"))
from s9.ev_tables import EV_TABLE, M_PRIOR, C_PRIOR
from structural_prior import load_cache, bot_table
import importlib.util   # ev11/common.py has the same module name as tools/oppmodel/common.py
_sp = importlib.util.spec_from_file_location("ev11_common", os.path.join(S2, "results", "experiments", "ev11", "common.py"))
ec = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(ec)
OUT = os.path.join(S2, "results", "experiments", "learn_index")


def mix(path):
    rows, hands = ec.rec_rows(path)
    cnt = Counter(); per_opener = Counter(); matches = set()
    for t, arm, seed, rot, r in rows:
        if arm != "A" or not ec.eligible(r) or r["base"] not in ("call", "fold"):
            continue
        cnt[(r["group"], r["pos"], r["base"])] += 1
        per_opener[(t, seed, rot, r["opener"])] += 1
    mt = set((t, seed, rot) for t, arm, seed, rot, r in rows if arm == "A")
    return cnt, per_opener, len(mt)


def cells_from(cnt):
    cells = []
    for (g, p, base), n in sorted(cnt.items()):
        _n, vf, vc, _w, _c, vcall = EV_TABLE[(g, p)]
        if base == "call" and vcall is None:
            continue
        valt = 0.0 if base == "fold" else vcall
        cells.append({"g": g, "pos": p, "base": base, "n": n, "Vf": vf, "Vc": vc, "Valt": valt})
    tot = sum(c["n"] for c in cells)
    for c in cells:
        c["w"] = c["n"] / tot; c["G"] = c["Vf"] - c["Valt"]; c["C"] = c["Valt"] - c["Vc"]
    return cells


def bb_ll(ab, n, k):
    a, b = np.exp(ab)
    return -np.sum(betaln(a + k, b + n - k) - betaln(a, b))   # binomial coefficient is constant


def fit_beta(n, k):
    r = minimize(bb_ll, [0.5, 0.0], args=(n, k), method="Nelder-Mead", options={"xatol": 1e-8, "fatol": 1e-10, "maxiter": 4000})
    a, b = np.exp(r.x)
    return float(a), float(b), float(-r.fun)


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {"M_PRIOR": M_PRIOR, "C_PRIOR": C_PRIOR}
    ch, po_h, nm_h = mix(ec.OUT / "rec_dev" / "matches.jsonl.gz")
    cr, po_r, nm_r = mix(ec.OUT / "rec_ref" / "matches.jsonl.gz")
    res["cells_house"] = cells_from(ch); res["cells_ref"] = cells_from(cr)
    # opportunities (eligible lone opens facing hero, base fold or call) per opener per match: house = 5 openers per match; reference table: openers that ever had one
    res["opp_house_per_match"] = sum(ch.values()) / nm_h
    res["opp_house_per_opener_per_match"] = sum(ch.values()) / nm_h / 5
    res["opp_house_openers_dist"] = np.percentile(list(po_h.values()), [10, 50, 90]).tolist()
    res["opp_ref_per_match"] = sum(cr.values()) / nm_r
    by_ref = defaultdict(list)
    for (t, s, r, o), n in po_r.items():
        by_ref[o.split("_")[0] if not o.startswith("nlhe6") else "house"].append(n)
    res["opp_ref_by_opener"] = {k: [len(v), float(np.mean(v)), float(np.max(v))] for k, v in by_ref.items()}
    res["n_matches"] = {"house": nm_h, "ref": nm_r}
    C = load_cache()
    for nm in ("real_fit", "real_test"):
        t = bot_table([nm], C)
        res[nm] = sorted([[b, int(sum(s.rr_n)), int(sum(s.rr_f))] for b, s in t.items() if sum(s.rr_n) > 0], key=lambda r: -r[1])
    fit = np.array(res["real_fit"], dtype=object)
    n = np.array([r[1] for r in res["real_fit"]], float); k = np.array([r[2] for r in res["real_fit"]], float)
    a, b, ll = fit_beta(n, k)
    res["beta_fit"] = {"a": a, "b": b, "mean": a / (a + b), "total": a + b, "sd": math.sqrt(a * b / ((a + b) ** 2 * (a + b + 1))), "loglik_const_part_dropped": ll, "bots": len(n), "obs": int(n.sum())}
    for nmin in (5, 10, 20):
        s = n >= nmin
        a2, b2, _ = fit_beta(n[s], k[s]); res["beta_fit_n>=%d" % nmin] = {"a": a2, "b": b2, "mean": a2 / (a2 + b2), "bots": int(s.sum())}
    # sanity: constant-p likelihood vs beta
    p0 = k.sum() / n.sum()
    res["const_p"] = p0
    json.dump(res, open(os.path.join(OUT, "inputs.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k not in ("cells_house", "cells_ref", "real_fit", "real_test")}, indent=1))
    for nm in ("cells_house", "cells_ref"):
        cs = res[nm]; print(nm, len(cs), "base-call weight", sum(c["w"] for c in cs if c["base"] == "call"), "G>0:", sum(c["w"] for c in cs if c["G"] > 0), "C<0:", sum(c["w"] for c in cs if c["C"] < 0))


if __name__ == "__main__":
    main()
