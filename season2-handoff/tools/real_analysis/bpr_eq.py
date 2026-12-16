"""Equity vectors for events: W[k] = hero's equity against each of the 1326 villain combos (NaN where blocked) on the
event's board, averaged over run-outs (all run-outs on turn/river, NSAMP random run-outs on flop/preflop, shared by all
combos so an estimator is a weighted mean of W).  true = hero vs the actual villain hand (exact post-flop, 20000 boards
preflop).  Also the board strength-percentile bucket (10 deciles, s9.ghost strength, eq3 preflop) of every combo.
  .venv/bin/python tools/real_analysis/bpr_eq.py [fit|test]   -> results/real_analysis/bpr_eq_<split>.pkl   (2 processes)"""
import os, sys, pickle, time, zlib, random, multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import eval7
from bpr_common import *      # noqa
import ghosteval as GE

NS = {1: 100, 0: 150}         # random run-outs on flop / preflop
PRE_TRUE = 20000
EC = G._EC
CM = G.CARD_MASK
ev7 = eval7.evaluate


def runs_for(board_ids, hero_ids, nsamp, rnd):
    rest = [c for c in range(52) if c not in board_ids and c not in hero_ids]
    need = 5 - len(board_ids)
    if need == 0:
        return [()]
    if need == 1:
        return [(c,) for c in rest]
    return [tuple(rnd.sample(rest, need)) for _ in range(nsamp)] if len(board_ids) < 3 or True else []


def wvec(hero, board, nsamp, seed):
    h = G._cards_ids(hero); b = G._cards_ids(board)
    rnd = random.Random(seed)
    need = 5 - len(b)
    rest = [c for c in range(52) if c not in b and c not in h]
    if need == 2:
        import itertools
        allp = list(itertools.combinations(rest, 2))
        runs = allp if len(allp) <= nsamp else rnd.sample(allp, nsamp)
    else:
        runs = runs_for(b, h, nsamp, rnd)
    num = np.zeros(G.N_COMBO); den = np.zeros(G.N_COMBO)
    base = [EC[c] for c in b]; hc = [EC[c] for c in h]
    blk0 = G.blocked_mask(h + b)
    for ro in runs:
        full = base + [EC[c] for c in ro]
        hr = ev7(full + hc)
        ok = ~(blk0 | G.blocked_mask(list(ro))) if ro else ~blk0
        idx = np.nonzero(ok)[0]
        r = np.fromiter((ev7(full + [EC[G.CI[k]], EC[G.CJ[k]]]) for k in idx), dtype=np.int64, count=len(idx))
        num[idx] += np.where(hr > r, 1.0, np.where(hr == r, 0.5, 0.0)); den[idx] += 1
    W = np.where(den > 0, num / np.maximum(den, 1), np.nan)
    return W.astype(np.float32)


def true_eq(hero, vill, board, seed):
    b = G._cards_ids(board)
    if len(b) >= 3:
        return G.exact_equity(hero, vill, board)
    h, v = G._cards_ids(hero), G._cards_ids(vill)
    rest = [c for c in range(52) if c not in h and c not in v]
    rnd = random.Random(seed)
    hc = [EC[c] for c in h]; vc = [EC[c] for c in v]
    tot = 0.0
    for _ in range(PRE_TRUE):
        ro = [EC[c] for c in rnd.sample(rest, 5)]
        a, bb = ev7(ro + hc), ev7(ro + vc)
        tot += 1.0 if a > bb else (0.5 if a == bb else 0.0)
    return tot / PRE_TRUE


def buckets(board):
    ctx = G.strength_ctx(board)
    s, valid = ctx.s, ctx.valid
    vs = np.sort(s[valid])
    pct = (np.searchsorted(vs, s, "left") + np.searchsorted(vs, s, "right")) / (2.0 * len(vs))
    bk = np.minimum((pct * 10).astype(int), 9).astype(np.int8)
    bk[~valid] = -1
    return bk


def one(e):
    seed = zlib.crc32(("%s|%d|%d" % (e["mid"], e["hn"], e["t"])).encode())
    st = e["st"]
    ns = NS.get(st, 0)
    d = {"key": (e["mid"], e["hn"], e["t"])}
    d["bk"] = buckets(e["board"])
    d["Wf"] = wvec(e["hole_p"], e["board"], ns, seed)       # P (caller) vs each combo of O (bettor)
    d["Wr"] = wvec(e["hole_o"], e["board"], ns, seed + 1)   # O vs each combo of P (caller)
    d["tf"] = true_eq(e["hole_p"], e["hole_o"], e["board"], seed + 2)
    d["tr"] = 1.0 - d["tf"] if st == 3 or len(e["board"]) >= 3 else None
    if d["tr"] is None:                                      # preflop sampled: use the same boards for both sides
        d["tr"] = 1.0 - d["tf"]
    return d


def init():
    GE.install_ctx()


def main(split):
    ms = load_split()
    ev = [e for e in build_events(ms) if e["split"] == split and e["big"]]
    t0 = time.time()
    out = []
    with mp.get_context("fork").Pool(2, initializer=init) as pool:
        for i, d in enumerate(pool.imap(one, ev, chunksize=8)):
            out.append(d)
            if i % 200 == 0:
                print(i, len(ev), "%.0fs" % (time.time() - t0), flush=True)
    pickle.dump(out, open(os.path.join(OUT, "bpr_eq_%s.pkl" % split), "wb"))
    print("done", len(out), "%.0fs" % (time.time() - t0))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "test")
