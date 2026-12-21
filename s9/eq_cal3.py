"""eq_cal=both / bothq (veto_calls first) / veto_tip / veto_tipq (veto first): everything eq_cal=veto_calls does, plus a call side read against THIS bettor. After the flop, facing a bet, when the
base folds and the decision is not stack-risk, call if e >= price (owed / pot after calling). Margin 0. Never raises; never changes an
action that is not a fold; a fold made by the veto itself is left alone. Bundled only with `eq_cal=both` (tools/bundle.py); s9/eq_cal.py
and its table are unchanged. Notes: docs/season2/notes/eq-cal-v1.md. Tables: s9/eq_cal3_tables.py (results/experiments/eqcal/mix.py).

Stack-risk: calling would take hero's chips in this hand past a quarter of the hand-start stack (inv0 + owed > 0.25 x S0), the veto's
own quarter-stack test; there the call side does nothing and behaviour is veto_calls.

Mixture. Spot S of the bet: 0 flop bet by the preflop raiser, 1 flop bet by anyone else, 2 turn bet after a checked flop, 3 turn bet after
a flop bet, 4 river bet after a checked turn, 5 river bet after a turn bet. Size class z (cumulative): the bet is at least 1/3, 2/3 or 1
pot (chips it adds / pot before it); the largest class it reaches is used. v = the field's frequency of such a bet given the opportunity
(EQC3_V). f = this bettor's frequency, every opportunity the tracker shows in earlier hands of the match (all pots), shrunk to v with the
bot's prior weight (ev_tables.C_PRIOR): f = (bets + C v) / (opportunities + C). An opportunity = acting on a street before anyone bet.
  e_v = calibrated true equity at the base's folds facing a bet (EQC3_EV: raw-equity band, street, bet size band, heads-up/multiway).
  e_a = calibrated true equity at hero's decisions after an opponent checked (EQC3_EA: raw-equity band, street, heads-up/multiway).
  f <= v: e = e_v; else (both, ev9a) e = (v/f) e_v + (1 - v/f) e_a, or (bothq, ev9b) e = e_v + (1 - v/f) q (e_a - e_v),
  q = (f - v) / (1 - v) (the extra bets are the best checked hands first). See eqc3_mix.
  The mixture is used when the bet is the only bet or raise on the street and reaches a third of the pot; otherwise e = e_v.
Raw equity: hero's equity against one random hand on this board, 600 deals from a generator seeded by the cards (eqc3_raw; deterministic).

Design A (veto_tip, veto_tipq; ev9d, ev9c): everything eq_cal=veto does (trims included), then the call side calls only when the static
value says fold and this bettor's frequency tips it: e_v < price <= e, with e from the plain (veto_tip) or corrected (veto_tipq) mixture.
Where e_v >= price the base's fold stands.

Plan (veto_plan; ev9e): everything eq_cal=veto does, then at every non-stack-risk base fold facing a bet after the flop: e from the
corrected mixture (bothq); on the flop and turn call if e >= price2 = (1 - b) price + b (c1 + c2) / (P1 + 2 c2), c2 = the same pot
fraction bet again on the next street (capped at the stack left), b = the bettor's re-bet frequency after being called (eqc3_rebet_hand,
earlier hands of the match) shrunk to the field rate EQC3_REBET with weight C_PRIOR; on the river call if e >= price. Applies again at
every later decision; no state is kept within the hand.

On import this module re-binds the registered `eq_cal` feature in place (same priority) to a dispatcher: `both` runs here, every other
value runs the original eq_cal function unchanged; the flag check accepts `both` as well.

Debug counters: as veto_calls, plus eqc3.cand (base folds in scope), eqc3.risk (skipped as stack-risk), eqc3.mix (the mixture applied),
eqc3.call.<street> (calls added), eqc3.e_milli / eqc3.price_milli / eqc3.raw_milli (at candidates), eqc3.fv_milli (f/v x 1000 where
mixed), eqc3.spot.<S>, eqc3.hands (hands counted), eqc3.view_bad.
"""
import random as _eqc3_random
from s9.features import _AUDIT_HOOK as _EQC3_AUDIT, _int, _REGISTRY as _EQC3_REGISTRY, _VALUE_CHECKS as _EQC3_VALUE_CHECKS
from s9.counters import fired as _eqc3_fired
from s9.eq_cal import eqc_aggressive, _eqc_view, _check_eqc, EQC_STREETS, EQC_QUARTER
from s9.eq_cal import _EQC_LIVE as _EQC3_LIVE
try:
    import eval7 as _eqc3_eval7
