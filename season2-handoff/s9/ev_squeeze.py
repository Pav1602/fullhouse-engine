"""ev_squeeze (rung four, an extension of rung one): the SQUEEZE. Build flag `ev_squeeze=<on|off|rec|probe>` (needs `--live-model`). See docs/season2/notes/ev-engine-v3.md and next-rungs-spec.md.
  on     the feature.  onk    the same, except that the per-player starting mean is the same for every k: m = Q0 ** (1/2) (see below).  off  bundled, never acts.  rec  measurement build: never acts, records every trigger with the base action.  probe  measurement build: squeezes at every trigger, any hand.

Trigger (keymap.sq_geometry): preflop; exactly one raise (the opener's) and at least one flat call after it; nobody has re-raised; the hero has not acted, owes chips and can raise; the opener is
not all-in; no other player still in the hand is all-in; every player still in the hand (opener, callers, players still to act, blinds included) started with at least SQ_GUARD_BB big blinds (the steal
rung's 3); the base reply is FOLD or CALL (a base raise is left alone).
Action: raise to SQ_MULT (4) times the opener's raise-to amount (never below the minimum legal raise; all-in when that is the whole stack). The size is the one the records support
(4.0 x the open in 1,139 of 1,144 crude squeezes, next-rungs-spec.md section 1); the base plays on afterwards.

Rule, as rung one (ev_engine.py): V_fold = table V_fold * pot / ref_win, V_cont = table V_cont * cost / ref_cost, V_call = table V_call (not rescaled), cost = raise-to - the hero's bet, cell = hand group
(Chen deciles); fire iff Q * V_fold + (1 - Q) * V_cont > thr, thr = 0 (base FOLD) or V_call (base CALL, no V_call for the cell: hold).
Q = product over every player still in the hand of q_i = (folds + m * C) / (n + C), C = ev_tables.C_PRIOR (as rung one), folds/n = that player's own record of answers from the model interface in mode
"shrink": the opener from the key pf_own_vs_rr1 (its open re-raised), everybody else from pf_vs_multi_notown (facing two or more raises, none its own), all regimes summed.
The starting mean is rung one's kind of constant: Q0 = the frequency-weighted mean break-even of the base-FOLD cells (s9/ev_sq_tables.py, computed there), split over the k players still in the hand as
m = Q0 ** (1 / k), so that with no observed answer Q = Q0 whatever k is. Each player added to the pot multiplies Q by another factor below one; no separate cut-off on the number of opponents exists.
Variant `onk` (declared after the first tables were seen): the per-player starting mean is Q0 ** (1/2) for every k, so the starting product is Q0 ** (k/2): indifferent with two players in the hand, below break-even with three or more until observed folds lift it.

Debug counters (`sq.*`): trig, base.<action>, held_guard, held_allin, no_model, no_values, held_rule(.fold/.call), fired(.fold/.call), fired.prior / fired.obs, fired.q_milli, fired.n_obs, fired.k<players>, q_milli.
"""
from s9.features import feature, _int, _VALUE_CHECKS as _SQ_VALUE_CHECKS
from s9.counters import fired as _sq_fired
from s9.keymap import sq_geometry as _sq_geometry, sq_answer_keys as _sq_answer_keys
from s9.ev_engine import _ev_hand_group as _sq_group, _ev_ref as _sq_ref
from s9.ev_tables import C_PRIOR as _SQ_C
try:
    from s9.ev_sq_tables import SQ_TABLE as _SQ_TABLE, SQ_Q0 as _SQ_Q0
except ImportError:
    _SQ_TABLE, _SQ_Q0 = {}, None
try:
    from s9.live import LIVE as _SQ_LIVE
except ImportError:
    _SQ_LIVE = None

SQ_MULT = 4.0
SQ_GUARD_BB = 3


def _check_sq(value):
    if str(value) not in ("on", "onk", "off", "rec", "probe"):
        raise ValueError("ev_squeeze value must be on, onk, off, rec or probe, got %r" % value)


