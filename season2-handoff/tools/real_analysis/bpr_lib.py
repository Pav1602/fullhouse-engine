"""Line tables (E), player rates (R), range weights, equity from W.  See docs/season2/notes/bigpot-ranges.md."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from bpr_common import *      # noqa
import bpr_eq

NB = 10
DEPTHS = 7
_BK = {}


def bk_of(board):
    k = tuple(board)
    v = _BK.get(k)
    if v is None:
        if len(_BK) > 400:
            _BK.clear()
        v = bpr_eq.buckets(board)
        _BK[k] = v
    return v


# ------------------------------------------------------------------------------ observations from showdowns
def build_obs(matches):
    """Every shown bettor (once per bet) and every shown caller, any pot size.  -> list of (keys_by_depth, bucket, role)."""
    obs = []
    for m in matches:
        for h in m["hands"]:
            rec, hole, board = h["rec"], h["hole"], h["board"]
            if not hole:
                continue
            acts = rec["actions"]
            seen_bet = set()
            for t, a in enumerate(acts):
                p = a["bot_id"]
                if a["action"] not in ("call", "all_in") or is_aggr(a) or a["to_call"] <= 0 or a["put_in"] <= 0:
                    continue
                st = a["street"]
                if st >= 1 and len(board) < st + 2:
                    continue
                bd = board[: st + 2 if st else 0]
                Lf = line_of(rec, t, None, "B")
                if Lf is None:
                    continue
                j = Lf["j"]
                o = acts[j]["bot_id"]
                if o == p:
                    continue
                if o in hole and (j not in seen_bet):
                    seen_bet.add(j)
                    Lb = line_of(rec, t, o, "B")
                    obs.append(([line_key(Lb, d) for d in range(DEPTHS)], int(bk_of(bd)[G.combo_index(*hole[o])]), "B"))
                if p in hole:
                    Lc = line_of(rec, t, p, "C")
                    obs.append(([line_key(Lc, d) for d in range(DEPTHS)], int(bk_of(bd)[G.combo_index(*hole[p])]), "C"))
    return obs


class Table:
    def __init__(self, obs, k=20.0, k0=5.0):
        self.k, self.k0 = k, k0
        self.c = [dict() for _ in range(DEPTHS)]
        for keys, b, _ in obs:
            for d in range(DEPTHS):
                self.c[d].setdefault(keys[d], np.zeros(NB))[b] += 1

    def predict(self, L, k=None):
        k = self.k if k is None else k
        keys = [line_key(L, d) for d in range(DEPTHS)]
        p = np.full(NB, 1.0 / NB)
        for d in range(DEPTHS - 1, -1, -1):
            c = self.c[d].get(keys[d])
            if c is None:
                continue
            kk = self.k0 if d == DEPTHS - 1 else k
            p = (c + kk * p) / (c.sum() + kk)
        return p

    def depth_n(self, L):
        """deepest depth with at least 1 observation, and n there"""
        keys = [line_key(L, d) for d in range(DEPTHS)]
        for d in range(DEPTHS):
            c = self.c[d].get(keys[d])
            if c is not None:
                return d, c.sum()
        return DEPTHS, 0


def weights_from_p(p, bk):
    ok = bk >= 0
    nb = np.bincount(bk[ok], minlength=NB).astype(float)
    w = np.zeros(len(bk))
    w[ok] = p[bk[ok]] / np.maximum(nb[bk[ok]], 1.0)
    return w


def adjust_p(p, rho):
    q = np.maximum(0.0, p / rho + (1.0 - 1.0 / rho) / NB)
    s = q.sum()
    return q / s if s > 0 else p


def eq_from(W, w):
    """W: hero equity per villain combo (nan where blocked); w: nonnegative weights."""
    ok = np.isfinite(W) & (w > 0)
    if not ok.any():
        return float("nan")
    return float((W[ok] * w[ok]).sum() / w[ok].sum())


def eq_uniform(W):
    ok = np.isfinite(W)
    return float(W[ok].mean())


# ------------------------------------------------------------------------------ player rates (what a bot can tally)
def tally_hand(cnt, rec):
    for a in rec["actions"]:
        s = a["street"]; c = cnt[a["bot_id"]]
        c[s, 1] += 1                       # decisions
        if is_aggr(a):
            c[s, 0] += 1                   # aggressive actions
        if a["to_call"] > 0:
            c[s, 3] += 1                   # decisions facing a bet
            if a["action"] in ("call", "all_in") and not is_aggr(a) and a["put_in"] > 0:
                c[s, 2] += 1               # calls


def field_rates(matches):
    tot = np.zeros((4, 4))
    for m in matches:
        cnt = defaultdict(lambda: np.zeros((4, 4)))
        for h in m["hands"]:
            tally_hand(cnt, h["rec"])
        for c in cnt.values():
            tot += c
    return tot[:, 0] / np.maximum(tot[:, 1], 1), tot[:, 2] / np.maximum(tot[:, 3], 1)


def snapshots(matches, need):
    """(mid, hn) in need -> {bot: counts (4x4) from earlier hands of the same match only}"""
    out = {}
    for m in matches:
        cnt = defaultdict(lambda: np.zeros((4, 4)))
        for h in m["hands"]:
            rec = h["rec"]
            key = (m["match_id"], rec["hand_num"])
            if key in need:
                out[key] = {b: cnt[b].copy() for b in rec["players"]}
            tally_hand(cnt, rec)
    return out


def rho(counts, street, role, fr, k):
    """player's rate of this kind of line relative to the field, shrunk toward the field with strength k (in decisions)."""
    if role == "B":
        x, n, r = counts[street, 0], counts[street, 1], fr[0][street]
    else:
        x, n, r = counts[street, 2], counts[street, 3], fr[1][street]
    r = max(r, 1e-3)
    return float(((x + k * r) / (n + k)) / r)