except ImportError:
    _eqc3_eval7 = None
try:
    from s9.ev_tables import C_PRIOR as _EQC3_C
except ImportError:
    _EQC3_C = 2.0
try:
    from s9.eq_cal3_tables import EQC3_V as _EQC3_V, EQC3_EV as _EQC3_EV, EQC3_EA as _EQC3_EA
except ImportError:
    _EQC3_V = _EQC3_EV = _EQC3_EA = None
try:
    from s9.eq_cal3_tables import EQC3_REBET as _EQC3_REBET
except ImportError:
    _EQC3_REBET = None

EQC3_Z = (1.0 / 3.0, 2.0 / 3.0, 1.0)
EQC3_FORMS = ("both", "bothq", "veto_tip", "veto_tipq", "veto_plan")
EQC3_MIX_OF = {"veto_tip": "both", "veto_tipq": "bothq", "veto_plan": "bothq"}     # which mixture each value uses
EQC3_TIP_FORMS = ("veto_tip", "veto_tipq")
EQC3_PLAN_FORMS = ("veto_plan",)
EQC3_BASE_OF = {"veto_tip": "veto", "veto_tipq": "veto", "veto_plan": "veto"}     # the eq_cal value run first (default veto_calls)
_EQC3_RB = {}           # bot_id -> [chances, re-bets]: called after the last bet of a flop/turn street, then acted first-bet-or-raise on the next
EQC3_NRAW = 10
EQC3_NSIZE = 3
EQC3_NDEAL = 600
EQC3_RANKS = "23456789TJQKA"
EQC3_SUITS = "shdc"
_EQC3_CNT = {}          # bot_id -> [[opportunities, bets >= 1/3, >= 2/3, >= 1] for each spot S]
_EQC3_SEEN = set()
_EQC3_GIVE_UP = 8


# ---------------------------------------------------------------------------------------------------- pure pieces
def eqc3_raw(hole, board):
    """Hero's equity against one random hand on this board: EQC3_NDEAL deals, generator seeded by the cards. None without eval7."""
    if _eqc3_eval7 is None:
        return None
    seed = 0
    for c in list(hole) + list(board):
        seed = seed * 53 + EQC3_RANKS.index(c[0]) * 4 + EQC3_SUITS.index(c[1]) + 1
    rng = _eqc3_random.Random(seed)
    E = _eqc3_eval7
    used = set(hole) | set(board)
    deck = [E.Card(r + s) for r in EQC3_RANKS for s in EQC3_SUITS if (r + s) not in used]
    h = [E.Card(c) for c in hole]
    b = [E.Card(c) for c in board]
    need = 5 - len(b)
    tot = 0.0
    for _ in range(EQC3_NDEAL):
        smp = rng.sample(deck, 2 + need)
        bb = b + smp[2:]
        x, y = E.evaluate(h + bb), E.evaluate(smp[:2] + bb)
        tot += 1.0 if x > y else (0.5 if x == y else 0.0)
    return tot / EQC3_NDEAL


def eqc3_raw_band(x):
    return min(EQC3_NRAW - 1, max(0, int((0.5 if x is None else x) * EQC3_NRAW)))


def eqc3_size_band(ratio):
    return 0 if ratio <= 0.5 else (1 if ratio <= 1.0 else 2)


def eqc3_zclass(ratio):
    z = -1
    for i, t in enumerate(EQC3_Z):
        if ratio >= t - 1e-9:
            z = i
    return z


