#!/usr/bin/env python3
"""Fit opponent-model types v0 -> s9data/types_v0.json.  Uses only: real FIT matches, house DEVELOP agents
(neutral/tight/loose/aggressive at e0,e1; results/oppmodel/fit.jsonl), the five reference bots (ref.jsonl).
Never reads the real TEST matches.   Run: .venv/bin/python tools/oppmodel/fit_types.py
"""
import json, math, os, random, sys
from collections import defaultdict
import numpy as np
from scipy.special import gammaln
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *   # noqa

C_MIN, C_MAX, C_SINGLE, UNK_TOTAL, MIN_BOT_HANDS, SHRINK = 2.0, 300.0, 60.0, 4.0, 60, 5.0


def pop_mean(counts, nout, S):
    tot = np.zeros((S, KMAX))
    for n, _ in counts:
        tot += n
    m = np.zeros((S, KMAX))
    for s in range(S):
        K = nout[s]
        m[s, :K] = (tot[s, :K] + 0.5) / (tot[s, :K].sum() + 0.5 * K)
    return m


def moment_c(members, s, K, pbar, c_default):
    """Kleinman beta-binomial moment estimate of the total pseudo-count for key s over member count arrays."""
    mem = [(n[s, :K], n[s, :K].sum()) for n in members if n[s, :K].sum() >= 3]
    km = len(mem)
    if km < 3:
        return c_default
    N = sum(t for _, t in mem)
    n0 = (N - sum(t * t for _, t in mem) / N) / (km - 1)
    num = den = 0.0
    for k in range(K):
        w = pbar[k] * (1 - pbar[k])
        if w <= 0:
            continue
        msb = sum(t * (x[k] / t - pbar[k]) ** 2 for x, t in mem) / (km - 1)
        msw = sum(t * (x[k] / t) * (1 - x[k] / t) for x, t in mem) / max(N - km, 1)
        rho = (msb - msw) / (msb + (n0 - 1) * msw) if (msb + (n0 - 1) * msw) > 0 else 0
        num += w * rho
        den += w
    rho = num / den if den > 0 else 0
    if rho <= 1.0 / C_MAX:
        return C_MAX
    return float(min(C_MAX, max(C_MIN, (1 - rho) / rho)))


def fit_alpha(members, nout, pop, c_pop, c_default=None, shrink=SHRINK):
    S = len(nout)
    a = np.ones((S, KMAX))
    for s in range(S):
        K = nout[s]
        x = sum(n[s, :K] for n in members)
        m = (x + shrink * pop[s, :K]) / (x.sum() + shrink)
        c = moment_c(members, s, K, m, c_default if c_default is not None else c_pop[s])
        a[s, :K] = m * c
    return a


def dm_ll(n, a, nout):
    """sum over keys of log Dirichlet-multinomial(n[s] | a[s]) (aux rows excluded by caller via mask)."""
    out = 0.0
    for s, K in enumerate(nout):
        x = n[s, :K]
        N = x.sum()
        if N == 0:
            continue
        A = a[s, :K].sum()
        out += gammaln(A) - gammaln(A + N) + (gammaln(a[s, :K] + x) - gammaln(a[s, :K])).sum()
    return out


def seq_ll_vec(n_train, n_held, alphas, nout, use):
    """per-type log-lik of held counts given train counts (posterior-predictive), over `use` keys."""
    ll = np.zeros(len(alphas))
    for t, a in enumerate(alphas):
        tot = 0.0
        for s in use:
            K = nout[s]
            x, h = n_train[s, :K], n_held[s, :K]
            N = h.sum()
            if N == 0:
                continue
            b = a[s, :K] + x
            A = b.sum()
            tot += gammaln(A) - gammaln(A + N) + (gammaln(b + h) - gammaln(b)).sum()
        ll[t] = tot
    return ll


def feats(n, nout, pop, use):
    v = []
    for s in use:
        K = nout[s]
        x = n[s, :K]
        v.extend((x + 10 * pop[s, :K]) / (x.sum() + 10) * math.sqrt(1.0 / K))
    return np.array(v)


