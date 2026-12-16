"""ev_steal (rung two of the EV engine): turn some preflop FOLDS into a raise to 2.5 big blinds when everyone still to act folds often enough.
Build flag `ev_steal=<on|v2|off|rec>` (needs `--live-model`). See docs/season2/notes/ev-engine-v2.md and ev-engine-v3.md.

  on   the feature.  off  bundled, never acts.  rec  measurement build: never acts, counts every first-in decision with its base action.
  v2   `on` plus a stop-loss from the table's own record of its steals (docs/season2/notes/ev-engine-v3.md). Every steal this bot fires is followed through the tracker to the end of its
       hand; the record, kept PER RANK (rank = players still to act), is the number of steals n_k and the sum of their chips relative to folding (hand net + blind posted).
       The rule stays the one above and must still fire; in addition the shrinkage blend of the record and the rule's own value for this decision must be positive:
         E  = Q * V_fold + (1 - Q) * V_cont                     (the rule's value of this steal)
         V' = (sum of own outcomes at this rank + STEAL_C * E) / (n_k + STEAL_C)          fire iff E > 0 and V' > 0
       Only the existing prior weight STEAL_C is used. With no resolved steal at the rank V' = E, so the replies are exactly `on`; the record can only remove steals, never add one.
  v3   `on` with two corrections (docs/season2/notes/ev-formula-audit.md, findings 3 and 6); the rule, the trigger, the size and the prior weight are unchanged:
         values  s9/ev_steal_tables3.py (results/experiments/ev2/make_steal_tables3.py): V_cont of the reference population pooled to the rank, house cells shrunk to the rank mean by their
                 standard error. No cell has V_cont >= 0 any more, so no cell fires at any Q.
         Q       the small blind and the big blind are read from their own keys lv_vs_raise_<sb|bb>_<late|early> (s9/lv_keys.py; prior = that key's population mean, weight STEAL_C) in place
                 of the key both blinds share; a player outside the blinds as before. A model without the split key falls back to the shared key for that player.
       Counters: evs.v3 (decisions valued), evs.v3.split (blind factors read from a split key), evs.v3.newfire / evs.v3.newhold (v3 fires / holds where `on`'s table and keys would not).

Trigger (on): preflop; every player before the hero folded and the hero has not acted (s9.keymap.steal_geometry); the hero owes chips (so not a
big blind with the option) and can raise; the base decision is FOLD. A base RAISE is left alone (the crude probe shows a size change only). A base
CALL (limp or blind completion) is counted (`evs.base.call`) and held: the value table of a limp is empty because the base never does it here.
Action: raise to 2.5 big blinds (all-in when that is the whole stack; held when the stack is under 2.5 big blinds); then the base plays on.

Rule, by measured values per cell (hand group = Chen deciles as ev_engine, rank = players still to act), chips relative to folding so V_base = 0:
    fire iff  Q * V_fold + (1 - Q) * V_cont > 0
Q = product over the players still to act of their fold probability facing a first-in raise: LIVE.predict(bot, key, mode="shrink", m=<population mean
of that key>, c=5) with the keys of s9.keymap.steal_answer_keys (the ordinary prior: this response is seen constantly in others' hands).
Guard: a player still to act that started the hand with under STEAL_GUARD_BB big blinds (or is all-in already) holds the steal (the crude probe's
all-fold share falls below that size only).

Debug counters (`evs.*`): first_in, base.<action>, opp, held_guard, held_short, no_model, held_rule, fired, fired.rank<k>, fired.<hand bucket h1_50,
h51_200, h201_400>, q_milli (sum of 1000*Q over every decision where Q was computed), fired.q_milli, fired.n_obs (sum over responders of answers seen), fired.n_resp (responders), fired.prior (every responder
unseen), opp.<hand bucket>.
"""
from s9.features import feature, _int, _VALUE_CHECKS as _EVS_VALUE_CHECKS
from s9.counters import fired as _evs_fired
from s9.keymap import steal_geometry as _evs_geometry, steal_answer_keys as _evs_answer_keys
from s9.ev_engine import _ev_hand_group as _evs_group, _ev_scale as _evs_scale
from s9.ev_steal_tables import STEAL_TABLE as _EVS_TABLE, STEAL_V_LIMP as _EVS_V_LIMP, STEAL_GUARD_BB as _EVS_GUARD
from s9.keymap import steal_answer_keys_split as _evs_answer_keys3
try:
    from s9.ev_steal_tables3 import STEAL_TABLE3 as _EVS_TABLE3
except ImportError:
    _EVS_TABLE3 = None
try:
    from s9.live import LIVE as _EVS_LIVE
except ImportError:
    _EVS_LIVE = None

