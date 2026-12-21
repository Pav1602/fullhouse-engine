"""ev_hold (holding ground against a re-raise-back). Build flag `ev_hold=<on|off>` (needs `--live-model`).

Trigger (keymap.hold_geometry): preflop; the only non-fold actions of the hand are three raises: an opponent Y's open, our re-raise, Y's re-raise back; nobody called; everybody else folded; we owe chips; the base reply is FOLD.
Rule:
  f = Y's raise share when its own open is re-raised, from the same record rung one reads its fold rate from (key pf_own_vs_rr1, all regimes summed), shrunk as rung one shrinks:
      f = (raises + m * C) / (answers + C), C = ev_tables.C_PRIOR, m = the raise share of the model's population prior for that key (the fitted field, the pool the ghost field is drawn from).
  R = the strongest f share of starting hands in the fixed order of all-in equity against a random hand (s9/ev_hold_tables.py).
  e = our hand's all-in equity against R, read from the offline table (169 classes by a grid of f; linear in f between grid points, clipped to its ends; method and error in results/experiments/ev3/make_hold_table.py).
  Shove (all-in; a call when Y is all-in) iff e * final_pot > chips we would still have to put in, final_pot = dead money + 2 * effective stack, dead money = pot now minus our bet minus Y's bet,
  effective stack = the smaller of the two total stacks (stack + bet this street); chips still to put in = effective stack minus our bet. No fold-equity term: it assumes Y always calls the shove. No dial.
Otherwise the base decision stands.
Value `v2` (hold v2): the same rule with the range cut to x = f * o, where o = Y's open-raise share for the position it opened from (model key pf_first_b<players behind Y when it opened, capped at 4>, same record the model fits for first-in raising, shrunk toward the population prior's raise share
  with the same C_PRIOR; unobserved or Y opened from the big blind: no action), because f is a share of Y's opens and the hands Y raises back with are at best its strongest f*o of all hands; e is read from s9/ev_hold_tables2.py (card removal, grid 0.005 to 1.0).
Debug counters (`hold.*`): trig, base.<action>, no_model, no_table, held_rule, fired, fired.call, fired.f_milli, fired.e_milli, fired.n_obs, f_milli.
"""
from s9.features import feature, _int, _VALUE_CHECKS as _HD_VALUE_CHECKS
from s9.counters import fired as _hd_fired
from s9.keymap import hold_geometry as _hd_geometry
from s9.obs import model_key as _hd_model_key, regime as _hd_regime
from s9.ev_tables import C_PRIOR as _HD_C
from s9.ev_hold_tables import HOLD_GRID as _HD_GRID, HOLD_EQ as _HD_EQ
from s9.ev_hold_tables2 import HOLD2_GRID as _HD2_GRID, HOLD2_EQ as _HD2_EQ
try:
    from s9.live import LIVE as _HD_LIVE
except ImportError:
    _HD_LIVE = None

_HD_RANKS = "AKQJT98765432"


def _check_hd(value):
    if str(value) not in ("on", "off", "v2"):
        raise ValueError("ev_hold value must be on, off or v2, got %r" % value)


_HD_VALUE_CHECKS["ev_hold"] = _check_hd


def _hd_class(cards):
    a, b = str(cards[0]), str(cards[1])
    if a[0] not in _HD_RANKS or b[0] not in _HD_RANKS:
        return None
    if _HD_RANKS.index(a[0]) > _HD_RANKS.index(b[0]):
        a, b = b, a
    if a[0] == b[0]:
        return a[0] + b[0]
    return a[0] + b[0] + ("s" if a[1] == b[1] else "o")


def _hd_eq(cls, f, v2=False):
    row = (_HD2_EQ if v2 else _HD_EQ).get(cls)
    if row is None:
        return None
    g = _HD2_GRID if v2 else _HD_GRID
    if f <= g[0]:
        return row[0]
    if f >= g[-1]:
        return row[-1]
    for i in range(1, len(g)):
        if f <= g[i]:
            t = (f - g[i - 1]) / (g[i] - g[i - 1])
            return row[i - 1] + t * (row[i] - row[i - 1])
    return row[-1]


def _hd_open_key(state, y):
    """Model key of Y's open: pf_first_b<k>, k = players still to act behind Y when it opened (capped at 4), as obs.py counts them; None when Y opened from the big blind or the log does not show it."""
    try:
        blinds = ("small_blind", "big_blind", "post_sb", "post_bb", "ante")
        acts = [a for a in (state.get("action_log") or []) if a.get("action") not in blinds]
        j = next(i for i, a in enumerate(acts) if a.get("action") in ("raise", "all_in"))
        if acts[j].get("seat") != y.get("seat"):
            return None
        before = {a.get("seat") for a in acts[:j]}
        alive = [p for p in (state.get("players") or []) if p.get("state") != "busted"]
        behind = len(alive) - 1 - len(before)
        if behind < 1:
            return None
        return _hd_model_key("pf_first_b%d" % min(behind, 4), False, "")
    except Exception:
        return None


