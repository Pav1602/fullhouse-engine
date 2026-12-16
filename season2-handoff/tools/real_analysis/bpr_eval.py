"""Fit k_E, k_R on FIT (2-fold cross-fit), then score U, F, E, R, B on TEST big-pot call events.
  .venv/bin/python tools/real_analysis/bpr_eval.py            -> results/real_analysis/bpr_results.json + printed tables"""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpr_lib as L
from bpr_lib import *       # noqa
import ghosteval as GE

K_E = [2, 5, 10, 20, 50, 100, 300]
K_R = [10, 30, 100, 300, 1000, 1e9]      # 1e9 = no adjustment
BOOT = 2000


def load_eq(split):
    return {d["key"]: d for d in pickle.load(open(os.path.join(OUT, "bpr_eq_%s.pkl" % split), "rb"))}


def est_rows(events, eqd, table, fr, snaps, kE, kR, Fd=None, only_keys=None):
    """-> list of rows (dict) for forward ('f') and reverse ('r') events"""
    rows = []
    for e in events:
        key = (e["mid"], e["hn"], e["t"])
        d = eqd.get(key)
        if d is None:
            continue
        bk = d["bk"].astype(int)
        sn = snaps[(e["mid"], e["hn"])]
        for side in ("f", "r"):
            if side == "f":
                W, true, Lx, who, role, op = d["Wf"].astype(float), d["tf"], e["Lf"], e["o"], "B", e["p"]
            else:
                W, true, Lx, who, role, op = d["Wr"].astype(float), d["tr"], e["Lr"], e["p"], "C", e["o"]
            p = table.predict(Lx, kE)
            r = dict(side=side, key=key, mid=e["mid"], st=e["st"], nlive=e["nlive"], true=true, p_hero=e["p"] if side == "f" else e["o"],
                     U=eq_uniform(W), E=eq_from(W, weights_from_p(p, bk)), big=e["big"])
            rh = rho(sn[who], e["st"], role, fr, kR)
            r["R"] = eq_from(W, weights_from_p(adjust_p(p, rh), bk))
            r["rho"] = rh
            if Fd is not None:
                fd = Fd.get(key)
                if fd is not None:
                    r["F"] = eq_from(W, fd[("fwd_C" if side == "f" else "rev_C")].astype(float))
                    r["FO"] = eq_from(W, fd[("fwd_O" if side == "f" else "rev_O")].astype(float))
            r["pot"] = e["pot_before"] - (e["tocall"] - e["call"]); r["call"] = e["call"]
            r["Lf_depth"], r["Lf_n"] = table.depth_n(Lx)
            r["allin"] = Lx["allin"]; r["size"] = Lx["size"]
            rows.append(r)
    return rows


def mae(rows, k, mask=None):
    v = [abs(r[k] - r["true"]) for r in rows if (mask is None or mask(r)) and np.isfinite(r.get(k, np.nan))]
    return float(np.mean(v)) if v else float("nan")


def cv_fit():
    ms = load_split(); GE.install_ctx()
    fit = sorted([m for m in ms if m["split"] == "fit"], key=lambda m: m["match_id"])
    fr = field_rates(fit)
    ev = [e for e in build_events(ms) if e["split"] == "fit" and e["big"]]
    eqd = load_eq("fit")
    snaps = snapshots(fit, {(e["mid"], e["hn"]) for e in ev})
    folds = [{m["match_id"] for i, m in enumerate(fit) if i % 2 == f} for f in (0, 1)]
    res = {}
    tabs = []
    for f in (0, 1):
        tr = [m for m in fit if m["match_id"] not in folds[f]]
        tabs.append(Table(build_obs(tr)))
    out_E = {}
    for kE in K_E:
        rows = []
        for f in (0, 1):
            evf = [e for e in ev if e["mid"] in folds[f]]
            rows += est_rows(evf, eqd, tabs[f], fr, snaps, kE, 1e9)
        out_E[kE] = mae(rows, "E")
    print("FIT cross-fit MAE of E by k_E:", out_E, "  U:", mae(rows, "U"))
    kE = min(out_E, key=out_E.get)
    out_R = {}
    for kR in K_R:
        rows = []
        for f in (0, 1):
            evf = [e for e in ev if e["mid"] in folds[f]]
            rows += est_rows(evf, eqd, tabs[f], fr, snaps, kE, kR)
        out_R[kR] = mae(rows, "R")
    print("FIT cross-fit MAE of R by k_R (k_E=%s):" % kE, out_R)
    kR = min(out_R, key=out_R.get)
    return kE, kR, out_E, out_R, fr


if __name__ == "__main__":
    kE, kR, out_E, out_R, fr = cv_fit()
    json.dump(dict(kE=kE, kR=kR, cvE={str(k): v for k, v in out_E.items()}, cvR={str(k): v for k, v in out_R.items()},
                   field_agg=list(fr[0]), field_call=list(fr[1])), open(os.path.join(OUT, "bpr_fit.json"), "w"), indent=1)
