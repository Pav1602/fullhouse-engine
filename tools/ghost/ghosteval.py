"""Evaluation core for the ghost-range study (walk a tape, track ranges per source, collect snapshots and equity events)."""
import math, os, pickle, sys, time
import numpy as np
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from s9 import ghost as G                      # noqa: E402

RES = os.path.join(S2, "results", "ghost")
FKEY = {"C": "fC", "O": "fO", "L": "fL"}
TAPES = {}                                     # filled before the pool forks
EQ_SAMPLES = 64


class LazyCtx:
    """Strength contexts from the precomputed memmap (samples=24 boards of the tapes)."""
    def __init__(self):
        self.arr = np.load(os.path.join(RES, "strength_24.npy"), mmap_mode="r")
        self.idx = pickle.load(open(os.path.join(RES, "strength_24_index.pkl"), "rb"))
        self.cache = {}

    def get(self, key, default=None):
        ids, samples = key
        if samples != 24:
            return default
        c = self.cache.get(ids)
        if c is None:
            i = self.idx.get(ids)
            if i is None:
                return default
            c = G.Ctx(np.asarray(self.arr[i], dtype=float), ~G.blocked_mask(ids))
            if len(self.cache) > 48:
                self.cache.clear()
            self.cache[ids] = c
        return c


def install_ctx():
    G.CTX_CACHE = LazyCtx()


def walk(tape, srcs, params, eq=False):
    """-> snaps [(street, seen, type, {src: lp})], eqs [dict]"""
    snaps, eqs = [], []
    types = tape["types"]
    for h in tape["hands"]:
        hole, board = h["hole"], h["board"]
        allc = [c for cs in hole.values() for c in cs] + list(board)
        if len(set(allc)) != len(allc):
            continue
        ids_board = G._cards_ids(board)
        rng = {s: {b: G.Range(params=params) for b in hole} for s in srcs if s != "U"}
        seen_of = {st["bot"]: st["seen"] for st in h["steps"]}
        for st in h["steps"]:
            bot, sidx = st["bot"], st["street"]
            if sidx >= 1 and len(board) < sidx + 2:
                continue
            bs = board[:sidx + 2] if sidx >= 1 else []
            if eq and st["facing"] and st["bettor"] in hole and st["bettor"] != bot:
                bt = st["bettor"]
                true = G.exact_equity(hole[bot], hole[bt], bs)
                if true is not None:
                    row = {"street": sidx, "ratio": st["ratio"], "true": true, "seen": seen_of.get(bt, 0),
                           "type": types.get(bt, "real")}
                    for s in srcs:
                        w = np.ones(G.N_COMBO) if s == "U" else rng[s][bt].w
                        row[s] = G.equity_vs_range(hole[bot], bs, w, samples=EQ_SAMPLES)
                    if all(row[s] is not None for s in srcs):
                        eqs.append(row)
            if st["key"] is not None:
                for s in rng:
                    rng[s][bot].update(st["o"], st[FKEY[s]], st["kind"], board=bs, street=sidx, params=params)
            if st["last"]:
                d = {}
                for s in srcs:
                    if s == "U":
                        d[s] = -math.log(math.comb(52 - len(bs), 2))
                    else:
                        d[s] = rng[s][bot].logprob(hole[bot][0], hole[bot][1], bs)
                snaps.append((sidx, st["seen"], types.get(bot, "real"), d))
    return snaps, eqs


def _task(args):
    name, mid, srcs, pdict, eq = args
    p = G.Params(**pdict)
    snaps, eqs = walk(TAPES[name][mid], srcs, p, eq)
    return mid, snaps, eqs


def run(pool, name, mids, srcs, params, eq=False):
    pdict = dict(beta=params.beta, tau=params.tau, floor=params.floor, preflop=params.preflop, samples=params.samples)
    jobs = [(name, m, tuple(srcs), pdict, eq) for m in mids]
    out = {}
    for mid, snaps, eqs in pool.imap_unordered(_task, jobs, chunksize=1):
        out[mid] = (snaps, eqs)
    return out


def street_means(res, src="O"):
    """mean lp per street over all snapshots -> array(4)"""
    sums, cnt = np.zeros(4), np.zeros(4)
    for snaps, _ in res.values():
        for st, seen, ty, d in snaps:
            v = d[src]
            if np.isfinite(v):
                sums[st] += v
                cnt[st] += 1
    return sums / np.maximum(cnt, 1)


def boot_ratio(num, den, B=2000, seed=1):
    """cluster bootstrap over matches of sum(num)/sum(den); num, den arrays per match."""
    num, den = np.asarray(num, float), np.asarray(den, float)
    est = num.sum() / den.sum() if den.sum() > 0 else float("nan")
    rnd = np.random.default_rng(seed)
    n = len(num)
    if n == 0:
        return est, float("nan"), float("nan")
    ix = rnd.integers(0, n, size=(B, n))
    d = den[ix].sum(1)
    r = np.where(d > 0, num[ix].sum(1) / np.maximum(d, 1e-12), np.nan)
    return est, float(np.nanpercentile(r, 2.5)), float(np.nanpercentile(r, 97.5))
