"""ev_reraise (version 1.1; version 1.2 = flag value v12): turn some preflop FOLDS and CALLS into the minimum re-raise when the opener's own record says it folds
often enough. Build flag `ev_reraise=<on|v12|off|rec|probe>` (needs `--live-model`). See docs/season2/notes/ev-engine-v1.1.md and ev-engine-v2.md.
  v12    version 1.2: exactly `on`, but the value tables (s9/ev_tables12.py) pool the reference-population cells to position level before the two
         populations are averaged; M_PRIOR12 is recomputed from them. `on` stays version 1.1 (s9/ev_tables.py).
  Optional flag `ev_sp=on` (s9/ev_sp.py): the prior mean of q comes from the structural predictor instead of the constant M_PRIOR (see there).

  on     the feature. off  bundled, never acts, adds nothing (replies identical to the live_model bundle).
  rec    measurement build: never acts; counters `ev.lone`, `ev.base.<action>` for every lone-open decision (the base is recorded).
  probe  measurement build: the crude probe P1 (minimum re-raise of every lone open, any hand) plus the same counters as rec.

Trigger (on): preflop; exactly one opponent has raised, nobody has called or re-raised, the hero has not acted
(s9.keymap.preflop_geometry); the hero can re-raise; the opener is not all-in and started the hand with at least GUARD_BB big
blinds; the base decision is FOLD or CALL (a base raise is left alone). Action: the minimum legal re-raise (all-in when the
minimum is the whole stack); after that the base plays on.

Rule, by measured values per cell (hand group = Chen deciles of the 169 classes, 1 = best tenth; position), rescaled to the
actual sizes: W = pot - hero's bet (chips won when the opener folds), cost = re-raise-to - hero's bet:
    V_fold = table V_fold * W / ref_win,  V_cont = table V_cont * cost / ref_cost,  V_call = table V_call (not rescaled)
    value of re-raising  E = q * V_fold + (1 - q) * V_cont
    base FOLD: fire iff E > 0.     base CALL: fire iff E > V_call (no V_call for the cell: hold).
q = the opener's fold probability from the model interface in mode "shrink": (folds + M_PRIOR * C_PRIOR) / (re-raises faced + C_PRIOR),
counting only that opener's answers to a re-raise after it opened (from any player), all regimes summed. No mixture, no population
prior, no pooling over opponents. M_PRIOR is the frequency-weighted mean break-even of the base-FOLD cells (computed, in s9/ev_tables.py).

Debug counters (`ev.*`, debug builds only): lone (every lone-open decision of the hero), base.<action>, opp (trigger met), opp.fold,
opp.call, held_guard(.fold/.call), held_rule(.fold/.call), fired(.fold/.call), and each of opp/held_rule/fired also `.prior` (the
opener had no observed answer, q = M_PRIOR) or `.obs`; `.fold.prior` etc. combine; ev.no_model; ev.opp.<hand bucket>, ev.fired.<hand
bucket> (h1_50, h51_300, h301_400, h401p); ev.p_milli, ev.fired.p_milli (sums of 1000*q), ev.fired.n_obs (sum of answers seen).
"""
from s9.features import feature, _int, _chen, FLAGS as _EV_FLAGS, _VALUE_CHECKS as _EV_VALUE_CHECKS
from s9.counters import fired as _ev_fired
from s9.keymap import preflop_geometry as _ev_geometry, answer_keys as _ev_answer_keys
from s9.ev_tables import EV_TABLE as _EV_TABLE, M_PRIOR as _EV_M, C_PRIOR as _EV_C
try:
    from s9.ev_tables12 import EV_TABLE12 as _EV_TABLE12, M_PRIOR12 as _EV_M12
except ImportError:
    _EV_TABLE12, _EV_M12 = None, None
try:
    from s9.ev_sp import sp_prior_mean as _EV_SP_PRIOR
except ImportError:
    _EV_SP_PRIOR = None
try:
    from s9.live import LIVE as _EV_LIVE
except ImportError:
    _EV_LIVE = None

