"""ev_def3 (answer to a re-raise of our open, priced with a range model). Build flag `ev_def3=<v1|off>` (needs `--live-model` and the hold tables; reads ev_rr4's record).

Trigger (keymap.rr4_geometry, the same as rung three): preflop; our only action was a raise (a base open or a steal) after only folds; exactly one opponent Y re-raised, nobody called, everybody else folded; we owe chips;
the base reply is FOLD. (Any other base reply, or no trigger: this module only passes on what ev_rr4 decides.)
  x = Y's share of re-raising when it faces one open raise, from the record the model keeps for that situation, key pf_vs_raise_<bl|nb>_<late|early>|<regime> (obs.py:  blind = Y is a blind; late = at most 3 players
      were still to act behind our open; regime by players dealt), all regimes of that base summed, shrunk with ev_tables.C_PRIOR toward the population prior raise share of that key (ev_hold._hd_f, as f and o in ev_hold).
  g = chance Y folds when its re-raise is raised again: Y's own record of answers to a re-raise that followed its own re-raise (ev_rr4._EV4_OBS, the record rung three reads), shrunk with C_PRIOR toward
      ev_rr4_tables2.RR4C_P0 (the population share).
  e(.) = our hand's all-in equity against the strongest share of hands (ev_hold_tables2: card removal), pot / stacks as in ev_hold: effective stack eff = min(our total, Y's total), final = dead money + 2 * eff
      (dead = pot - our bet - Y's bet), cost = eff - our bet.
  Case A (Y all-in, or Y has less than half of eff behind): call iff e(x) * final > cost.
  Case B (otherwise): all-in iff value = g * pot + (1 - g) * (e(x * (1 - g)) * final - cost) > 0 (relative to folding now; the pot counts our open as already lost).
  No call of a re-raise that is not all-in in case B.
  Case C (a node neither rung covers): our open was re-raised, we raised back (rung three or the base), and Y raised again or shoved (our actions: exactly two raises; Y's: two raises; nobody else in; base FOLD).
      Range = the strongest x * j share of hands, j = Y's share of raising again when its re-raise has been raised back: Y's own record at exactly that node (ev_rr4._EV4_OBS2, counted beside rung three's fold record
      from every hand the live model consumed), shrunk with C_PRIOR toward the population raise share of key pf_own_vs_rr1|<regime> (the model's record of an own raise being re-raised; the nearest key the model has).
      Reply: call when Y is all-in, else all-in, iff e(x * j) * final > cost (as ev_hold, no fold-equity term).
Version v2 (`ev_def3=v2`): wherever x or j is used the cautious value is used: the Wilson lower bound (z = 0.674) on the shrunk counts (successes + C_PRIOR * population rate, trials + C_PRIOR); g stays the shrunk mean.
  Case A as above, with the cautious x. Case B only when the effective all-in (min of the two totals) is at most 4 times Y's raise-to; deeper (case B2): when e(cautious x) >= 0.55, raise back at rung three's size
  (the flag's size; all-in under rung three's 40% rule) as a value raise whatever g is, else this module passes (rung three and the base decide as before). Case C as above with the cautious x and j.
Choice with ev_rr4: with this flag on, ev_rr4 is called from here (it answers None when called any other way). When both want to act, the reply with the larger priced value in chips wins
  (ours as above; rung three's is q * V_fold + (1 - q) * V_cont - threshold, ev_rr4._EV4_LAST). When only one wants to act, it acts. Otherwise the base reply stands.
Debug counters (`def3.*`): trig, base.<action>, no_model, caseA, caseB, caseC, held_rule(.A/.B), fired(.A/.B), fired.x_milli, fired.g_milli, fired.e_milli, fired.v, fired.n_obs_x, fired.n_obs_g, rr4_wins, rr4_only, also (both wanted).
"""
from math import sqrt as _d3_sqrt
from s9.features import feature, _int, FLAGS as _D3_FLAGS, _VALUE_CHECKS as _D3_VALUE_CHECKS, _AUDIT_HOOK as _D3_AUDIT
from s9.counters import fired as _d3_fired
from s9.keymap import rr4_geometry as _d3_geometry
from s9.obs import model_key as _d3_model_key, regime as _d3_regime
from s9.ev_tables import C_PRIOR as _D3_C
from s9.ev_hold import _hd_f as _d3_rate, _hd_class as _d3_class, _hd_eq as _d3_eq
from s9.ev_rr4 import ALLIN_SHARE as _D3_ALLIN, X22 as _D3_X22, _ev_rr4 as _d3_rr4, _EV4_CALLING as _D3_CALLING, _EV4_LAST as _D3_LAST, _EV4_OBS as _D3_OBS, _EV4_OBS2 as _D3_OBS2
try:
    from s9.ev_rr4_tables2 import RR4C_P0 as _D3_P0