STEAL_TO_BB = 2.5
STEAL_C = 5.0                  # population prior total (answers)
_EVS_BUCKETS = ((50, "h1_50"), (200, "h51_200"), (400, "h201_400"))
_EVS_POP = {}
_EVS_REC = {}                                                    # rank -> {"tries", "allfold", "sum_rel"}: the table's own record of this bot's steals (v2)
_EVS_PENDING = {}                                                # hand number -> {"vcont": table V_cont of the cell, "hand": number of the request's hand} awaiting its result
_EVS_PENDING_MAX_AGE = 40                                        # hands: a steal whose hand the tracker cannot resolve by then is dropped (counted)


def _check_evs(value):
    if str(value) not in ("on", "v2", "v3", "off", "rec"):
        raise ValueError("ev_steal value must be on, v2, v3, off or rec, got %r" % value)


_EVS_VALUE_CHECKS["ev_steal"] = _check_evs


def _evs_pop_fold(m, key):
    """Population fold rate of a key: the model's 'unknown' type prior (as LIVE.predict_pooled uses it)."""
    v = _EVS_POP.get(key)
    if v is None:
        i = m.kidx[key]
        K = int(m.nout[i])
        a = m.alpha[i, :K, m.names.index("unknown")]
        v = float(a[0]) / float(a.sum())
        _EVS_POP[key] = v
    return v


def _evs_q(player_key):
    """(q, answers seen) for one player still to act; None when the model is off or does not know the key."""
    L = _EVS_LIVE
    if L is None or not L._ok():
        return None
    bot, key = player_key
    if key not in L.model.kidx:
        return None
    r = L.predict(bot, key, mode="shrink", m=_evs_pop_fold(L.model, key), c=STEAL_C)
    if r is None:
        return None
    return r[0][0], r[1]


def _evs_bucket(state):
    try:
        h = int(str(state.get("hand_id")).rsplit("_h", 1)[1])
    except Exception:
        return None
    for hi, name in _EVS_BUCKETS:
        if h < hi:
            return name
    return None


def _evs_hand_num(state):
    try:
        return int(str(state.get("hand_id")).rsplit("_h", 1)[1])
    except Exception:
        return None


def _evs_resolve(cur):
    """Fold the finished steals into the record: all-fold or not, and the chips of the hand relative to folding (net + the blind posted). `cur` = current hand number."""
    L = _EVS_LIVE
    if not _EVS_PENDING or L is None or getattr(L, "tr", None) is None:
        return
    me = getattr(L, "me", None)
    for h in sorted(_EVS_PENDING):
        pend = _EVS_PENDING[h]
        try:
            v = L.tr.get_hand(h)
        except Exception:
            v = None
        if v is not None and v.get("complete") and not v.get("ambiguous_actions") and me is not None and (v.get("net") or {}).get(me) is not None:
            acts = [a for a in v.get("actions", []) if a.get("street") == "preflop"]
            k = next((i for i, a in enumerate(acts) if a.get("bot_id") == me and a.get("action") in ("raise", "all_in")), None)
            if k is not None and all(a.get("action") == "fold" for a in acts[:k]):
                after = acts[k + 1:]
                allfold = bool(after) and all(a.get("action") == "fold" and a.get("bot_id") != me for a in after)
                posted = sum(b.get("amount", 0) for b in v.get("blinds", []) if b.get("bot_id") == me)
                rel = float(v["net"][me]) + posted
                rk = _EVS_REC.setdefault(pend["rank"], {"tries": 0, "allfold": 0, "sum_rel": 0.0})
                rk["tries"] += 1
                rk["sum_rel"] += rel
                _evs_fired("evs.v2.tries")
                _evs_fired("evs.v2.rel", int(round(rel)))
                _evs_fired("evs.v2.pred", int(round(pend["ev"])))
                if allfold:
                    rk["allfold"] += 1
                    _evs_fired("evs.v2.allfold")
            else:
                _evs_fired("evs.v2.unmatched")
            del _EVS_PENDING[h]
        elif cur is not None and cur - h > _EVS_PENDING_MAX_AGE:
            _evs_fired("evs.v2.dropped")
            del _EVS_PENDING[h]


