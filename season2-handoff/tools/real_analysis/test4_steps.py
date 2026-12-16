"""Test 4: fold-versus-bet-size curves and evidence of a sharp cut-off.
Run: .venv/bin/python -I tools/real_analysis/test4_steps.py   -> t4_curves.csv

Curve = (bot, street class {pre = facing a raise, post = facing a bet}, size axis {pot, stack}).
x_pot = amount to call / pot the bot sees (0.25 = a third-pot bet, 0.333 = half pot, 0.5 = pot-size bet).
x_stack = amount to call / own stack (1 = call is all-in).
Adequate = n >= 40 decisions with >= 5 folds and >= 5 non-folds.
Step = best split t (each side >= max(8, 5% of n)), fold rate right of t above fold rate left of t; significance by
permutation of the fold labels (2000 shuffles) on the max log-likelihood-ratio over splits vs one constant rate.
Sharp = significant (BH q < 0.01) AND rate left <= 0.10 AND rate right >= 0.90 AND jump >= 0.6 (a near-deterministic cut-off).
Step-like = significant AND jump >= 0.4 (includes soft steps)."""
from __future__ import annotations

import csv
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.real_analysis import data as D, stats as S  # noqa: E402

MIN_HANDS = 300
NPERM = 2000
RNG = np.random.default_rng(20261215)


def xlogx(a, n):
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(a > 0, a * np.log(a / n), 0.0)
    return r


def split_scan(x_sorted, f, valid, minside):
    """f: (P, n) 0/1 matrix of outcome permutations (rows). Returns per row the max LLR over valid splits with a positive jump,
    plus argmax split index (position of last element on the left)."""
    P, n = f.shape
    cf = np.cumsum(f, axis=1)
    tot = cf[:, -1:]
    idx = np.arange(1, n)                     # left size = idx
    nl = idx.astype(float)
    nr = n - nl
    fl = cf[:, :-1]
    fr = tot - fl
    ll1 = xlogx(fl, nl) + xlogx(nl - fl, nl) + xlogx(fr, nr) + xlogx(nr - fr, nr)
    ll0 = xlogx(tot, n) + xlogx(n - tot, n)
    llr = 2 * (ll1 - ll0)
    ok = valid[:-1] & (nl >= minside) & (nr >= minside) & (fr / nr >= fl / nl)
    llr = np.where(ok, llr, -1.0)
    return llr.max(axis=1), llr.argmax(axis=1)


def analyse_curve(x, fold, order_key, nperm=None):
    nperm = nperm or NPERM
    n = len(x)
    o = np.lexsort((order_key, x))
    xs, fs = x[o], fold[o].astype(float)
    valid = np.concatenate([xs[1:] != xs[:-1], [False]])
    minside = max(8, int(0.05 * n))
    obs, arg = split_scan(xs, fs[None, :], valid, minside)
    if obs[0] < 0:
        return None
    k = int(arg[0]) + 1
    nl, nr = k, n - k
    pl, pr = fs[:k].mean(), fs[k:].mean()
    t = 0.5 * (xs[k - 1] + xs[k])
    perms = np.stack([RNG.permutation(fs) for _ in range(nperm)])
    null, _ = split_scan(xs, perms, valid, minside)
    p = (1 + (null >= obs[0] - 1e-9).sum()) / (nperm + 1)
    # logistic fit comparison (2 params) via a few Newton steps on standardized x
    z = (xs - xs.mean()) / (xs.std() + 1e-9)
    w = np.zeros(2)
    X = np.stack([np.ones(n), z], 1)
    for _ in range(30):
        mu = 1 / (1 + np.exp(-X @ w))
        g = X.T @ (fs - mu)
        H = (X * (mu * (1 - mu))[:, None]).T @ X + 1e-4 * np.eye(2)
        w = w + np.linalg.solve(H, g)
        w = np.clip(w, -30, 30)
    mu = np.clip(1 / (1 + np.exp(-X @ w)), 1e-9, 1 - 1e-9)
    ll_log = float((fs * np.log(mu) + (1 - fs) * np.log(1 - mu)).sum())
    ll_step = float(xlogx(np.array([fs[:k].sum()]), nl)[0] + xlogx(np.array([nl - fs[:k].sum()]), nl)[0] +
                    xlogx(np.array([fs[k:].sum()]), nr)[0] + xlogx(np.array([nr - fs[k:].sum()]), nr)[0])
    return dict(n=n, folds=int(fs.sum()), t=t, pl=pl, pr=pr, jump=pr - pl, llr=float(obs[0]), p=p,
                dll_step_vs_logistic=ll_step - ll_log, nl=nl, nr=nr)