GUARD_BB = 6            # opener's starting stack in big blinds below which the re-raise is held back (probe P1 data)
_EV_PRIOR_KEY = "unknown"
_EV_HAND_BUCKETS = ((50, "h1_50"), (300, "h51_300"), (400, "h301_400"))
_EV_GROUPS = None


def _check_ev(value):
    if str(value) not in ("on", "v12", "off", "rec", "probe"):
        raise ValueError("ev_reraise value must be on, v12, off, rec or probe, got %r" % value)


_EV_VALUE_CHECKS["ev_reraise"] = _check_ev


def _ev_group_table():
    """(high rank, low rank, suited) -> group 1..10: ten equal slices (by combos) of the 169 classes ordered by Chen score."""
    global _EV_GROUPS
    if _EV_GROUPS is None:
        cls = []
        for r1 in range(13):
            for r2 in range(r1 + 1):
                if r1 == r2:
                    cls.append((_chen(r1, r2, False), r1, r2, False, 6))
                else:
                    cls.append((_chen(r1, r2, True), r1, r2, True, 4))
                    cls.append((_chen(r1, r2, False), r1, r2, False, 12))
        cls.sort(key=lambda c: (-c[0], -c[1], -c[2], not c[3]))
        g, acc = {}, 0
        for sc, r1, r2, s, n in cls:
            g[(r1, r2, s)] = min(9, int(acc / 132.6)) + 1
            acc += n
        _EV_GROUPS = g
    return _EV_GROUPS


def _ev_hand_group(cards):
    rk = "23456789TJQKA"
    a, b = rk.index(cards[0][0]), rk.index(cards[1][0])
    s = cards[0][1] == cards[1][1]
    if a < b:
        a, b = b, a
    return _ev_group_table()[(a, b, s and a != b)]


def _ev_position(state):
    """Hero position name as in the probe analysis: button, small_blind, big_blind, cutoff (last before the button), earlier."""
    log = state.get("action_log") or []
    players = sorted((state.get("players") or []), key=lambda p: p.get("seat"))
    ring = [p.get("seat") for p in players if p.get("state") != "busted"]
    n, me = len(ring), state.get("seat_to_act")
    if n < 2 or me not in ring or len(log) < 2 or log[0].get("action") != "small_blind":
        return None
    sb = log[0].get("seat")
    if n == 2:
        return "small_blind" if me == sb else "big_blind"
    rel = (ring.index(me) - ring.index(sb) + 1) % n
    if rel == 0:
        return "button"
    if rel == 1:
        return "small_blind"
    if rel == 2:
        return "big_blind"
    return "cutoff" if rel == n - 1 else "earlier"


def _ev_values(group, pos, win, cost, table=None):
    """(V_fold, V_cont, V_call) for the cell, rescaled to the actual sizes; None when the table has no usable cell."""
    c = (_EV_TABLE if table is None else table).get((group, pos))
    if c is None:
        return None
    _n, vf, vc, ref_win, ref_cost, vcall = c
    if win <= 0 or cost <= 0 or ref_win <= 0 or ref_cost <= 0:
        return None
    return vf * win / ref_win, vc * cost / ref_cost, vcall


def _ev_break_even(group, pos, win, cost):
    """Break-even fold probability (value of the re-raise = 0), rescaled; 0 when V_cont >= 0; None without a usable cell."""
    v = _ev_values(group, pos, win, cost)
    if v is None:
        return None
    vf, vc, _ = v
    if vc >= 0:
        return 0.0
    if vf <= 0:
        return None
    return min(1.0, -vc / (vf - vc))


def _ev_q(bot_id, key, m=None):
    """(q, n_answers) from the model interface, mode "shrink" with the shipped prior (m: the prior mean); None when the model is off or unhealthy."""
    L = _EV_LIVE
    if L is None:
        return None
    r = L.predict(bot_id, key, mode="shrink", m=_EV_M if m is None else m, c=_EV_C)
    if r is None:
        return None
    return r[0][0], r[1]


def _ev_hand_bucket(state):
    try:
        h = int(str(state.get("hand_id")).rsplit("_h", 1)[1])
    except Exception:
        return None
    for hi, name in _EV_HAND_BUCKETS:
        if h < hi:
            return name
    return "h401p"