def eqc3_scan(actions, blinds_total):
    """Walk one hand's actions (tracker dicts: street, bot_id, action, put_in, to_call, pot_before; blinds not included; pot_before
    is used when present, else a running pot from blinds_total).
    -> list of (index, bot, S, is_bet, ratio): one entry per opportunity (an action on a street before anyone bet on it);
    is_bet = that action is the street's first bet or raise, ratio = its chips / pot before it."""
    out = []
    pot = blinds_total
    pf_raiser = None
    street_bet = {}
    cur = None
    for i, a in enumerate(actions):
        st = a.get("street")
        if st != cur:
            cur = st
        aggr = a.get("action") != "fold" and eqc_aggressive(a.get("action"), a.get("put_in"), a.get("to_call"))
        put = max(0, _int(a.get("put_in")))
        if st == "preflop":
            if aggr:
                pf_raiser = a.get("bot_id")
        elif st in EQC_STREETS and not street_bet.get(st):
            if st == "flop":
                S = 0 if (pf_raiser is not None and a.get("bot_id") == pf_raiser) else 1
            elif st == "turn":
                S = 3 if street_bet.get("flop") else 2
            else:
                S = 5 if street_bet.get("turn") else 4
            pb = a.get("pot_before")
            pb = pot if pb is None else _int(pb)
            out.append((i, a.get("bot_id"), S, aggr, (put / float(max(1, pb))) if aggr else 0.0))
            if aggr:
                street_bet[st] = True
        if a.get("action") != "fold":
            pot += put
    return out


def eqc3_count_hand(actions, blinds_total, cnt):
    for i, bot, S, is_bet, ratio in eqc3_scan(actions, blinds_total):
        rec = cnt.get(bot)
        if rec is None:
            rec = cnt[bot] = [[0, 0, 0, 0] for _ in range(6)]
        rec[S][0] += 1
        if is_bet:
            for z in range(eqc3_zclass(ratio) + 1):
                rec[S][1 + z] += 1


def eqc3_facing(actions, blinds_total, street, me):
    """(bettor, S, ratio) when the only bet or raise on `street` so far is one opponent's bet; else None."""
    bets = [x for x in eqc3_scan(actions, blinds_total) if x[3] and actions[x[0]].get("street") == street]
    aggr_on_street = [a for a in actions if a.get("street") == street and a.get("action") != "fold"
                      and eqc_aggressive(a.get("action"), a.get("put_in"), a.get("to_call"))]
    if len(bets) != 1 or len(aggr_on_street) != 1 or bets[0][1] == me:
        return None
    return bets[0][1], bets[0][2], bets[0][4]


def eqc3_rebet_hand(actions):
    """[(bot, re-bet?)] for one hand's tracker actions: on the flop and turn, the street's last bet or raise was called (a call after it,
    no raise after it), and the bettor acted on the next street: a chance; a re-bet if that first action was a bet or raise."""
    out = []
    for st, nx in (("flop", "turn"), ("turn", "river")):
        on = [a for a in actions if a.get("street") == st]
        ag = [i for i, a in enumerate(on) if a.get("action") != "fold" and eqc_aggressive(a.get("action"), a.get("put_in"), a.get("to_call"))]
        if not ag:
            continue
        b = on[ag[-1]].get("bot_id")
        if not any(a.get("action") == "call" for a in on[ag[-1] + 1:]):
            continue
        mine = [a for a in actions if a.get("street") == nx and a.get("bot_id") == b]
        if mine:
            a = mine[0]
            out.append((b, a.get("action") != "fold" and eqc_aggressive(a.get("action"), a.get("put_in"), a.get("to_call"))))
    return out


def eqc3_last_aggressor(actions, street, me):
    b = None
    for a in actions:
        if a.get("street") == street and a.get("bot_id") != me and a.get("action") != "fold" \
                and eqc_aggressive(a.get("action"), a.get("put_in"), a.get("to_call")):
            b = a.get("bot_id")
    return b


def eqc3_price2(owed_full, owed, stack, pot, b):
    """Two-bet price: (1 - b) price + b (c1 + c2) / (P1 + 2 c2); c2 = the same pot fraction on the next street, capped at the stack left."""
    pe = pot - (owed_full - owed)
    price = owed / float(pe + owed)
    r = owed_full / float(max(1, pot - owed_full))
    P1 = pe + owed
    c2 = min(r * P1, max(0, stack - owed))
    return (1.0 - b) * price + b * (owed + c2) / float(P1 + 2 * c2), price


