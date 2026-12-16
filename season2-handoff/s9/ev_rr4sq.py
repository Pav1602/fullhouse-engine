"""ev_rr4_sq (rung three in a squeezed pot): re-raise BACK when our open was called and then re-raised. Build flag `ev_rr4_sq=<on|off>`; needs `ev_rr4` (its values, its record of the squeezer's answers) and `--live-model`.

Trigger (keymap.rr4sq_geometry): preflop; our only action was a raise after folds only (our open); one or more players called; then exactly one opponent X re-raised (the squeeze); afterwards only folds and calls; we owe chips and may re-raise;
X is not all-in, no caller still in is all-in, X started with at least GUARD_BB big blinds; the base reply is FOLD (a base call or raise is left alone).
Action, value tables, size, all-in rule: exactly rung three (s9/ev_rr4.py, size min): fire iff Q * V_fold + (1 - Q) * V_cont > 0, V_fold = table V_fold * pot / ref_win (the pot now holds the callers' chips), V_cont = table V_cont * cost / ref_cost.
Q = q_X * product over the callers still in of q_c.   q_X = (folds + m*C) / (n + C): X's own record of answers to a re-raise that followed its own re-raise (the record rung three keeps, ev_rr4._EV4_OBS).
q_c = the same shrinkage of the caller's record in the key pf_vs_multi_notown (answers of that caller facing two or more raises none of them its own, all regimes summed), the key the squeeze work used for callers.
Starting estimate, as rung three's `ind` extended to a product: Qstar = the Q at which the two sides are equal ((0 - V_cont) / (V_fold - V_cont)), split over the k = 1 + (callers still in) factors as m = Qstar ** (1/k); with no answer seen anywhere the rule holds exactly. No new constant.

`ev_rr4_sq=v2` (docs/season2/notes/ev-formula-audit.md, finding 11): `on` let the callers' records alone carry Q over the indifference point, so it could fire with no answer from the squeezer
on record. v2: the callers start at Qstar ** (1/k) as before; the SQUEEZER starts at m_X = min(1, Qstar / product of the callers' q), so that with no answer from X the product is at most
Qstar whatever the callers' records say; and the rule holds while X has no answer on record (unless V_cont >= 0, where no estimate matters). Values, trigger and action are unchanged.
Counters: ev4sq.v2 (decisions), ev4sq.v2.mx_milli (sum of 1000 * m_X).

Debug counters (`ev4sq.*`): trig, base.<action>, held_guard, held_allin, no_model, no_values, held_rule, fired, fired.k<k> (k = factors), fired.obs / fired.prior, fired.q_milli, fired.n_obs, fired.allin, q_milli.
"""
from s9.features import feature, _int, _VALUE_CHECKS as _EVQ_VALUE_CHECKS
from s9.counters import fired as _evq_fired
from s9.keymap import rr4sq_geometry as _evq_geometry, rr4sq_caller_keys as _evq_caller_keys
from s9.ev_engine import _ev_hand_group as _evq_group, GUARD_BB as _EVQ_GUARD
from s9.ev_tables import C_PRIOR as _EVQ_C
from s9.ev_rr4 import _ev4_values as _evq_values, _EV4_OBS as _EVQ_OBS, ALLIN_SHARE as _EVQ_ALLIN
try:
    from s9.live import LIVE as _EVQ_LIVE
except ImportError:
    _EVQ_LIVE = None


def _check_evq(value):
    if str(value) not in ("on", "v2", "off"):
        raise ValueError("ev_rr4_sq value must be on, v2 or off, got %r" % value)


_EVQ_VALUE_CHECKS["ev_rr4_sq"] = _check_evq