def cluster(bots, counts, k, nout, pop, c_pop, use, seed, iters=15):
    """hard-EM mixture of Dirichlet-multinomials over bots. returns (assign, alphas, priors, loglik)."""
    rnd = np.random.RandomState(seed)
    B = len(bots)
    X = np.array([feats(counts[b][0], nout, pop, use) for b in bots])
    # k-means++ init
    cent = [X[rnd.randint(B)]]
    for _ in range(1, k):
        d = np.min([((X - c) ** 2).sum(1) for c in cent], 0)
        cent.append(X[rnd.choice(B, p=d / d.sum())] if d.sum() > 0 else X[rnd.randint(B)])
    assign = np.argmin([((X - c) ** 2).sum(1) for c in cent], 0)
    for it in range(iters):
        alphas, pri = [], []
        for t in range(k):
            mem = [counts[bots[i]][0] for i in range(B) if assign[i] == t]
            if not mem:
                i = rnd.randint(B)
                mem = [counts[bots[i]][0]]
            alphas.append(fit_alpha(mem, nout, pop, c_pop))
            pri.append(max(len(mem), 1))
        pri = np.array(pri, float) / sum(pri)
        L = np.array([[math.log(pri[t]) + seq_ll_vec(np.zeros_like(counts[b][0]), counts[b][0], [alphas[t]], nout, use)[0]
                       for t in range(k)] for b in bots])
        new = L.argmax(1)
        if (new == assign).all():
            break
        assign = new
    ll = float(np.logaddexp.reduce(L, 1).sum())
    return assign, alphas, pri, ll


