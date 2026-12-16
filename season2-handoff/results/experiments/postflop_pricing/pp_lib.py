"""Shared helpers: baseline loading, live-count reconstruction (same observation code as the build: s9/obs.py), top-share ranges and equities (s9/ghost.py)."""
import gzip, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
S2 = HERE.parents[2]
sys.path.insert(0, str(S2))
import eval7
from s9 import ghost as G
from s9.obs import from_engine_events, observe_hand

FGRID = [0.02] + [round(0.05 * i, 2) for i in range(1, 21)]
STREETS = {"flop": 1, "turn": 2, "river": 3}
SAMPLES = 100         # flop run-outs (turn: all 44-48, river: 1)
BIN_EDGES = (0.4, 0.8, 1.3)


def load(path):
    return json.load(gzip.open(path, "rt"))


def bin_of(x):
    for i, e in enumerate(BIN_EDGES):
        if x < e:
            return i
    return len(BIN_EDGES)


def cls_of(street):
    return "flop" if street == "flop" else "late"


class Counts:
    """Per-opponent live counts, as the build would hold them after the completed hands: spot counts of betting (x bets of n chances) and
    fold counts facing a bet by size bin (x folds of n)."""
    def __init__(self):
        self.d = {}

    def add_hand(self, hrec):
        try:
            hd = {"events": hrec["ev"], "final_stacks": hrec["final"], "hand_num": hrec["n"]}
            rec = from_engine_events(hd, big_blind=100)
            obs = observe_hand(rec, raw=True)
        except Exception:
            return
        for bot, base, outc, hu, reg in obs:
            if base.startswith(("cbet_", "probe_")):
                role, st = base.split("_")
                k = ("bet", role, cls_of(st), bot)
                v = self.d.setdefault(k, [0, 0]); v[0] += int(outc == 1); v[1] += 1
            elif base.startswith("fb_"):
                _, st, p = base.split("_")
                k = ("fold", cls_of(st), int(p[1:]), bot)
                v = self.d.setdefault(k, [0, 0]); v[0] += int(outc == 0); v[1] += 1

    def get(self, kind, a, b, bot):
        v = self.d.get((kind, a, b, bot))
        return tuple(v) if v else (0, 0)


# ---------------------------------------------------------------------------------------------- boards, strength, equity
_BD = {}


def bdata(board):
    ids = G._cards_ids(board)
    key = tuple(ids)
    bd = _BD.get(key)
    if bd is None:
        bd = G.board_data(ids, SAMPLES)
        if len(_BD) > 8:
            _BD.pop(next(iter(_BD)))
        _BD[key] = bd
    return bd, ids


def top_weights(bd, ids, hole_ids, f):
    """weights over 1326 combos: the best share f of the (board- and hero-unblocked) combos by ghost strength; fractional on the boundary group."""
    ctx = bd.ctx
    valid = ~G.blocked_mask(ids + hole_ids)
    Wg = np.bincount(ctx.grp[valid], minlength=ctx.G).astype(float)
    tot = Wg.sum()
    frac = np.zeros(ctx.G)
    need = f * tot
    for g in range(ctx.G - 1, -1, -1):
        if need <= 0:
            break
        take = min(Wg[g], need)
        frac[g] = take / Wg[g] if Wg[g] > 0 else 0.0
        need -= take
    return np.where(valid, frac[ctx.grp], 0.0)


def eq_grid(hole, board):
    """Hero equity against the top-share-f range for f in FGRID (same run-outs for all)."""
    bd, ids = bdata(board)
    h = G._cards_ids(hole)
    out = []
    for f in FGRID:
        w = top_weights(bd, ids, h, f)
        e = G.equity_vs_range(h, ids, w, samples=SAMPLES)
        out.append(float("nan") if e is None else round(float(e), 4))
    return out


def hero_pct(hole, board):
    bd, ids = bdata(board)
    ctx = bd.ctx
    h = G._cards_ids(hole)
    valid = ~G.blocked_mask(ids)
    k = G.combo_index(hole[0], hole[1])
    s = ctx.s
    v = s[valid]
    return float(((v < s[k]).sum() + 0.5 * (v == s[k]).sum()) / len(v))


def interp(grid, f):
    f = max(FGRID[0], min(1.0, f))
    return float(np.interp(f, FGRID, grid))


def true_eq(hole, villain, board):
    return G.exact_equity(hole, villain, board)


def handtype_rank(cards):
    v = eval7.evaluate([eval7.Card(c) for c in cards])
    return v >> 24          # eval7: hand-type in the top bits (0 high card .. 8 straight flush)