def _hd_f(L, bot, key):
    """(f, answers seen): Y's raise share facing a re-raise of its own open, shrunk toward the population prior's raise share; None when unknown."""
    mm = L.model
    i0 = mm.kidx.get(key)
    if i0 is None:
        return None
    base = key.split("|", 1)[0]
    st = mm.state.get(bot)
    raises = tot = 0.0
    if st:
        for k, i in mm.kidx.items():
            if k.split("|", 1)[0] == base:
                K = int(mm.nout[i])
                raises += float(st["n"][i, 2])
                tot += float(sum(float(x) for x in st["n"][i, :K]))
    a = mm.alpha[i0, :int(mm.nout[i0]), mm.names.index("unknown")]
    m = float(a[2]) / float(a.sum())
    return (raises + m * _HD_C) / (tot + _HD_C), int(round(tot))


@feature("ev_hold")
def _ev_hold(state, ctx, base, param):
    if str(param) == "off" or not isinstance(base, dict):
        return None
    g = _hd_geometry(state)
    if g is None:
        return None
    ba = base.get("action")
    cards = state.get("your_cards") or []
    if len(cards) != 2:
        return None
    _hd_fired("hold.trig")
    _hd_fired("hold.base." + str(ba))
    if ba != "fold":
        return None
    stack, bet, owed = _int(state.get("your_stack")), _int(state.get("your_bet_this_street")), _int(state.get("amount_owed"))
    y = g["y"]
    if owed <= 0 or stack <= 0:
        return None
    L = _HD_LIVE
    if L is None or not L._ok():
        _hd_fired("hold.no_model")
        return None
    r = _hd_f(L, y.get("bot_id"), _hd_model_key("pf_own_vs_rr1", False, _hd_regime(g["n_players"])))
    cls = _hd_class(cards)
    if r is None or cls is None:
        _hd_fired("hold.no_model")
        return None
    f, nobs = r
    v2 = str(param) == "v2"
    x = f
    if v2:
        ok = _hd_open_key(state, y)
        ro = _hd_f(L, y.get("bot_id"), ok) if ok else None
        if ro is None:
            _hd_fired("hold.no_open")
            return None
        o, nobs_o = ro
        x = f * o
        _hd_fired("hold.v2.x_milli", int(round(1000 * x)))
    e = _hd_eq(cls, x, v2)
    if e is None:
        _hd_fired("hold.no_table")
        return None
    _hd_fired("hold.f_milli", int(round(1000 * f)))
    y_bet = _int(y.get("bet_this_street"))
    y_total = _int(y.get("stack")) + y_bet
    mine = stack + bet
    eff = min(mine, y_total)
    dead = _int(state.get("pot")) - bet - y_bet
    final = dead + 2 * eff
    cost = eff - bet
    if cost <= 0 or not (e * final > cost):
        _hd_fired("hold.held_rule")
        return None
    _hd_fired("hold.fired")
    _hd_fired("hold.fired.f_milli", int(round(1000 * f)))
    _hd_fired("hold.fired.e_milli", int(round(1000 * e)))
    _hd_fired("hold.fired.n_obs", nobs)
    if not v2:                                       # shadow of v2 for the record (counters only, no effect on the reply)
        try:
            ok_ = _hd_open_key(state, y)
            ro_ = _hd_f(L, y.get("bot_id"), ok_) if ok_ else None
            if ro_ is not None:
                x_ = f * ro_[0]
                e_ = _hd_eq(cls, x_, True)
                _hd_fired("hold.shadow.o_milli", int(round(1000 * ro_[0])))
                _hd_fired("hold.shadow.x_milli", int(round(1000 * x_)))
                _hd_fired("hold.shadow.e_milli", int(round(1000 * e_)))
                _hd_fired("hold.shadow.n_obs_open", ro_[1])
                if e_ * final > cost:
                    _hd_fired("hold.shadow.v2_shoves")
        except Exception:
            pass
    if v2:
        _hd_fired("hold.fired.o_milli", int(round(1000 * o)))
        _hd_fired("hold.fired.x_milli", int(round(1000 * x)))
        _hd_fired("hold.fired.n_obs_open", nobs_o)
    if y.get("is_all_in"):
        _hd_fired("hold.fired.call")
        return {"action": "call"}
    return {"action": "all_in"}