@feature("ev_steal")
def _ev_steal(state, ctx, base, param):
    mode = str(param)
    if mode == "off" or not isinstance(base, dict):
        return None
    v3 = mode == "v3"
    if v3 and _EVS_TABLE3 is None:
        return None
    if mode == "v2":
        try:
            _evs_resolve(_evs_hand_num(state))
        except Exception:
            _evs_fired("evs.v2.error")
    g = _evs_geometry(state)
    owed = _int(state.get("amount_owed"))
    if g is None or owed <= 0:
        return None
    ba = base.get("action")
    _evs_fired("evs.first_in")
    _evs_fired("evs.base." + str(ba))
    if mode == "rec" or ba not in ("fold", "call"):
        return None
    stack, bet, mn = _int(state.get("your_stack")), _int(state.get("your_bet_this_street")), _int(state.get("min_raise_to"))
    mx = stack + bet
    bb = _int(state.get("big_blind"), 100) or 100
    cards = state.get("your_cards") or []
    if stack <= owed or mx < mn or len(cards) != 2:
        return None
    hb = _evs_bucket(state)
    _evs_fired("evs.opp")
    if hb:
        _evs_fired("evs.opp." + hb)
    amt = max(mn, int(STEAL_TO_BB * bb))
    if mx < int(STEAL_TO_BB * bb):
        _evs_fired("evs.held_short")
        return None
    for p in g["behind"]:
        if p.get("is_all_in") or _int(p.get("stack")) + _int(p.get("bet_this_street")) < _EVS_GUARD * bb:
            _evs_fired("evs.held_guard")
            return None
    keys = _evs_answer_keys(state)
    qs = [_evs_q(k) for k in keys] if len(keys) == len(g["behind"]) else [None]
    if any(x is None for x in qs):
        _evs_fired("evs.no_model")
        return None
    q_old = None
    if v3:                                               # finding 6: each blind from its own seat's key; the shared key's product is kept for the counters
        q_old = 1.0
        for q, n in qs:
            q_old *= q
        k3 = _evs_answer_keys3(state)
        if len(k3) == len(keys):
            kidx = _EVS_LIVE.model.kidx
            keys = [(b, k if k in kidx else pk) for b, k, pk in k3]
            _evs_fired("evs.v3.split", sum(1 for b, k, pk in k3 if k != pk and k in kidx))
            qs = [_evs_q(k) for k in keys]
            if any(x is None for x in qs):
                _evs_fired("evs.no_model")
                return None
    Q, nobs = 1.0, 0
    for q, n in qs:
        Q *= q
        nobs += n
    _evs_fired("evs.q_milli", int(round(1000 * Q)))
    cell = (_EVS_TABLE3 if v3 else _EVS_TABLE).get((_evs_group(cards), g["rank"]))
    if cell is None:
        _evs_fired("evs.held_rule")
        return None
    v_base = 0.0
    if ba == "call":                      # the base's own limp or completion: its measured value, none exists (held)
        v_base = _EVS_V_LIMP.get((_evs_group(cards), g["rank"]))
        if v_base is None:
            _evs_fired("evs.held_rule")
            return None
        v_base = v_base * _evs_scale(state)
    e_val = (Q * cell[1] + (1.0 - Q) * cell[2]) * _evs_scale(state)
    if v3:                                               # what `on` decides here: its table, the shared blind key (counters only)
        _evs_fired("evs.v3")
        oc = _EVS_TABLE.get((_evs_group(cards), g["rank"]))
        o_fire = oc is not None and (q_old * oc[1] + (1.0 - q_old) * oc[2]) * _evs_scale(state) > v_base
        if (e_val > v_base) != o_fire:
            _evs_fired("evs.v3.newfire" if e_val > v_base else "evs.v3.newhold")
    if e_val <= v_base:
        _evs_fired("evs.held_rule")
        return None
    if mode == "v2":
        rk = _EVS_REC.get(g["rank"]) or {"tries": 0, "allfold": 0, "sum_rel": 0.0}
        v_hat = (rk["sum_rel"] + STEAL_C * (e_val - v_base)) / (rk["tries"] + STEAL_C)
        _evs_fired("evs.v2.opp")
        if v_hat <= 0.0:
            _evs_fired("evs.v2.held_by_record")
            _evs_fired("evs.held_rule")
            return None
        hnum = _evs_hand_num(state)
        if hnum is not None:
            _EVS_PENDING[hnum] = {"ev": e_val, "rank": g["rank"]}
    _evs_fired("evs.fired")
    _evs_fired("evs.fired.rank%d" % g["rank"])
    if hb:
        _evs_fired("evs.fired." + hb)
    _evs_fired("evs.fired.q_milli", int(round(1000 * Q)))
    _evs_fired("evs.fired.n_obs", nobs)
    _evs_fired("evs.fired.n_resp", len(qs))
    if nobs == 0:
        _evs_fired("evs.fired.prior")
    for i, (q, n) in enumerate(qs):                      # diagnostic counters (debug builds only): per responder, evidence behind each factor and the key it was filed under
        _evs_fired("evs.dx.r%d.n" % i, n)
        _evs_fired("evs.dx.r%d.q_milli" % i, int(round(1000 * q)))
        _evs_fired("evs.dx.key." + keys[i][1].split("|")[0])
    if amt >= mx:
        return {"action": "all_in"}
    return {"action": "raise", "amount": int(amt)}
