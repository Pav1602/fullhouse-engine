"""ev_rr4 (rung three of the EV engine): re-raise BACK. Build flag `ev_rr4=<size>:<start>` or `off` / `rec` / `probe:<size>` (needs `--live-model`). See docs/season2/notes/ev-engine-v3.md.
  size   min = the minimum legal re-raise;  x22 = 2.2 times the opponent's raise-to amount (never below the minimum legal re-raise).
  start  ind = the starting estimate of q4 is the indifference point of the decision (the q at which the two sides of the inequality are equal);
         str = structural: max(0, 1 - C0 / r), r = the opponent's own measured re-raise frequency (shrunk to the population), C0 = share of all hands with which the base continues
               against a re-raise-back (s9/ev_rr4_tables.py, measured once from the base bot's own decisions by results/experiments/ev3/measure_c0.py).
  off    bundled, never acts.   rec  measurement build: never acts, records the trigger with the base action.   probe:<size>  measurement build: re-raise back at every trigger, any hand.

Trigger (keymap.rr4_geometry): preflop; the hero's only action was a raise (its open, by the base or by the steal rung) and only folds came before it; exactly one opponent X re-raised
over it, nobody called, everybody else folded; the hero owes chips and can raise; X is not all-in and started the hand with at least GUARD_BB big blinds; the base reply is FOLD or CALL.
Action: re-raise to the size above (all-in when the raise-to amount would be more than 40% of the smaller of the two stacks (stack + bet at this decision), or when it is the whole stack); the base plays on.

Rule (as rung one, ev_engine.py): V_fold = table V_fold * pot / ref_win, V_cont = table V_cont * cost / ref_cost, V_call = table V_call (not rescaled), cell = hand group (Chen deciles);
    fire iff q * V_fold + (1 - q) * V_cont > thr,  thr = 0 (base FOLD) or V_call (base CALL; no V_call for the cell: hold).
q = (folds + m * C) / (n + C), C = ev_tables.C_PRIOR (2), folds/n = X's own record of answers to a re-raise that followed ITS OWN re-raise (a 3-bet answered by a 4-bet), counted from every
hand the live model has consumed (whoever made the 4-bet); m = the starting estimate above. With `ind` and no answer observed the value is exactly the indifference point and the rule holds.

Debug counters (`ev4.*`): trig, base.<action>, held_guard, no_model, no_values, held_rule(.fold/.call), fired(.fold/.call), fired.prior / fired.obs, fired.p_milli, fired.n_obs, fired.allin, p_milli, r_milli.
"""
from s9.features import feature, _int, _VALUE_CHECKS as _EV4_VALUE_CHECKS
from s9.counters import fired as _ev4_fired
from s9.keymap import rr4_geometry as _ev4_geometry
from s9.ev_engine import _ev_hand_group as _ev4_group, GUARD_BB as _EV4_GUARD
from s9.ev_tables import C_PRIOR as _EV4_C
from s9.obs import from_tracker_view as _ev4_from_view
try:
    from s9.ev_rr4_tables import RR4_TABLE as _EV4_TABLE, C0 as _EV4_C0
except ImportError:
    _EV4_TABLE, _EV4_C0 = {}, {}
try:
    from s9.live import LIVE as _EV4_LIVE
except ImportError:
    _EV4_LIVE = None

ALLIN_SHARE = 0.4          # re-raise-back above this share of the smaller stack is treated (and played) as all-in
X22 = 2.2
R_PRIOR_C = 5.0            # prior weight of the re-raise frequency (the steal rung's population prior weight)
_EV4_OBS = {}              # opponent bot id -> [folds, answers] to a re-raise that followed its own re-raise (from consumed hands)
_EV4_SEEN = set()
_EV4_SIZES = ("min", "x22")
_EV4_STARTS = ("ind", "str")


def _check_ev4(value):
    v = str(value)
    if v in ("off", "rec"):
        return
    head, _, tail = v.partition(":")
    if head == "probe" and tail in _EV4_SIZES:
        return
    if head in _EV4_SIZES and tail in _EV4_STARTS:
        return
    raise ValueError("ev_rr4 value must be off, rec, probe:<min|x22> or <min|x22>:<ind|str>, got %r" % value)


_EV4_VALUE_CHECKS["ev_rr4"] = _check_ev4


def _ev4_ingest(L):
    """Count, for every opponent, its answers to a 4-bet that followed its own 3-bet, from the hands the live model consumed (each hand once)."""
    tr = getattr(L, "tr", None)
    if tr is None:
        return
    for h in list(getattr(L, "consumed", ())):
        if h in _EV4_SEEN:
            continue
        _EV4_SEEN.add(h)
        try:
            rec = _ev4_from_view(tr.get_hand(h))
        except Exception:
            rec = None
        if not rec:
            continue
        n_raises, own = 0, {}
        for a in rec["actions"]:
            if a["street"] != 0:
                break
            act, bot, owed = a["action"], a["bot_id"], a["to_call"]
            if act == "all_in":
                act = "raise" if a["put_in"] > owed else "call"
            if owed > 0 and bot in own and n_raises == 3 and own[bot] == 2 and act in ("fold", "call", "raise"):
                rec_b = _EV4_OBS.setdefault(bot, [0, 0])
                rec_b[1] += 1
                rec_b[0] += act == "fold"
            if act == "raise":
                n_raises += 1
                own[bot] = n_raises


