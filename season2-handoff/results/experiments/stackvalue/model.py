"""State-value model V(state) and the quantities of tasks B and C. Offline, stored records only.
  cd season2-handoff && nice -n 19 .venv/bin/python results/experiments/stackvalue/model.py --build ev8b --boots 200 [--fields rival,ghost,...] [--cluster seed]
Writes bc_<build>.json (+ cv_<build>.json).  One process.

State at the start of hand h (hero alive): r = 400-h hands remaining, s = hero stack (BB), n = players alive, L = hero stack >= every other stack.
W(state) = E[hero final stack, BB] (gradient boosting, monotone increasing in s, fitted on every 3rd hand of every match); V = W - s (expected remaining earnings).
Counterfactual after-states are scored with the same model; a bust is W = 0. Break-even equity p* solves p*W(win)+(1-p)*W(lose) = W(fold); chip break-even 0.5.
Bootstrap: matches (or --cluster seed groups) resampled with replacement, model refitted each time, quantities recomputed on the resample.
"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
import common as C
BB, STEP, TOT = 100.0, 3, 400
BANDS = [("1-50", 0, 49), ("51-150", 50, 149), ("151-400", 150, 399)]
XS = (0.25, 0.5, 1.0)

def build_rows(M):
    """rows for hero states + counterfactual feature blocks"""
    R = []
    for mi, m in enumerate(M):
        ids = m["ids"]; fin = m["final"]["hero"] / BB
        for h in range(0, m["H"], STEP):
            s = m["st"]["hero"][h]
            if s <= 0: continue
            oth = sorted(m["st"][b][h] for b in ids if b != "hero" and m["st"][b][h] > 0)
            n = 1 + len(oth)
            R.append((mi, h, s / BB, n, oth, fin))
    return R

def features(R):
    mi = np.array([x[0] for x in R]); h = np.array([x[1] for x in R]); s = np.array([x[2] for x in R]); n = np.array([x[3] for x in R]); W = np.array([x[5] for x in R])
    omax = np.array([x[4][-1] / BB for x in R])
    L = (s >= omax).astype(float); r = TOT - h
    base = np.c_[r, s, n, L]
    blocks = {"base": base, "ko": np.c_[r, s, n - 1, L]}
    elig = n >= 3                                       # hypothetical opponent must map to a real other player and the match must go on after a knockout
    for x in XS:
        Lw = np.zeros(len(R)); Ll = np.zeros(len(R))
        for i, row in enumerate(R):
            oth = [o / BB for o in row[4]]; o = x * s[i]
            j = min(range(len(oth)), key=lambda q: abs(oth[q] - o)); rest = oth[:j] + oth[j + 1:]
            mx = max(rest) if rest else 0.0
            Lw[i] = float(s[i] + o >= mx); Ll[i] = float(s[i] - o >= max(mx, 2 * o))
        blocks["win%g" % x] = np.c_[r, s * (1 + x), n - 1, Lw]
        blocks["lose%g" % x] = np.c_[r, s * (1 - x), n, Ll]
    return dict(mi=mi, h=h, s=s, n=n, W=W, L=L, elig=elig, blocks=blocks, base=base)

def fit(X, y, w=None):
    g = HistGradientBoostingRegressor(max_iter=120, learning_rate=0.08, max_depth=4, min_samples_leaf=150, l2_regularization=1.0,
                                      monotonic_cst=[0, 1, 0, 0], random_state=0)
    g.fit(X, y, sample_weight=w); return g

def quantities(g, F, w, sel=None):
    """weighted summaries per band. w: row weights (0 drops row)."""
    pb = {k: np.maximum(g.predict(v), 0.0) for k, v in F["blocks"].items()}
    out = {}
    s = F["s"]; el = F["elig"]
    full = (s >= 75) & (s <= 130)
    for name, lo, hi in BANDS + [("all", 0, 399)]:
        inb = (F["h"] >= lo) & (F["h"] <= hi) & (w > 0)
        d = {}
        def wm(v, m): ww = w[m]; return float((ww * v[m]).sum() / ww.sum()) if ww.sum() > 0 else float("nan")
        m = inb & (F["n"] >= 3)
        d["ko"] = wm(pb["ko"] - pb["base"], m) if m.any() else float("nan")
        d["frac_n3"] = float(w[inb & (F["n"] >= 3)].sum() / max(w[inb].sum(), 1e-9))
        d["V"] = wm(pb["base"] - s, inb)
        for lab, mm in (("", inb & el), ("_full", inb & el & full)):
            if not mm.any():
                for x in XS: d["be_cover%g%s" % (x, lab)] = float("nan")
                d["be_allin%s" % lab] = float("nan"); continue
            Wb = pb["base"][mm]; ww = w[mm]
            for x in (0.25, 0.5):
                num = (ww * (Wb - pb["lose%g" % x][mm])).sum(); den = (ww * (pb["win%g" % x][mm] - pb["lose%g" % x][mm])).sum()
                d["be_cover%g%s" % (x, lab)] = float(num / den)
            d["be_allin%s" % lab] = float((ww * Wb).sum() / (ww * pb["win1"][mm]).sum())      # lose = bust = 0
            d["be_cover1%s" % lab] = d["be_allin%s" % lab]
        d["n_states"] = int((F["h"][inb] >= 0).sum())
        out[name] = d
    return out

def cv_eval(F, M, seeds):
    """5-fold CV grouped by deck seed: RMSE of W for chip model, constant-rate model, binned averages, GBM; plus calibration of V by predicted decile."""
    ms = np.array([seeds[i] for i in F["mi"]]); us = np.unique(ms); rng = np.random.default_rng(1); rng.shuffle(us)
    fold = {u: k % 5 for k, u in enumerate(us)}; fo = np.array([fold[u] for u in ms])
    X, y, s, h = F["base"], F["W"], F["s"], F["h"]
    pred = {k: np.zeros(len(y)) for k in ("chips", "const_rate", "binned", "gbm")}
    for k in range(5):
        tr, te = fo != k, fo == k
        pred["chips"][te] = s[te]
        rb = h // 50; rate = {b: float((y[tr & (rb == b)] - s[tr & (rb == b)]).mean()) if (tr & (rb == b)).any() else 0.0 for b in np.unique(rb)}
        pred["const_rate"][te] = s[te] + np.array([rate.get(b, 0.0) for b in rb[te]])
        sb = np.digitize(s, [10, 25, 50, 75, 100, 130, 170, 230, 330]); nb = np.digitize(F["n"], [3, 5]); key = rb * 1000 + sb * 10 + nb
        cell = {}
        for kk in np.unique(key[tr]):
            mk = tr & (key == kk)
            if mk.sum() >= 30: cell[kk] = y[mk].mean()
        sbm = {b: y[tr & (sb == b)].mean() for b in np.unique(sb[tr])}
        pred["binned"][te] = [cell.get(kk, sbm.get(b, y[tr].mean())) for kk, b in zip(key[te], sb[te])]
        g = fit(X[tr], y[tr]); pred["gbm"][te] = np.maximum(g.predict(X[te]), 0)
    res = {}
    for k, p in pred.items():
        e = p - y; res[k] = dict(rmse=float(np.sqrt((e ** 2).mean())), mae=float(np.abs(e).mean()))
    v, vp = y - s, pred["gbm"] - s
    res["r2_V_gbm"] = float(1 - ((v - vp) ** 2).sum() / ((v - v.mean()) ** 2).sum())
    res["r2_V_binned"] = float(1 - ((v - (pred["binned"] - s)) ** 2).sum() / ((v - v.mean()) ** 2).sum())
    res["r2_V_const_rate"] = float(1 - ((v - (pred["const_rate"] - s)) ** 2).sum() / ((v - v.mean()) ** 2).sum())
    q = np.quantile(vp, np.linspace(0, 1, 11)); idx = np.clip(np.digitize(vp, q[1:-1]), 0, 9)
    res["calibration_decile"] = [[float(vp[idx == d].mean()), float(v[idx == d].mean())] for d in range(10)]
    res["n_states"] = int(len(y)); res["n_matches"] = len(M)
    return res

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--build", default="ev8b"); ap.add_argument("--boots", type=int, default=200)
    ap.add_argument("--fields", default=",".join(C.FIELDS)); ap.add_argument("--cluster", default="match"); ap.add_argument("--tag", default="")
    a = ap.parse_args(); allres = {}
    for field in a.fields.split(","):
        t0 = time.time(); M, _ = C.load(field, a.build); R = build_rows(M); F = features(R)
        seeds = [m["seed"] for m in M]
        cv = cv_eval(F, M, seeds)
        g = fit(F["base"], F["W"]); pt = quantities(g, F, np.ones(len(F["W"])))
        rng = np.random.default_rng(7); nm = len(M)
        if a.cluster == "seed":
            us = sorted(set(seeds)); gi = {u: [i for i, s_ in enumerate(seeds) if s_ == u] for u in us}
        reps = []
        for b in range(a.boots):
            if a.cluster == "seed":
                cnt = np.zeros(nm)
                for u in rng.integers(0, len(us), len(us)):
                    for i in gi[us[u]]: cnt[i] += 1
            else:
                cnt = np.bincount(rng.integers(0, nm, nm), minlength=nm).astype(float)
            w = cnt[F["mi"]]; keep = w > 0
            gb = fit(F["base"][keep], F["W"][keep], w[keep])
            reps.append(quantities(gb, F, w))
        res = {}
        for band in pt:
            res[band] = {}
            for k, v in pt[band].items():
                bs = np.array([r_[band][k] for r_ in reps], float)
                lo, hi = (np.nanpercentile(bs, [2.5, 97.5]) if a.boots and np.isfinite(bs).any() else (None, None))
                res[band][k] = [v, None if lo is None else float(lo), None if hi is None else float(hi)]
        allres[field] = dict(n_matches=nm, cv=cv, q=res)
        print(field, nm, "cv rmse", {k: round(cv[k]["rmse"], 1) for k in ("chips", "const_rate", "binned", "gbm")}, "R2V", round(cv["r2_V_gbm"], 3), "%.0fs" % (time.time() - t0), flush=True)
        json.dump(allres, open(HERE / ("bc_%s%s.json" % (a.build, a.tag)), "w"), indent=1)
main()
