"""Estimators of the hero's equity that use only what the bot sees at the table (Phase 2).  Shared by worker2.py (live) and the analysis scripts (offline).
E1  binned calibration table (class, street, opp aggression, bet size band, HU/multi, band of the bot's raw `eq`) -> mean true equity, shrunk to parents.  Plain (8,3,4,5,2,6) array.
E4  preflop: equity of the hole-card class against the strongest x share of starting hands (s9/ev_hold_tables2, card removal), x implied by the opponent's line.
E2  frequency-implied population range (s9/ghost.py Range updated with population frequencies), see e2_live."""
import json, math, os, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import S2, BB, RK
import eval7

SHAPE = (8, 3, 4, 5, 2, 6)
_TYPE = {"High Card": 0, "Pair": 1, "Two Pair": 3, "Trips": 4, "Straight": 5, "Flush": 6, "Full House": 7, "Quads": 7, "Straight Flush": 7}
_C = {}


def _card(c):
    if c not in _C: _C[c] = eval7.Card(c)
    return _C[c]


def hand_class(hole, board):
    """0 nothing (incl. board-only pair), 1 weak pair (below top board card / underpair), 2 top pair or overpair, 3 two pair, 4 trips/set, 5 straight, 6 flush, 7 full house or better."""
    t = _TYPE[eval7.handtype(eval7.evaluate([_card(c) for c in hole + board]))]
    if t != 1: return t
    hr = [RK.index(c[0]) for c in hole]; br = [RK.index(c[0]) for c in board]; top = max(br)
    if hr[0] == hr[1]: return 2 if hr[0] > top else 1
    m = [r for r in hr if r in br]
    if not m: return 0
    return 2 if m[0] == top else 1


def eq_band(e):
    if e is None: return 0
    return 1 if e < .2 else 2 if e < .4 else 3 if e < .6 else 4 if e < .8 else 5


def n_aggr(state):
    me = state["seat_to_act"]
    return sum(1 for a in state.get("action_log") or [] if a["seat"] != me and a["action"] in ("raise", "all_in"))


def e1_key(state, hole, board, n_live, bot_eq):
    s = {"flop": 0, "turn": 1, "river": 2}[state["street"]]
    na = n_aggr(state); nb = 0 if na <= 1 else 1 if na == 2 else 2 if na == 3 else 3
    owed, pot = state["amount_owed"], state["pot"]
    if owed <= 0: sz = 0
    else:
        r = owed / (pot - owed) if pot - owed > 0 else 9.0
        sz = 1 if r < .4 else 2 if r < .8 else 3 if r < 1.3 else 4
    return [hand_class(hole, board), s, nb, sz, 0 if n_live <= 1 else 1, eq_band(bot_eq)]


def fit_e1(rows, k=8.0):
    """rows: iterable of (key6, p_true).  Returns (val array SHAPE, n array SHAPE, global mean).  Chain of parents drops: eq band, size, aggression, multiway, street, then class, then global."""
    S = np.zeros(SHAPE); N = np.zeros(SHAPE)
    for key, p in rows:
        S[tuple(key)] += p; N[tuple(key)] += 1
    g = S.sum() / max(1, N.sum())
    v = np.full((), g)
    # level arrays by summing trailing axes
    val = None
    for L in range(0, 7):                                   # L axes kept: 0 = global ... 6 = full
        axes = tuple(range(L, 6))
        sL = S.sum(axis=axes) if axes else S; nL = N.sum(axis=axes) if axes else N
        parent = (np.full(sL.shape, g) if L == 0 else val[..., None] * np.ones(sL.shape))   # broadcast parent value along the new axis
        val = (sL + k * parent) / (nL + k)
    return val, N, g


def e1_lookup(arr, key):
    return float(arr[tuple(key)])


# ------------------------------------------------------------------ preflop (E4)
_H = None
def _hold():
    global _H
    if _H is None:
        from s9.ev_hold import _hd_class, _hd_eq
        _H = (_hd_class, _hd_eq)
    return _H


def pf_ctx(state):
    """Preflop line facts from the action log: number of raises, whether the last raise was all-in, opener seat."""
    bet = BB; r = 0; last_all_in = False; opener = None; last = None
    for a in state.get("action_log") or []:
        if a["action"] in ("raise", "all_in") and a["amount"] > bet:
            r += 1; bet = a["amount"]; last_all_in = a["action"] == "all_in"; last = a["seat"]
            if r == 1: opener = a["seat"]
    return {"r": r, "last_all_in": last_all_in, "last": last, "opener": opener, "cur": bet}


def e4_eq(hole, pf, rates):
    """Equity vs the strongest x of starting hands. x: r=1 open share o; r=2 3-bet share t; r>=3 4-bet share fb*o; an all-in last raise multiplies by that level's population shove share."""
    cls_f, eq_f = _hold()
    r = pf["r"]
    if r < 1: return None
    x = rates["o"] if r == 1 else rates["t"] if r == 2 else rates["fb"] * rates["o"]
    if pf["last_all_in"]: x *= rates["shove"][str(min(r, 3))]
    x = min(1.0, max(0.01, x))
    c = cls_f(hole)
    return None if c is None else eq_f(c, x, v2=True)


def pf_rates(raw_matches):
    """Population preflop rates from opponents' actions in recorded matches (events 'ev' with rows [a, seat, street, action, amount, ...], hero excluded)."""
    cnt = {"o": [0, 0], "t": [0, 0], "fb": [0, 0]}; sh = {1: [0, 0], 2: [0, 0], 3: [0, 0]}
    for m in raw_matches:
        for h in m["hands"]:
            hs = (h.get("seat") or {}).get("hero")
            bet = BB; r = 0; opener = None
            for e in h["ev"]:
                if e[0] == "s" and e[1] != "preflop": break
                if e[0] != "a": continue
                seat, act, amt = e[1], e[3], e[4]
                raised = act in ("raise", "all_in") and amt > bet
                if seat != hs:
                    if r == 0: cnt["o"][0] += raised; cnt["o"][1] += 1
                    elif r == 1 and seat != opener: cnt["t"][0] += raised; cnt["t"][1] += 1
                    elif r == 2 and seat == opener: cnt["fb"][0] += raised; cnt["fb"][1] += 1
                    if raised:
                        lv = min(r + 1, 3); sh[lv][0] += act == "all_in"; sh[lv][1] += 1
                if raised:
                    r += 1; bet = amt
                    if r == 1: opener = seat
    f = lambda c: c[0] / c[1] if c[1] else 0.1
    return {"o": f(cnt["o"]), "t": f(cnt["t"]), "fb": f(cnt["fb"]), "shove": {str(k): f(v) for k, v in sh.items()}, "n": {k: v[1] for k, v in cnt.items()}}