except ImportError:
    _D3_P0 = None
try:
    from s9.live import LIVE as _D3_LIVE
except ImportError:
    _D3_LIVE = None


def _check_d3(value):
    if str(value) not in ("v1", "v2", "off"):
        raise ValueError("ev_def3 value must be v1, v2 or off, got %r" % value)


_D3_VALUE_CHECKS["ev_def3"] = _check_d3


def _d3_lower(p, n):
    """Wilson lower bound at z = 0.674 (the 25th percentile) of a proportion p on n trials (p, n are the shrunk values)."""
    z = 0.674
    c = p + z * z / (2.0 * n)
    h = z * _d3_sqrt(max(0.0, p * (1.0 - p) / n + z * z / (4.0 * n * n)))
    return max(0.0, (c - h) / (1.0 + z * z / n))


def _d3_key(state, y):
    """pf_vs_raise key of Y facing our open (obs.py: blind = Y is a blind, late = at most 3 players still to act behind the opener), or None."""
    try:
        me = state.get("seat_to_act")
        log = state.get("action_log") or []
        sb = next(a.get("seat") for a in log if a.get("action") == "small_blind")
        bb = next(a.get("seat") for a in log if a.get("action") == "big_blind")
        acts = [a for a in log if a.get("action") not in ("small_blind", "big_blind")]
        i = next(j for j, a in enumerate(acts) if a.get("seat") == me)
        alive = [p for p in (state.get("players") or []) if p.get("state") != "busted"]
        behind = len(alive) - 1 - len({a.get("seat") for a in acts[:i]})
        blind = "bl" if y.get("seat") in (sb, bb) else "nb"
        late = "late" if behind <= 3 else "early"
        return _d3_model_key("pf_vs_raise_%s_%s" % (blind, late), False, _d3_regime(len(alive)))
    except Exception:
        return None


def _d3c_geometry(state):
    """Y's player dict when the live actions are exactly [our raise, Y raise, our raise, Y raise], nobody called, we acted twice, we owe chips; else None."""
    try:
        if state.get("street") != "preflop" or (state.get("amount_owed") or 0) <= 0:
            return None
        me = state.get("seat_to_act")
        acts = [a for a in (state.get("action_log") or []) if a.get("action") not in ("small_blind", "big_blind")]
        live = [a for a in acts if a.get("action") != "fold"]
        if len(live) != 4 or any(a.get("action") not in ("raise", "all_in") for a in live):
            return None
        a1, a2, a3, a4 = live
        if a1.get("seat") != me or a3.get("seat") != me or a2.get("seat") == me or a4.get("seat") != a2.get("seat"):
            return None
        if sum(1 for a in acts if a.get("seat") == me) != 2 or acts[[i for i, a in enumerate(acts) if a.get("seat") == me][0]] is not a1:
            return None
        return next((p for p in (state.get("players") or []) if p.get("seat") == a4.get("seat")), None)
    except Exception:
        return None


def _d3_prior_raise(L, key):
    mm = L.model
    i0 = mm.kidx.get(key)
    if i0 is None:
        return None
    a = mm.alpha[i0, :int(mm.nout[i0]), mm.names.index("unknown")]
    return float(a[2]) / float(a.sum())