def _ev4_rate(L, bot):
    """(raises, decisions) of `bot` facing a first raise (all pf_vs_raise keys, all regimes) and the population raise share (unknown-type prior, mean over those keys)."""
    mm = L.model
    st = mm.state.get(bot)
    k_unknown = mm.names.index("unknown")
    raises = tot = 0.0
    pops = []
    for k, i in mm.kidx.items():
        if not k.startswith("pf_vs_raise_"):
            continue
        K = int(mm.nout[i])
        a = mm.alpha[i, :K, k_unknown]
        pops.append(float(a[2]) / float(a.sum()))
        if st:
            raises += float(st["n"][i, 2])
            tot += float(sum(float(x) for x in st["n"][i, :K]))
    return raises, tot, (sum(pops) / len(pops) if pops else 0.15)


def _ev4_values(group, win, cost):
    c = _EV4_TABLE.get(group)
    if c is None:
        return None
    _n, vf, vc, ref_win, ref_cost, vcall = c
    if win <= 0 or cost <= 0 or ref_win <= 0 or ref_cost <= 0:
        return None
    return vf * win / ref_win, vc * cost / ref_cost, vcall


@feature("ev_rr4")
def _ev_rr4(state, ctx, base, param):
    mode = str(param)
    if mode == "off" or not isinstance(base, dict):
        return None
    L = _EV4_LIVE
    if L is not None and L._ok():
        _ev4_ingest(L)                                 # every decision: the tracker drops old hands, so each finished hand is counted as soon as the model has consumed it
    g = _ev4_geometry(state)
    if g is None:
        return None
    stack, bet, owed = _int(state.get("your_stack")), _int(state.get("your_bet_this_street")), _int(state.get("amount_owed"))
    mn = _int(state.get("min_raise_to"))
    mx = stack + bet
    x = g["x"]
    if owed <= 0 or stack <= owed or mx < mn or x.get("is_all_in") or _int(x.get("stack")) <= 0:
        return None
    ba = base.get("action")
    cards = state.get("your_cards") or []
    if len(cards) != 2:
        return None
    _ev4_fired("ev4.trig")
    _ev4_fired("ev4.base." + str(ba))
    head, _, tail = mode.partition(":")
    if mode == "rec":
        return None
    x_to = _int(state.get("current_bet"))
    if head == "probe":
        amt = mn if tail == "min" else max(mn, int(round(X22 * x_to)))
        return {"action": "all_in"} if amt >= mx else {"action": "raise", "amount": int(amt)}
    size, start = head, tail
    if ba not in ("fold", "call"):
        return None
    bb = _int(state.get("big_blind"), 100) or 100
    x_total = _int(x.get("stack")) + _int(x.get("bet_this_street"))
    if x_total < _EV4_GUARD * bb:
        _ev4_fired("ev4.held_guard")
        return None
    if L is None or not L._ok():
        _ev4_fired("ev4.no_model")
        return None
    amt = mn if size == "min" else max(mn, int(round(X22 * x_to)))
    allin = amt >= mx or amt > ALLIN_SHARE * min(mx, x_total)
    if allin:
        amt = mx
        _ev4_fired("ev4.allin")
    group = _ev4_group(cards)
    v = _ev4_values(group, _int(state.get("pot")), amt - bet)
    if v is None:
        _ev4_fired("ev4.no_values")
        return None
    vf, vc, vcall = v
    thr = 0.0
    if ba == "call":
        if vcall is None:
            _ev4_fired("ev4.no_values")
            return None
        thr = vcall
    folds, n = _EV4_OBS.get(x.get("bot_id"), (0, 0))
    if start == "ind":
        if vc >= thr:
            m = 0.0
        elif vf <= thr:
            m = 1.0                                   # never worth it: the estimate cannot matter, keep it a probability
        else:
            m = min(1.0, (thr - vc) / (vf - vc))
    else:
        raises, tot, r0 = _ev4_rate(L, x.get("bot_id"))
        r = (raises + r0 * R_PRIOR_C) / (tot + R_PRIOR_C)
        c0 = _EV4_C0.get(size)
        if c0 is None:
            _ev4_fired("ev4.no_values")
            return None
        m = max(0.0, 1.0 - c0 / r) if r > 0 else 0.0
        _ev4_fired("ev4.r_milli", int(round(1000 * r)))
    q = (folds + m * _EV4_C) / (n + _EV4_C)
    tag = ba
    _ev4_fired("ev4.p_milli", int(round(1000 * q)))
    fire = q * vf + (1.0 - q) * vc > thr
    if start == "ind" and n == 0 and vc < thr < vf:
        fire = False                                  # no answer seen: exactly indifferent, hold
    if not fire:
        _ev4_fired("ev4.held_rule")
        _ev4_fired("ev4.held_rule." + tag)
        return None
    _ev4_fired("ev4.fired")
    _ev4_fired("ev4.fired." + tag)
    _ev4_fired("ev4.fired." + ("obs" if n else "prior"))
    _ev4_fired("ev4.fired.p_milli", int(round(1000 * q)))
    _ev4_fired("ev4.fired.n_obs", n)
    if amt >= mx:
        return {"action": "all_in"}
    return {"action": "raise", "amount": int(amt)}