def locate_n(x, fold, order, t_final):
    """Smallest n such that the max-accuracy threshold from the first n chronological decisions stays within tolerance of t_final."""
    o = np.argsort(order, kind="stable")
    xs, fs = x[o], fold[o]
    tol = max(0.03, 0.1 * t_final)
    ests = []
    for n in range(10, len(xs) + 1, 2):
        xx, ff = xs[:n], fs[:n]
        oo = np.argsort(xx)
        xx, ff = xx[oo], ff[oo]
        call = 1 - ff
        cum_call = np.concatenate([[0], np.cumsum(call)])
        cum_fold_after = ff.sum() - np.concatenate([[0], np.cumsum(ff)])
        acc = cum_call + cum_fold_after
        kmax = np.flatnonzero(acc == acc.max())
        k = int(kmax[len(kmax) // 2])
        lo = xx[k - 1] if k > 0 else 0.0
        hi = xx[k] if k < n else xx[-1]
        ests.append((n, 0.5 * (lo + hi)))
    good = [abs(e - t_final) <= tol for _, e in ests]
    for i in range(len(ests)):
        if all(good[i:]):
            return ests[i][0]
    return None


def bh(pvals):
    p = np.asarray(pvals)
    m = len(p)
    o = np.argsort(p)
    q = np.empty(m)
    prev = 1.0
    for rank, i in enumerate(o[::-1]):
        r = m - rank
        prev = min(prev, p[i] * m / r)
        q[i] = prev
    return q


def main():
    d = D.load()
    faced = S.load()["faced"]
    names = d["names"]
    bot_hands = D.bot_hand_counts(d["hands"])
    mord = {m: i for i, m in enumerate(sorted({h["match"] for h in d["hands"]}))}
    cur = defaultdict(list)
    for b, m, hn, street, xp, xs_, fold, opp in faced:
        if bot_hands[b] < MIN_HANDS:
            continue
        cls = "pre" if street == 0 else "post"
        cur[(b, cls)].append((xp, xs_, fold, mord[m] * 100000 + hn))
    rows = []
    for (b, cls), L in cur.items():
        A = np.array(L, float)
        for axis, col in (("pot", 0), ("stack", 1)):
            x, fold, key = A[:, col], A[:, 2], A[:, 3]
            n = len(x)
            nf = int(fold.sum())
            adequate = n >= 40 and nf >= 5 and n - nf >= 5
            r = dict(bot_id=b, name="|".join(str(z) for z in names.get(b, {}) if z), hands=bot_hands[b], cls=cls, axis=axis,
                     n=n, folds=nf, adequate=int(adequate), n_per_100_hands=round(100 * n / bot_hands[b], 1))
            if adequate:
                res = analyse_curve(x, fold, key)
                if res:
                    r.update({k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items() if k not in ("n", "folds")})
                    r["_x"], r["_f"], r["_key"] = x, fold, key
            rows.append(r)
    tested = [r for r in rows if "p" in r]
    q = bh([r["p"] for r in tested])
    for r, qq in zip(tested, q):
        r["q"] = round(float(qq), 4)
        sig = qq < 0.01
        r["step_like"] = int(sig and r["jump"] >= 0.4)
        r["sharp"] = int(sig and r["pl"] <= 0.10 and r["pr"] >= 0.90 and r["jump"] >= 0.6)
        r["n_locate"] = ""
        if r["sharp"]:
            nl_ = locate_n(r["_x"], r["_f"], r["_key"], r["t"])
            r["n_locate"] = nl_ if nl_ is not None else ""
    out = []
    for r in rows:
        r2 = {k: v for k, v in r.items() if not k.startswith("_")}
        out.append(r2)
    cols = ["bot_id", "name", "hands", "cls", "axis", "n", "folds", "adequate", "n_per_100_hands", "t", "pl", "pr", "jump", "llr", "p", "q",
            "dll_step_vs_logistic", "nl", "nr", "step_like", "sharp", "n_locate"]
    with open(os.path.join(D.AN, "t4_curves.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    bots_all = {r["bot_id"] for r in rows}
    print(f"bots with >= {MIN_HANDS} hands facing at least one bet/raise: {len(bots_all)}")
    for cls in ("pre", "post"):
        for axis in ("pot", "stack"):
            sub = [r for r in rows if r["cls"] == cls and r["axis"] == axis]
            ad = [r for r in sub if r["adequate"]]
            tt = [r for r in ad if "p" in r]
            sl = sum(r.get("step_like", 0) for r in tt)
            sp = sum(r.get("sharp", 0) for r in tt)
            sg = sum(1 for r in tt if r["q"] < 0.01)
            print(f"{cls:4s} {axis:5s}: curves {len(sub)}, adequate {len(ad)}, significant jump (q<.01) {sg}, step-like {sl} ({100*sl/max(len(ad),1):.0f}%), sharp {sp} ({100*sp/max(len(ad),1):.0f}%)")
    # per bot union over the two pot curves
    for axes in (("pot",), ("pot", "stack")):
        ad_b, sl_b, sp_b = set(), set(), set()
        for r in rows:
            if r["axis"] in axes and r["adequate"]:
                ad_b.add(r["bot_id"])
                if r.get("step_like"):
                    sl_b.add(r["bot_id"])
                if r.get("sharp"):
                    sp_b.add(r["bot_id"])
        print(f"per bot, axes {axes}: adequate bots {len(ad_b)}; step-like {len(sl_b)} ({100*len(sl_b)/len(ad_b):.0f}%); sharp {len(sp_b)} ({100*len(sp_b)/len(ad_b):.0f}%)")
    # where do steps sit
    sharp = [r for r in tested if r.get("sharp")]
    print("sharp curves:", len(sharp))
    for axis in ("pot", "stack"):
        ts = sorted(r["t"] for r in tested if r.get("step_like") and r["axis"] == axis)
        sh = sorted(r["t"] for r in sharp if r["axis"] == axis)
        print(f"  {axis}: step-like thresholds (n={len(ts)}) quantiles 10/50/90:", [round(float(np.quantile(ts, q_)), 3) for q_ in (.1, .5, .9)] if ts else None,
              "| sharp thresholds:", [round(t, 3) for t in sh][:30])
    loc = [r["n_locate"] for r in sharp if r["n_locate"] != ""]
    print("observations needed to locate a sharp step (stays within max(0.03, 10%) of final): n =", len(loc),
          "median", np.median(loc) if loc else None, "quartiles", np.quantile(loc, [.25, .75]).tolist() if loc else None, "max", max(loc) if loc else None)
    nb = [r["n_per_100_hands"] for r in sharp]
    print("faced-bet decisions per 100 hands for those bots: median", np.median(nb) if nb else None)
    for r in sorted(sharp, key=lambda r: -r["n"])[:12]:
        print("   ", r["name"][:16], r["cls"], r["axis"], "n", r["n"], "t", r["t"], "pl", r["pl"], "pr", r["pr"], "locate", r["n_locate"], "dLL vs logistic", r["dll_step_vs_logistic"])
    # how many observations are needed: first n chronological decisions of step-like pot curves
    sl = [r for r in tested if r.get("step_like") and r["axis"] == "pot"]
    print(f"detection by number of observations (step-like pot curves, n={len(sl)}; perm p<0.01 on the first n chronological decisions, 400 shuffles):")
    for nn in (20, 40, 80, 160, 320):
        elig = [r for r in sl if r["n"] >= nn]
        hit = 0
        for r in elig:
            o = np.argsort(r["_key"], kind="stable")[:nn]
            res = analyse_curve(r["_x"][o], r["_f"][o], r["_key"][o], nperm=400)
            if res and res["p"] < 0.01 and res["jump"] >= 0.4:
                hit += 1
        print(f"   n={nn}: {hit}/{len(elig)} detected ({100*hit/max(len(elig),1):.0f}%)")
    locs = []
    for r in sl:
        v = locate_n(r["_x"], r["_f"], r["_key"], r["t"])
        if v is not None:
            locs.append(v)
    print("   observations until the threshold estimate stays within max(0.03, 10%) of its final value (step-like pot curves): n =", len(locs), "median", float(np.median(locs)) if locs else None, "quartiles", np.quantile(locs, [.25, .75]).tolist() if locs else None)
    # sensitivity: step-like with a weaker bar q<0.05
    print("sensitivity: significant at q<.05 (adequate pot curves):", sum(1 for r in tested if r["axis"] == "pot" and r["q"] < 0.05), "of", sum(1 for r in tested if r["axis"] == "pot"))


if __name__ == "__main__":
    main()