def _d3_case_c(state, base, ver2=False):
    """(reply, value) or None for case C."""
    y = _d3c_geometry(state)
    if y is None:
        return None
    cards = state.get("your_cards") or []
    if len(cards) != 2:
        return None
    ba = base.get("action")
    _d3_fired("def3.trig")
    _d3_fired("def3.base." + str(ba))
    _d3_fired("def3.caseC")
    if ba != "fold":
        return None
    stack, bet, owed = _int(state.get("your_stack")), _int(state.get("your_bet_this_street")), _int(state.get("amount_owed"))
    if owed <= 0 or stack <= 0:
        return None
    L = _D3_LIVE
    if L is None or not L._ok():
        _d3_fired("def3.no_model")
        return None
    key = _d3_key(state, y)
    r = _d3_rate(L, y.get("bot_id"), key) if key else None
    m = _d3_prior_raise(L, _d3_model_key("pf_own_vs_rr1", False, _d3_regime(sum(1 for p in (state.get("players") or []) if p.get("state") != "busted"))))
    cls = _d3_class(cards)
    if r is None or cls is None or m is None:
        _d3_fired("def3.no_model")
        return None
    x, nx = r
    rj, nj = _D3_OBS2.get(y.get("bot_id"), (0, 0))
    j = (rj + m * _D3_C) / (nj + _D3_C)
    if ver2:
        x, j = _d3_lower(x, nx + _D3_C), _d3_lower(j, nj + _D3_C)
    y_bet = _int(y.get("bet_this_street"))
    eff = min(stack + bet, _int(y.get("stack")) + y_bet)
    final = (_int(state.get("pot")) - bet - y_bet) + 2 * eff
    cost = eff - bet
    e = _d3_eq(cls, x * j, True)
    if cost <= 0 or e is None:
        return None
    v = e * final - cost
    if v <= 0:
        _d3_fired("def3.held_rule")
        _d3_fired("def3.held_rule.C")
        return None
    _d3_fired("def3.fired")
    _d3_fired("def3.fired.C")
    _d3_fired("def3.fired.x_milli", int(round(1000 * x)))
    _d3_fired("def3.fired.j_milli", int(round(1000 * j)))
    _d3_fired("def3.fired.e_milli", int(round(1000 * e)))
    _d3_fired("def3.fired.v", int(round(v)))
    _d3_fired("def3.fired.n_obs_x", nx)
    _d3_fired("def3.fired.n_obs_j", nj)
    return ({"action": "call"} if y.get("is_all_in") else {"action": "all_in"}), v