@feature("ev_rr4_sq")
def _ev_rr4_sq(state, ctx, base, param):
    if str(param) == "off" or not isinstance(base, dict):
        return None
    g = _evq_geometry(state)
    if g is None:
        return None
    stack, bet, owed = _int(state.get("your_stack")), _int(state.get("your_bet_this_street")), _int(state.get("amount_owed"))
    mn = _int(state.get("min_raise_to"))
    mx = stack + bet
    x = g["x"]
    if owed <= 0 or stack <= owed or mx < mn or x.get("is_all_in") or _int(x.get("stack")) <= 0:
        return None
    cards = state.get("your_cards") or []
    if len(cards) != 2:
        return None
    ba = base.get("action")
    _evq_fired("ev4sq.trig")
    _evq_fired("ev4sq.base." + str(ba))
    if ba != "fold":
        return None
    if any(p.get("is_all_in") for p in g["callers"]):
        _evq_fired("ev4sq.held_allin")
        return None
    bb = _int(state.get("big_blind"), 100) or 100
    x_total = _int(x.get("stack")) + _int(x.get("bet_this_street"))
    if x_total < _EVQ_GUARD * bb:
        _evq_fired("ev4sq.held_guard")
        return None
    L = _EVQ_LIVE
    if L is None or not L._ok():
        _evq_fired("ev4sq.no_model")
        return None
    amt = mn
    allin = amt >= mx or amt > _EVQ_ALLIN * min(mx, x_total)
    if allin:
        amt = mx
    v = _evq_values(_evq_group(cards), _int(state.get("pot")), amt - bet)
    if v is None:
        _evq_fired("ev4sq.no_values")
        return None
    vf, vc, _vcall = v
    if vc >= 0:
        qstar = 0.0
    elif vf <= 0:
        qstar = 1.0
    else:
        qstar = min(1.0, (0.0 - vc) / (vf - vc))
    keys = _evq_caller_keys(state)
    if len(keys) != len(g["callers"]):
        _evq_fired("ev4sq.no_model")
        return None
    k = 1 + len(keys)
    m = qstar ** (1.0 / k) if qstar > 0 else 0.0
    folds, n = _EVQ_OBS.get(x.get("bot_id"), (0, 0))
    v2 = str(param) == "v2"
    Q = 1.0 if v2 else (folds + m * _EVQ_C) / (n + _EVQ_C)
    nobs = n
    for bot, key in keys:
        if key not in L.model.kidx:
            _evq_fired("ev4sq.no_model")
            return None
        r = L.predict(bot, key, mode="shrink", m=m, c=_EVQ_C)
        if r is None:
            _evq_fired("ev4sq.no_model")
            return None
        Q *= r[0][0]
        nobs += r[1]
    if v2:                                             # finding 11: the squeezer's start takes what the callers leave of the indifference point
        m_x = min(1.0, qstar / Q) if Q > 0 else 1.0
        _evq_fired("ev4sq.v2")
        _evq_fired("ev4sq.v2.mx_milli", int(round(1000 * m_x)))
        Q *= (folds + m_x * _EVQ_C) / (n + _EVQ_C)
    _evq_fired("ev4sq.q_milli", int(round(1000 * Q)))
    fire = Q * vf + (1.0 - Q) * vc > 0.0
    if nobs == 0 and vc < 0 < vf:
        fire = False                                   # no answer seen anywhere: exactly indifferent, hold
    if v2 and n == 0 and vc < 0 < vf:
        fire = False                                   # no answer from the squeezer on record: the product is at most the indifference point, hold
    if not fire:
        _evq_fired("ev4sq.held_rule")
        return None
    _evq_fired("ev4sq.fired")
    _evq_fired("ev4sq.fired.k%d" % k)
    _evq_fired("ev4sq.fired." + ("obs" if nobs else "prior"))
    _evq_fired("ev4sq.fired.q_milli", int(round(1000 * Q)))
    _evq_fired("ev4sq.fired.n_obs", nobs)
    if allin:
        _evq_fired("ev4sq.fired.allin")
        return {"action": "all_in"}
    return {"action": "raise", "amount": int(amt)}