def eqc3_mix(e_v, e_a, v, bets, opps, c, form="both"):
    """-> (e, f). f = (bets + c v) / (opps + c). f <= v: e = e_v. Else
      both  (ev9a): e = (v/f) e_v + (1 - v/f) e_a: the extra bets are the field's checking hands, all alike.
      bothq (ev9b): e = e_v + (1 - v/f) q (e_a - e_v), q = (f - v) / (1 - v): the extra bets come from the best of the hands the field
                    would check first, so equity against them starts at e_v and reaches e_a's level only as f approaches 1.
    At f = 1 both give v e_v + (1 - v) e_a."""
    f = (bets + c * v) / (opps + c) if (opps + c) > 0 else v
    if f <= v or f <= 0:
        return e_v, f
    w = v / f
    if form == "bothq":
        if v >= 1.0:
            return e_v, f
        q = min(1.0, (f - v) / (1.0 - v))
        return e_v + (1.0 - w) * q * (e_a - e_v), f
    return w * e_v + (1.0 - w) * e_a, f


def eqc3_ev_index(rawb, street_i, size_b, multi):
    return ((rawb * 3 + street_i) * EQC3_NSIZE + size_b) * 2 + (1 if multi else 0)


def eqc3_ea_index(rawb, street_i, multi):
    return (rawb * 3 + street_i) * 2 + (1 if multi else 0)


def eqc3_decide(state, base, actions, blinds_total, me, S0, inv0, cnt, tabs=None, c=None, raw=None, form="both", rb_cnt=None, rebet0=None):
    """The call side on one request whose base action is a fold. -> (override or None, info or None). Pure (raw computed if None)."""
    V, EV, EA = tabs if tabs is not None else (_EQC3_V, _EQC3_EV, _EQC3_EA)
    c = _EQC3_C if c is None else c
    street = state.get("street")
    owed_full, stack, pot = _int(state.get("amount_owed")), _int(state.get("your_stack")), _int(state.get("pot"))
    if street not in EQC_STREETS or owed_full <= 0 or stack <= 0 or not isinstance(base, dict) or base.get("action") != "fold" or EV is None:
        return None, None
    owed = min(owed_full, stack)
    if inv0 + owed > EQC_QUARTER * S0:
        return None, {"risk": True}
    players = state.get("players") or []
    me_seat = state.get("seat_to_act")
    live = [p for p in players if p.get("seat") != me_seat and not p.get("is_folded") and p.get("state") not in ("busted", "folded")]
    multi = len(live) > 1
    if raw is None:
        raw = eqc3_raw(state.get("your_cards") or [], state.get("community_cards") or [])
    rb, si = eqc3_raw_band(raw), EQC_STREETS.index(street)
    e_v = EV[eqc3_ev_index(rb, si, eqc3_size_band(owed_full / float(max(1, pot - owed_full))), multi)] / 1000.0
    e, f, v, S, mixed = e_v, None, None, None, False
    fac = eqc3_facing(actions, blinds_total, street, me)
    if fac is not None:
        bettor, S, ratio = fac
        z = eqc3_zclass(ratio)
        if z >= 0:
            v = V[S][z] / 1000.0
            rec = cnt.get(bettor)
            o, b = (rec[S][0], rec[S][1 + z]) if rec else (0, 0)
            e_a = EA[eqc3_ea_index(rb, si, multi)] / 1000.0
            e, f = eqc3_mix(e_v, e_a, v, b, o, c, EQC3_MIX_OF.get(form, form))
            mixed = True
    price = owed / float(pot - (owed_full - owed) + owed)
    info = {"risk": False, "e": e, "e_v": e_v, "price": price, "raw": raw, "f": f, "v": v, "S": S, "mixed": mixed}
    if form in EQC3_PLAN_FORMS:                    # a call as a plan: flop and turn priced for one more bet of the same pot fraction
        if street in ("flop", "turn"):
            rb0 = _EQC3_REBET if rebet0 is None else rebet0
            bt = eqc3_last_aggressor(actions, street, me)
            n, g = (rb_cnt if rb_cnt is not None else _EQC3_RB).get(bt, (0, 0)) if bt is not None else (0, 0)
            bb = (g + c * rb0) / (n + c)
            p2, _ = eqc3_price2(owed_full, owed, stack, pot, bb)
            info.update(b=bb, price2=p2, b_n=n)
        else:
            p2 = price
            info.update(price2=p2)
        return ({"action": "call"} if e >= p2 else None), info
    if form in EQC3_TIP_FORMS:                     # design A: call only where this bettor's frequency tips the static answer
        return ({"action": "call"} if e_v < price <= e else None), info
    return ({"action": "call"} if e >= price else None), info


