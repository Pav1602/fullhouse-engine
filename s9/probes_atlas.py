"""Atlas probes: crude aggressive habits, each a PROBE (a measurement of a ceiling), not a strategy.

Each probe is a build-time feature (see s9/features.py): active only when its flag is in FLAGS, goes
through apply_features (legality guard, counters, rejected/error accounting), and after its trigger the
base strategy plays on unchanged. "Any hand" means the cards are ignored.

Flags: steal, steal_all, isolate, squeeze, fourbet, cbet_small, cbet_big, barrel, stab, raise_bet, float
(value is ignored; use `name=on`). Extra counters: `<name>.from_<base action>` (what the base would have
done), `atlas.parse_fail` (the replay of action_log disagrees with the request: expected 0).

The hand is rebuilt by replaying `action_log` (the engine log has no street marker): engine/game.py
`_handle_aggression`, `_advance_street`, `_first_postflop_actor`, `_utg_seat`.
"""
from s9.features import feature, _int
from s9.counters import fired as _atl_fired

ATLAS_NAMES = ("steal", "steal_all", "isolate", "squeeze", "fourbet", "cbet_small", "cbet_big", "barrel",
               "stab", "raise_bet", "float", "bb_defend", "value_big")
_ATL_STREETS = ("preflop", "flop", "turn", "river")


def _atl_parse(state):
    """Replay the hand so far. Returns a dict or None when the replay disagrees with the request."""
    players = state.get("players") or []
    log = state.get("action_log") or []
    n = len(players)
    me = state.get("seat_to_act")
    if n < 2 or len(log) < 2 or log[0].get("action") != "small_blind" or log[1].get("action") != "big_blind":
        return None
    seats = sorted(p.get("seat") for p in players)
    if seats != list(range(n)):
        return None
    allin_now = {p["seat"] for p in players if p.get("is_all_in")}
    last_idx = {}
    for i, a in enumerate(log):
        last_idx[a.get("seat")] = i
    sb, bb = log[0]["seat"], log[1]["seat"]
    unit = _int(state.get("big_blind"), 100) or 100
    folded = set()

    def dead(s, i):
        return s in folded or (s in allin_now and last_idx.get(s, -1) < i)

    street = 0
    cur_bet = max(_int(log[0].get("amount")), _int(log[1].get("amount")))
    last_size = unit
    needs = set(s for s in range(n) if not dead(s, 2))
    streets = [[]]
    for i in range(2, len(log)):
        a = log[i]
        s, act = a.get("seat"), a.get("action")
        if s not in needs:
            return None
        amt = _int(a.get("amount"))
        rec = {"seat": s, "act": act, "agg": False, "to": 0}
        needs.discard(s)
        if act == "fold":
            folded.add(s)
        elif act in ("raise", "all_in"):
            size = amt - cur_bet
            if size > 0:
                rec["agg"] = True
                rec["to"] = amt
                cur_bet = amt
                if size >= last_size:
                    last_size = size
                    needs = set(x for x in range(n) if x != s and not dead(x, i))
            else:
                rec["act"] = "call"
        elif act not in ("check", "call"):
            return None
        streets[street].append(rec)
        if len(set(range(n)) - folded) <= 1:
            return None
        if not needs:
            street += 1
            if street > 3:
                return None
            cur_bet, last_size = 0, unit
            needs = set(x for x in range(n) if not dead(x, i + 1))
            streets.append([])
    if _ATL_STREETS[street] != state.get("street") or me not in needs:
        return None
    return {"me": me, "n": n, "sb": sb, "bb": bb, "st": street, "streets": streets, "needs": needs,
            "live": set(range(n)) - folded, "unit": unit}


def _atl_aggs(acts):
    return [a for a in acts if a["agg"]]


def _atl_rank_from_end(H):
    """Preflop position counted from the big blind: BB 0, SB 1, button 2, cutoff 3."""
    n = H["n"]
    order = [(H["bb"] + 1 + i) % n for i in range(n)]
    return n - 1 - order.index(H["me"])


def _atl_in_position(H, opp):
    n = H["n"]
    order = [H["bb"], H["sb"]] if n == 2 else [(H["sb"] + i) % n for i in range(n)]
    return order.index(H["me"]) > order.index(opp)


def _atl_raise_to(state, to):
    mn = _int(state.get("min_raise_to"))
    stack = _int(state.get("your_stack"))
    mx = stack + _int(state.get("your_bet_this_street"))
    if stack <= _int(state.get("amount_owed")) or mx < mn:
        return None
    amt = max(mn, int(to))
    if amt >= mx:
        return {"action": "all_in"}
    return {"action": "raise", "amount": amt}