def main(fit_override=None, kfixed=None, out=None):
    real = load_real()
    fit, test = split_real(real)
    if fit_override is not None:
        fit = fit_override
    ref = load_jsonl("ref")
    hfit = load_jsonl("fit")
    keys, nout_d, cnt = key_universe([fit, hfit, ref], min_total=20)
    kidx = {k: i for i, k in enumerate(keys)}
    nout = [nout_d[k] for k in keys]
    S = len(keys)
    aux = [k for k in keys if is_aux(k)]
    use = [i for i, k in enumerate(keys) if not is_aux(k)]
    print("keys", S, "aux", len(aux), "real FIT matches", len(fit), "TEST", len(test))
    # ---- real FIT counts
    rc = count_bots(fit, kidx, nout)
    bots_all = sorted(rc)
    pop = pop_mean([(rc[b][0], 0) for b in bots_all], nout, S)
    c_pop = np.array([moment_c([rc[b][0] for b in bots_all], s, nout[s], pop[s, :nout[s]], 20.0) for s in range(S)])
    # ---- choose number of clusters: 4-fold CV over FIT matches, posterior-predictive held-out log-lik
    mids = [m["match_id"] for m in fit]
    rnd = random.Random(5)
    rnd.shuffle(mids)
    folds = [set(mids[i::4]) for i in range(4)]
    cv = {}
    for k in ([kfixed] if kfixed else range(1, 11)):
        if kfixed:
            cv[k] = 0.0
            break
        tot = 0.0
        for f in folds:
            tr = [m for m in fit if m["match_id"] not in f]
            he = [m for m in fit if m["match_id"] in f]
            ctr, che = count_bots(tr, kidx, nout), count_bots(he, kidx, nout)
            pm = pop_mean([(ctr[b][0], 0) for b in ctr], nout, S)
            cp = np.array([moment_c([ctr[b][0] for b in ctr], s, nout[s], pm[s, :nout[s]], 20.0) for s in range(S)])
            cb = [b for b in sorted(ctr) if ctr[b][1] >= MIN_BOT_HANDS]
            best = None
            for seed in range(3):
                r = cluster(cb, ctr, k, nout, pm, cp, use, seed)
                if best is None or r[3] > best[3]:
                    best = r
            _, al, pri, _ = best
            unk = np.ones((S, KMAX))
            for s in range(S):
                unk[s, :nout[s]] = pm[s, :nout[s]] * UNK_TOTAL
            al2 = al + [unk]
            lp = np.log(np.append(pri * 0.9, 0.1))
            for b in che:
                z = ctr.get(b, [np.zeros((S, KMAX)), 0])[0]
                w = lp + seq_ll_vec(np.zeros((S, KMAX)), z, al2, nout, use)
                w = np.exp(w - w.max()); w /= w.sum()
                ll = seq_ll_vec(z, che[b][0], al2, nout, use)
                tot += float(np.log((w * np.exp(ll - ll.max())).sum()) + ll.max())
        cv[k] = tot
        print("k=%d heldout loglik %.1f" % (k, tot), flush=True)
    kbest = max(cv, key=cv.get)
    print("chosen k =", kbest)
    # ---- final real clusters on all FIT
    cb = [b for b in bots_all if rc[b][1] >= MIN_BOT_HANDS]
    best = None
    for seed in range(5):
        r = cluster(cb, rc, kbest, nout, pop, c_pop, use, seed)
        if best is None or r[3] > best[3]:
            best = r
    assign, al_real, pri_real, _ = best
    types = []
    for t in range(kbest):
        mem = [cb[i] for i in range(len(cb)) if assign[i] == t]
        types.append({"name": "real_c%d" % t, "kind": "real_cluster", "members": mem,
                      "prior": 0.6 * float(pri_real[t]), "alpha": {k: al_real[t][i, :nout[i]].tolist() for i, k in enumerate(keys)}})
    # ---- house archetypes (DEVELOP agents only), counts from house fit tables
    hc = count_bots(hfit, kidx, nout)
    arch = defaultdict(list)
    for b in hc:
        p = b.split("-")
        if len(p) >= 3 and p[1] in ("neutral", "tight", "loose", "aggressive") and p[2] in ("e0", "e1"):
            arch[p[1]].append(b)
    for a in sorted(arch):
        al = fit_alpha([hc[b][0] for b in arch[a]], nout, pop, c_pop)
        types.append({"name": "house_" + a, "kind": "house", "members": arch[a], "prior": 0.15 / len(arch),
                      "alpha": {k: al[i, :nout[i]].tolist() for i, k in enumerate(keys)}})
    # ---- reference bots (singletons, fixed concentration)
    refs = ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]
    ch = count_bots(ref, kidx, nout, only=set(refs))
    for r in refs:
        al = fit_alpha([ch[r][0]], nout, pop, c_pop, c_default=C_SINGLE)
        types.append({"name": "ref_" + r, "kind": "reference", "members": [r], "prior": 0.10 / len(refs),
                      "alpha": {k: al[i, :nout[i]].tolist() for i, k in enumerate(keys)}})
    types.append({"name": "unknown", "kind": "unknown", "members": [], "prior": 0.15,
                  "alpha": {k: (pop[i, :nout[i]] * UNK_TOTAL).tolist() for i, k in enumerate(keys)}})
    spec = {"version": "v0", "keys": keys, "nout": nout_d, "aux": aux, "types": types,
            "pop": {k: {"mean": pop[i, :nout[i]].tolist(), "c": float(c_pop[i])} for i, k in enumerate(keys)},
            "cv_heldout_loglik": cv, "chosen_k": kbest, "dial_selection_fit": fit_override is not None,
            "split": {"seed": SPLIT_SEED, "fit": [m["match_id"] for m in fit], "test": [m["match_id"] for m in test]},
            "obs_per_100_hands_real_fit": {k: round(cnt[k] * 100.0 / max(1, sum(len(m["hands"]) for m in fit)), 2) for k in keys}}
    os.makedirs(os.path.join(S2, "s9data"), exist_ok=True)
    json.dump(spec, open(out or os.path.join(S2, "s9data", "types_v0.json"), "w"), indent=1)
    print("types:", [(t["name"], len(t["members"])) for t in types])


if __name__ == "__main__":
    main()