# ---------------------------------------------------------------------------------------------------- runtime
def _eqc3_blinds(view):
    try:
        return sum(_int(b.get("amount")) for b in (view.get("blinds") or []))
    except Exception:
        return 0


def _eqc3_ingest(L, current):
    try:
        for h in L.tr.hand_numbers():
            if h in _EQC3_SEEN or current is None or h >= current:
                continue
            v = L.tr.get_hand(h)
            if v is not None and v.get("complete") and not v.get("ambiguous_actions") and isinstance(v.get("actions"), list):
                eqc3_count_hand(v["actions"], _eqc3_blinds(v), _EQC3_CNT)
                for bb, g in eqc3_rebet_hand(v["actions"]):
                    s_ = _EQC3_RB.setdefault(bb, [0, 0])
                    s_[0] += 1
                    s_[1] += 1 if g else 0
                _EQC3_SEEN.add(h)
                _eqc3_fired("eqc3.hands")
            elif current - h > _EQC3_GIVE_UP:
                _EQC3_SEEN.add(h)
    except Exception:
        _eqc3_fired("eqc3.ingest_error")


def _eqc3_run(state, ctx, base, orig, form="both"):
    L = _EQC3_LIVE
    v = hv = None
    if L is not None and L._ok():
        v, hv = _eqc_view(L)
        if v is not None:
            _eqc3_ingest(L, v.get("hand_num"))
    r = orig(state, ctx, base, EQC3_BASE_OF.get(form, "veto_calls"))
    if r is not None or _EQC3_EV is None or v is None or (form in EQC3_PLAN_FORMS and _EQC3_REBET is None):
        return r
    if not isinstance(base, dict) or base.get("action") != "fold" or state.get("street") not in EQC_STREETS or _int(state.get("amount_owed")) <= 0:
        return None
    me = v.get("me")
    S0, inv0 = _int(hv["start_stacks"].get(me), -1), _int(hv["invested"].get(me), -1)
    if S0 <= 0 or inv0 < 0 or S0 - inv0 != _int(state.get("your_stack")):
        _eqc3_fired("eqc3.view_bad")
        return None
    new, info = eqc3_decide(state, base, v["actions"], _eqc3_blinds(hv), me, S0, inv0, _EQC3_CNT, form=form)
    if info is None:
        return None
    if info["risk"]:
        _eqc3_fired("eqc3.risk")
        return None
    _eqc3_fired("eqc3.cand")
    _eqc3_fired("eqc3.e_milli", int(round(1000 * info["e"])))
    _eqc3_fired("eqc3.price_milli", int(round(1000 * info["price"])))
    if info["raw"] is not None:
        _eqc3_fired("eqc3.raw_milli", int(round(1000 * info["raw"])))
    if info["mixed"]:
        _eqc3_fired("eqc3.mix")
        _eqc3_fired("eqc3.spot." + str(info["S"]))
        if info["v"]:
            _eqc3_fired("eqc3.fv_milli", int(round(1000 * info["f"] / info["v"])))
    if "price2" in info:
        _eqc3_fired("eqc3.price2_milli", int(round(1000 * info["price2"])))
    if "b" in info:
        _eqc3_fired("eqc3.b_milli", int(round(1000 * info["b"])))
    if new is not None and form in EQC3_PLAN_FORMS and _EQC3_AUDIT[0] is not None and not _EQC3_AUDIT[0].gate(state, "eq_plan", base, new):      # audit layer 2: the plan's own extra call, coin said withhold
        return None
    if new is not None:
        _eqc3_fired("eqc3.call." + str(state.get("street")))
    return new


def _check_eqc3(value):
    if str(value) not in EQC3_FORMS:
        _check_eqc(value)


def _eqc3_install():
    for i, (name, fn) in enumerate(_EQC3_REGISTRY):
        if name == "eq_cal" and not getattr(fn, "_eqc3", False):
            def _eq_cal_dispatch3(state, ctx, base, param, _orig=fn):
                if str(param) in EQC3_FORMS:
                    return _eqc3_run(state, ctx, base, _orig, str(param))
                return _orig(state, ctx, base, param)
            _eq_cal_dispatch3._eqc3 = True
            _EQC3_REGISTRY[i] = ("eq_cal", _eq_cal_dispatch3)
    _EQC3_VALUE_CHECKS["eq_cal"] = _check_eqc3


_eqc3_install()