def _atl_probe(name):
    def deco(fn):
        @feature(name)
        def run(state, ctx, base, param):
            H = _atl_parse(state)
            if H is None:
                _atl_fired("atlas.parse_fail")
                return None
            ov = fn(state, H)
            if ov is not None:
                _atl_fired("%s.from_%s" % (name, base.get("action") if isinstance(base, dict) else None))
            return ov
        return run
    return deco


def _atl_pre(H):
    return H["streets"][0] if H["st"] == 0 else None


def _atl_steal_core(state, H, all_pos):
    pre = _atl_pre(H)
    if pre is None or any(a["act"] != "fold" for a in pre) or _int(state.get("amount_owed")) <= 0:
        return None
    r = _atl_rank_from_end(H)
    if r < 1 or (not all_pos and r > 3):
        return None
    return _atl_raise_to(state, 2.5 * H["unit"])


@_atl_probe("steal")
def _atl_steal(state, H):
    """Folded to hero in cutoff, button or small blind: raise to 2.5 BB."""
    return _atl_steal_core(state, H, False)


@_atl_probe("steal_all")
def _atl_steal_all(state, H):
    """Folded to hero in any seat: raise to 2.5 BB."""
    return _atl_steal_core(state, H, True)


@_atl_probe("isolate")
def _atl_isolate(state, H):
    """Limpers only (calls, no raise): raise to 3 BB + 1 BB per caller."""
    pre = _atl_pre(H)
    if pre is None or _atl_aggs(pre):
        return None
    callers = sum(1 for a in pre if a["act"] == "call")
    if callers < 1:
        return None
    return _atl_raise_to(state, (3 + callers) * H["unit"])


@_atl_probe("squeeze")
def _atl_squeeze(state, H):
    """One open raise and at least one caller behind it: re-raise to 4x the open."""
    pre = _atl_pre(H)
    if pre is None or _int(state.get("amount_owed")) <= 0:
        return None
    aggs = _atl_aggs(pre)
    if len(aggs) != 1:
        return None
    k = pre.index(aggs[0])
    if not any(a["act"] == "call" for a in pre[k + 1:]):
        return None
    return _atl_raise_to(state, 4 * _int(state.get("current_bet")))


@_atl_probe("fourbet")
def _atl_fourbet(state, H):
    """Hero opened (first raise of the hand) and faces exactly one re-raise: minimum re-raise."""
    pre = _atl_pre(H)
    if pre is None or _int(state.get("amount_owed")) <= 0:
        return None
    aggs = _atl_aggs(pre)
    if len(aggs) != 2 or aggs[0]["seat"] != H["me"] or aggs[1]["seat"] == H["me"]:
        return None
    return _atl_raise_to(state, _int(state.get("min_raise_to")))


def _atl_bet_frac(state, frac):
    return _atl_raise_to(state, max(_int(state.get("min_raise_to")), int(round(frac * _int(state.get("pot"))))))


def _atl_cbet(state, H, frac):
    if H["st"] != 1 or _int(state.get("amount_owed")) != 0 or _atl_aggs(H["streets"][1]):
        return None
    pre_aggs = _atl_aggs(H["streets"][0])
    if not pre_aggs or pre_aggs[-1]["seat"] != H["me"]:
        return None
    return _atl_bet_frac(state, frac)


@_atl_probe("cbet_small")
def _atl_cbet_small(state, H):
    """Flop, hero was the last preflop raiser, bet is not yet faced: bet 1/3 pot."""
    return _atl_cbet(state, H, 1.0 / 3)


@_atl_probe("cbet_big")
def _atl_cbet_big(state, H):
    """As cbet_small with 2/3 pot."""
    return _atl_cbet(state, H, 2.0 / 3)


@_atl_probe("barrel")
def _atl_barrel(state, H):
    """Turn or river, hero bet the previous street and was called, nothing to face now: bet 2/3 pot."""
    st = H["st"]
    if st not in (2, 3) or _int(state.get("amount_owed")) != 0 or _atl_aggs(H["streets"][st]):
        return None
    prev = H["streets"][st - 1]
    aggs = _atl_aggs(prev)
    if not aggs or aggs[-1]["seat"] != H["me"]:
        return None
    if not any(a["act"] == "call" and a["seat"] != H["me"] for a in prev[prev.index(aggs[-1]) + 1:]):
        return None
    return _atl_bet_frac(state, 2.0 / 3)