def _ev_c(name, tag, suffix=None, n=1):
    """Count `name`, `name.<tag>` (fold/call) and, when given, `name.<suffix>` (prior/obs) and `name.<tag>.<suffix>`."""
    _ev_fired(name, n)
    if tag:
        _ev_fired(name + "." + tag, n)
    if suffix:
        _ev_fired(name + "." + suffix, n)
        if tag:
            _ev_fired(name + "." + tag + "." + suffix, n)


def _ev_probe_action(mn, mx):
    if mx < mn:
        return None
    return {"action": "all_in"} if mn >= mx else {"action": "raise", "amount": int(mn)}


@feature("ev_reraise")
def _ev_reraise(state, ctx, base, param):
    mode = str(param)
    if mode == "off" or not isinstance(base, dict):
        return None
    v12 = mode == "v12"
    if v12 and _EV_TABLE12 is None:
        return None
    g = _ev_geometry(state)
    if g is None:
        return None
    stack, bet, owed = _int(state.get("your_stack")), _int(state.get("your_bet_this_street")), _int(state.get("amount_owed"))
    mn = _int(state.get("min_raise_to"))
    mx = stack + bet
    if owed <= 0:
        return None
    ba = base.get("action")
    _ev_fired("ev.lone")
    _ev_fired("ev.base." + str(ba))
    if mode == "rec":
        return None
    if mode == "probe":                              # P1 exactly: minimum re-raise of every lone open (bots/variants/P1)
        return _ev_probe_action(mn, mx)
    if ba not in ("fold", "call"):
        return None                                  # a base raise is left alone
    opener = g["opener"]
    if stack <= owed or mx < mn or opener.get("is_all_in") or _int(opener.get("stack")) <= 0:
        return None                                  # nothing to re-raise, or the opener cannot answer: not an opportunity
    pos = _ev_position(state)
    cards = state.get("your_cards") or []
    keys = _ev_answer_keys(state, "reraise_vs_opener")
    if pos is None or len(cards) != 2 or not keys:
        return None
    bot_id, key = keys[0]
    tag = ba
    hb = _ev_hand_bucket(state)
    _ev_fired("ev.opp")
    _ev_fired("ev.opp." + tag)
    if hb:
        _ev_fired("ev.opp." + hb)
    bb = _int(state.get("big_blind"), 100) or 100
    if _int(opener.get("stack")) + _int(opener.get("bet_this_street")) < GUARD_BB * bb:
        _ev_c("ev.held_guard", tag)
        return None
    m_const = _EV_M12 if v12 else _EV_M
    m_prior = m_const
    if _EV_SP_PRIOR is not None and str(_EV_FLAGS.get("ev_sp")) == "on":
        m_prior = _EV_SP_PRIOR(_EV_LIVE, bot_id, key, m_const)
        if m_prior is None:
            m_prior = m_const
        else:
            _ev_fired("ev.sp_prior")
    qn = _ev_q(bot_id, key, m_prior)
    if qn is None:
        _ev_fired("ev.no_model")
        _ev_c("ev.held_rule", tag)
        return None
    q, nobs = qn
    suffix = "prior" if nobs == 0 else "obs"
    amt = mn if mn < mx else mx
    v = _ev_values(_ev_hand_group(cards), pos, _int(state.get("pot")) - bet, amt - bet, _EV_TABLE12 if v12 else None)
    _ev_fired("ev.p_milli", int(round(1000 * q)))
    if v is None:
        _ev_c("ev.held_rule", tag, suffix)
        return None
    vf, vc, vcall = v
    thr = 0.0
    if ba == "call":
        if vcall is None:
            _ev_c("ev.held_rule", tag, suffix)
            return None
        thr = vcall
    if q * vf + (1.0 - q) * vc <= thr:
        _ev_c("ev.held_rule", tag, suffix)
        return None
    _ev_c("ev.fired", tag, suffix)
    if hb:
        _ev_fired("ev.fired." + hb)
    _ev_fired("ev.fired.p_milli", int(round(1000 * q)))
    _ev_fired("ev.fired.n_obs", nobs)
    if amt >= mx:
        return {"action": "all_in"}
    return {"action": "raise", "amount": int(amt)}