_SQ_VALUE_CHECKS["ev_squeeze"] = _check_sq


def _sq_q(L, bot, key, m):
    """(q, answers seen); None when the model does not know the key."""
    if key not in L.model.kidx:
        return None
    r = L.predict(bot, key, mode="shrink", m=m, c=_SQ_C)
    if r is None:
        return None
    return r[0][0], r[1]


@feature("ev_squeeze")
def _ev_squeeze(state, ctx, base, param):
    mode = str(param)
    if mode == "off" or not isinstance(base, dict):
        return None
    g = _sq_geometry(state)
    if g is None:
        return None
    stack, bet, owed = _int(state.get("your_stack")), _int(state.get("your_bet_this_street")), _int(state.get("amount_owed"))
    mn = _int(state.get("min_raise_to"))
    mx = stack + bet
    if owed <= 0 or stack <= owed or mx < mn:
        return None
    if g["opener"].get("is_all_in") or any(p.get("is_all_in") for p in g["live"]):
        _sq_fired("sq.held_allin")
        return None
    ba = base.get("action")
    cards = state.get("your_cards") or []
    if len(cards) != 2:
        return None
    _sq_fired("sq.trig")
    _sq_fired("sq.base." + str(ba))
    if mode == "rec":
        return None
    cur = _int(state.get("current_bet"))
    amt = max(mn, int(round(SQ_MULT * cur)))
    if mode == "probe":
        return {"action": "all_in"} if amt >= mx else {"action": "raise", "amount": int(amt)}
    if ba not in ("fold", "call"):
        return None
    bb = _int(state.get("big_blind"), 100) or 100
    if any(_int(p.get("stack")) + _int(p.get("bet_this_street")) < SQ_GUARD_BB * bb for p in g["live"]):
        _sq_fired("sq.held_guard")
        return None
    L = _SQ_LIVE
    if L is None or not L._ok() or _SQ_Q0 is None:
        _sq_fired("sq.no_model")
        return None
    if amt >= mx:
        amt = mx
    c = _SQ_TABLE.get(_sq_group(cards))
    if c is None:
        _sq_fired("sq.no_values")
        return None
    _n, vf0, vc0, ref_win, ref_cost, vcall = c
    pot, cost = _sq_ref(state, _int(state.get("pot"))), _sq_ref(state, amt - bet)
    if pot <= 0 or cost <= 0 or ref_win <= 0 or ref_cost <= 0:
        _sq_fired("sq.no_values")
        return None
    vf, vc = vf0 * pot / ref_win, vc0 * cost / ref_cost
    thr = 0.0
    if ba == "call":
        if vcall is None:
            _sq_fired("sq.no_values")
            return None
        thr = vcall
    keys = _sq_answer_keys(state)
    k = len(g["live"])
    if len(keys) != k:
        _sq_fired("sq.no_model")
        return None
    m = _SQ_Q0 ** (0.5 if mode == "onk" else 1.0 / k)
    Q, nobs = 1.0, 0
    for bot, key in keys:
        r = _sq_q(L, bot, key, m)
        if r is None:
            _sq_fired("sq.no_model")
            return None
        Q *= r[0]
        nobs += r[1]
    _sq_fired("sq.q_milli", int(round(1000 * Q)))
    if not (Q * vf + (1.0 - Q) * vc > thr):
        _sq_fired("sq.held_rule")
        _sq_fired("sq.held_rule." + ba)
        return None
    _sq_fired("sq.fired")
    _sq_fired("sq.fired." + ba)
    _sq_fired("sq.fired." + ("obs" if nobs else "prior"))
    _sq_fired("sq.fired.q_milli", int(round(1000 * Q)))
    _sq_fired("sq.fired.n_obs", nobs)
    _sq_fired("sq.fired.k%d" % k)
    if amt >= mx:
        return {"action": "all_in"}
    return {"action": "raise", "amount": int(amt)}