@_atl_probe("stab")
def _atl_stab(state, H):
    """Flop or turn, hero is not the last raiser, checked round to hero who closes the action: bet 1/2 pot."""
    st = H["st"]
    if st not in (1, 2) or _int(state.get("amount_owed")) != 0 or _atl_aggs(H["streets"][st]):
        return None
    if H["needs"] != {H["me"]}:
        return None
    last = None
    for s in H["streets"]:
        for a in s:
            if a["agg"]:
                last = a["seat"]
    if last == H["me"]:
        return None
    return _atl_bet_frac(state, 0.5)


def _atl_single_flop_bet(state, H):
    """Heads-up flop, hero faces exactly one bet. Returns the bettor's seat or None."""
    if H["st"] != 1 or len(H["live"]) != 2 or _int(state.get("amount_owed")) <= 0:
        return None
    aggs = _atl_aggs(H["streets"][1])
    if len(aggs) != 1 or aggs[0]["seat"] == H["me"]:
        return None
    return aggs[0]["seat"]


@_atl_probe("raise_bet")
def _atl_raise_bet(state, H):
    """Heads-up flop, hero faces a single bet: minimum raise."""
    if _atl_single_flop_bet(state, H) is None:
        return None
    return _atl_raise_to(state, _int(state.get("min_raise_to")))


@_atl_probe("float")
def _atl_float(state, H):
    """Heads-up, hero in position. Flop: call a single bet. Turn: after such a call, bet 2/3 pot when checked to."""
    me = H["me"]
    if H["st"] == 1:
        opp = _atl_single_flop_bet(state, H)
        if opp is None or not _atl_in_position(H, opp):
            return None
        return {"action": "call"}
    if H["st"] == 2 and len(H["live"]) == 2 and _int(state.get("amount_owed")) == 0 and not _atl_aggs(H["streets"][2]):
        flop = H["streets"][1]
        aggs = _atl_aggs(flop)
        if len(aggs) != 1 or aggs[0]["seat"] == me:
            return None
        if not any(a["seat"] == me and a["act"] == "call" for a in flop[flop.index(aggs[0]) + 1:]):
            return None
        if not _atl_in_position(H, aggs[0]["seat"]):
            return None
        return _atl_bet_frac(state, 2.0 / 3)
    return None


# ---------------------------------------------------------------------------------------
# Short-handed probes (used gated, `sh_gate=3`, see s9/features.py). These two look at the base decision.
# ---------------------------------------------------------------------------------------
def _atl_probe_base(name):
    def deco(fn):
        @feature(name)
        def run(state, ctx, base, param):
            H = _atl_parse(state)
            if H is None:
                _atl_fired("atlas.parse_fail")
                return None
            b = base.get("action") if isinstance(base, dict) else None
            ov = fn(state, H, b)
            if ov is not None:
                _atl_fired("%s.from_%s" % (name, b))
            return ov
        return run
    return deco


@_atl_probe_base("bb_defend")
def _atl_bb_defend(state, H, b):
    """Hero is in the big blind facing a first-in raise of at most 2.5 big blinds (everyone else before folded) and the base
    folds: call."""
    pre = _atl_pre(H)
    if pre is None or b != "fold" or H["me"] != H["bb"] or _int(state.get("amount_owed")) <= 0:
        return None
    aggs = _atl_aggs(pre)
    if len(aggs) != 1 or any(a["act"] != "fold" for a in pre if not a["agg"]):
        return None
    if _int(state.get("current_bet")) > 2.5 * H["unit"]:
        return None
    return {"action": "call"}


_ATL_VB_FRAC = {1: 1.0, 2: 1.0, 3: 1.5}      # flop, turn: pot-sized; river: 1.5 x pot


@_atl_probe_base("value_big")
def _atl_value_big(state, H, b):
    """After the flop, the base bets or raises (not a jam) holding two pair or better (seven-card category, eval7): bet or raise
    pot-sized on flop and turn, 1.5 x pot on the river (the size is added on top of the call: raise-to = bet so far + owed +
    frac * (pot + owed)), capped at the stack."""
    if H["st"] not in _ATL_VB_FRAC or b != "raise":
        return None
    import eval7
    cards = [eval7.Card(c) for c in (state.get("your_cards") or []) + (state.get("community_cards") or [])]
    if len(cards) < 5 or eval7.handtype(eval7.evaluate(cards)) not in ("Two Pair", "Trips", "Straight", "Flush", "Full House", "Quads", "Straight Flush"):
        return None
    owed = _int(state.get("amount_owed"))
    to = _int(state.get("your_bet_this_street")) + owed + _ATL_VB_FRAC[H["st"]] * (_int(state.get("pot")) + owed)
    return _atl_raise_to(state, to)