def _d3_own(state, base, ver2=False, rr_param=None):
    """(reply, value in chips) or None; counters as documented."""
    g = _d3_geometry(state)
    if g is None:
        return None
    cards = state.get("your_cards") or []
    if len(cards) != 2:
        return None
    ba = base.get("action")
    _d3_fired("def3.trig")
    _d3_fired("def3.base." + str(ba))
    if ba != "fold":
        return None
    stack, bet, owed = _int(state.get("your_stack")), _int(state.get("your_bet_this_street")), _int(state.get("amount_owed"))
    y = g["x"]
    if owed <= 0 or stack <= 0:
        return None
    L = _D3_LIVE
    if L is None or not L._ok() or _D3_P0 is None:
        _d3_fired("def3.no_model")
        return None
    key = _d3_key(state, y)
    r = _d3_rate(L, y.get("bot_id"), key) if key else None
    cls = _d3_class(cards)
    if r is None or cls is None:
        _d3_fired("def3.no_model")
        return None
    x, nx = r
    if ver2:
        x = _d3_lower(x, nx + _D3_C)                  # cautious width: Wilson lower bound (z = 0.674) on the shrunk counts
    folds, ng = _D3_OBS.get(y.get("bot_id"), (0, 0))
    gp = (folds + _D3_P0 * _D3_C) / (ng + _D3_C)
    y_bet = _int(y.get("bet_this_street"))
    y_total = _int(y.get("stack")) + y_bet
    mine = stack + bet
    eff = min(mine, y_total)
    pot = _int(state.get("pot"))
    final = (pot - bet - y_bet) + 2 * eff
    cost = eff - bet
    if cost <= 0:
        return None
    if y.get("is_all_in") or _int(y.get("stack")) < 0.5 * eff:
        case, reply = "A", {"action": "call"}
        e = _d3_eq(cls, x, True)
        v = None if e is None else e * final - cost
    elif ver2 and eff > 4 * y_bet:
        # case B2 (v2): deeper than 4 x Y's raise-to: value raise at rung three's size when equity against the cautious range is at least 0.55, whatever g is
        _d3_fired("def3.caseB2")
        e = _d3_eq(cls, x, True)
        if e is None or e < 0.55:
            _d3_fired("def3.held_rule")
            _d3_fired("def3.held_rule.B2")
            return None
        mn, mx = _int(state.get("min_raise_to")), stack + bet
        head = str(rr_param).split(":")[0] if rr_param is not None else "min"
        amt = mn if head != "x22" else max(mn, int(round(_D3_X22 * _int(state.get("current_bet")))))
        if amt >= mx or amt > _D3_ALLIN * min(mx, y_total):
            reply = {"action": "all_in"}
        else:
            reply = {"action": "raise", "amount": int(amt)}
        _d3_fired("def3.fired")
        _d3_fired("def3.fired.B2")
        _d3_fired("def3.fired.x_milli", int(round(1000 * x)))
        _d3_fired("def3.fired.g_milli", int(round(1000 * gp)))
        _d3_fired("def3.fired.e_milli", int(round(1000 * e)))
        _d3_fired("def3.fired.n_obs_x", nx)
        _d3_fired("def3.fired.n_obs_g", ng)
        return reply, -1e18
    else:
        case, reply = "B", {"action": "all_in"}
        e = _d3_eq(cls, x * (1.0 - gp), True)
        v = None if e is None else gp * pot + (1.0 - gp) * (e * final - cost)
    _d3_fired("def3.case" + case)
    if v is None:
        _d3_fired("def3.no_model")
        return None
    if v <= 0:
        _d3_fired("def3.held_rule")
        _d3_fired("def3.held_rule." + case)
        return None
    _d3_fired("def3.fired")
    _d3_fired("def3.fired." + case)
    _d3_fired("def3.fired.x_milli", int(round(1000 * x)))
    _d3_fired("def3.fired.g_milli", int(round(1000 * gp)))
    _d3_fired("def3.fired.e_milli", int(round(1000 * e)))
    _d3_fired("def3.fired.v", int(round(v)))
    _d3_fired("def3.fired.n_obs_x", nx)
    _d3_fired("def3.fired.n_obs_g", ng)
    return reply, v


@feature("ev_def3")
def _ev_def3(state, ctx, base, param):
    if str(param) not in ("v1", "v2") or not isinstance(base, dict):
        return None
    rr_reply, rr_val = None, None
    rr_param = _D3_FLAGS.get("ev_rr4")
    if rr_param is not None:
        _D3_CALLING[0] = True
        try:
            rr_reply = _d3_rr4(state, ctx, base, rr_param)
        finally:
            _D3_CALLING[0] = False
        rr_val = _D3_LAST[0] if rr_reply is not None else None
        if rr_reply is not None and _D3_AUDIT[0] is not None and rr_reply != base and not _D3_AUDIT[0].gate(state, "ev_rr4", base, rr_reply):      # audit coin: rung three withheld
            rr_reply, rr_val = None, None
    try:
        ver2 = str(param) == "v2"
        own = _d3_own(state, base, ver2, rr_param)
        if own is None and _d3c_geometry(state) is not None:
            own = _d3_case_c(state, base, ver2)
    except Exception:
        own = None
    if own is not None and _D3_AUDIT[0] is not None and own[0] != base and not _D3_AUDIT[0].gate(state, "ev_def3", base, own[0], rr_reply is not None):      # audit coin: the defences' own rules withheld
        own = None
    if own is None:
        return rr_reply
    reply, v = own
    if rr_reply is None:
        return reply
    _d3_fired("def3.also")
    if rr_val is not None and rr_val > v:                 # v2's case B2 carries a sentinel: rung three's reply, when it fires, is the same kind of raise and wins
        _d3_fired("def3.rr4_wins")
        return rr_reply
    return reply
