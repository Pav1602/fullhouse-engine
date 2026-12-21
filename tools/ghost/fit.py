#!/usr/bin/env python3
"""Fit preflop ordering, beta, tau (and test per-street beta) on FIT data only, using O frequencies.
.venv/bin/python tools/ghost/fit.py bench|real     -> results/ghost/fit_<which>.json"""
import itertools, json, multiprocessing as mp, os, pickle, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ghosteval as E
from ghosteval import G

BETAS = [0.0, 0.1, 0.2, 0.3, 0.45, 0.6, 0.8]
TAUS = [0.05, 0.1, 0.2, 0.35]


def obj(res_means):
    return float(np.mean(res_means))          # macro average over the four streets


if __name__ == "__main__":
    which = sys.argv[1]
    E.install_ctx()
    tapes = pickle.load(open(os.path.join(E.RES, "tapes_%s.pkl" % which), "rb"))
    E.TAPES[which] = tapes
    fit_ids = sorted(m for m, t in tapes.items() if t["split"] == "fit")
    log = {"which": which, "n_fit_matches": len(fit_ids)}
    t0 = time.time()
    pool = mp.get_context("fork").Pool(4)

    def ev(params, ids=None, src="O"):
        return E.street_means(E.run(pool, which, ids or fit_ids, [src], params), src)

    # 1) preflop ordering: street-0 mean lp over a small grid
    order = {}
    for pf in ("eq1", "eq3"):
        best = max(ev(G.Params(beta=b, tau=t, preflop=pf))[0] for b, t in [(0.1, 0.1), (0.2, 0.2), (0.3, 0.35)])
        order[pf] = best
        print("ordering", pf, "best street-0 mean lp %.4f" % best, "%.0fs" % (time.time() - t0), flush=True)
    pf = max(order, key=order.get)
    log["ordering_street0_lp"] = order
    log["ordering"] = pf
    # 2) beta x tau grid with the chosen ordering
    grid = {}
    for b, t in itertools.product(BETAS, TAUS):
        m = ev(G.Params(beta=b, tau=t, preflop=pf))
        grid["%g,%g" % (b, t)] = {"obj": obj(m), "by_street": m.tolist()}
        print("grid beta=%g tau=%g obj=%.4f streets=%s" % (b, t, obj(m), np.round(m, 3)), "%.0fs" % (time.time() - t0), flush=True)
    bk = max(grid, key=lambda k: grid[k]["obj"])
    beta, tau = [float(x) for x in bk.split(",")]
    log.update(grid=grid, beta=beta, tau=tau)
    # 3) per-street beta: 2-fold CV over FIT matches
    folds = [fit_ids[0::2], fit_ids[1::2]]
    cv = []
    for k in range(2):
        tr, te = folds[k], folds[1 - k]
        # global beta on train (tau fixed)
        gl = max(BETAS, key=lambda b: obj(ev(G.Params(beta=b, tau=tau, preflop=pf), tr)))
        bs = [gl] * 4
        for s in range(4):                                   # coordinate search, one sweep
            sc = {}
            for b in BETAS:
                trial = list(bs); trial[s] = b
                sc[b] = obj(ev(G.Params(beta=tuple(trial), tau=tau, preflop=pf), tr))
            bs[s] = max(sc, key=sc.get)
        mt_g = ev(G.Params(beta=gl, tau=tau, preflop=pf), te)
        mt_s = ev(G.Params(beta=tuple(bs), tau=tau, preflop=pf), te)
        cv.append({"global_beta": gl, "street_beta": bs, "heldout_obj_global": obj(mt_g), "heldout_obj_street": obj(mt_s),
                   "heldout_by_street_global": mt_g.tolist(), "heldout_by_street_street": mt_s.tolist()})
        print("cv fold", k, cv[-1], "%.0fs" % (time.time() - t0), flush=True)
    log["per_street_cv"] = cv
    # full-FIT per-street beta (for the record)
    bs = [beta] * 4
    for s in range(4):
        sc = {}
        for b in BETAS:
            trial = list(bs); trial[s] = b
            sc[b] = obj(ev(G.Params(beta=tuple(trial), tau=tau, preflop=pf)))
        bs[s] = max(sc, key=sc.get)
    log["street_beta_full_fit"] = bs
    log["street_beta_full_fit_obj"] = obj(ev(G.Params(beta=tuple(bs), tau=tau, preflop=pf)))
    json.dump(log, open(os.path.join(E.RES, "fit_%s.json" % which), "w"), indent=1)
    print("DONE", beta, tau, pf, "%.0fs" % (time.time() - t0))
