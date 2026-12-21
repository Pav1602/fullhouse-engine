"""Map the hero's current decision to the opponent situation key(s) that will answer it.

Features must not build opponent-model keys by hand: this module is the one place that knows how the
hero's request (an action_request dict) lines up with the keys s9/obs.py records. Each situation is a
function (state) -> list of (bot_id, key) for the opponent(s) whose next action the hero's candidate
action will provoke, or [] when the geometry does not match. Keys come from s9.obs.model_key and
s9.obs.regime, the same functions observe_hand uses.

Situations:
  "reraise_vs_opener"  preflop, exactly one opponent has raised, nobody has called or raised again, the hero has
                       not acted: the hero's re-raise is answered by the opener in obs situation "has raised, faces a
                       re-raise" (base pf_own_vs_rr1). Returns [(opener_bot_id, key)].

Test: tests/test_ev_engine.py::test_keymap_matches_obs and test_steal_keymap_matches_obs (keys equal what obs.py records when the opponent acts).
  "steal_answer_keys" (steal_geometry): the hero raises first in; every player still to act is answered by the key pf_vs_raise_<bl|nb>_<late|early>|<regime>
                       (bl = that player is in a blind; late = the hero has at most three players behind).
"""
from s9.obs import model_key as _model_key, regime as _regime

_KM_BLINDS = ("small_blind", "big_blind")


def preflop_geometry(state):
    """Facts of an unraised-by-us preflop spot, or None. {"raiser_seat", "n_players", "opener"} (opener = player dict)."""
    if state.get("street") != "preflop":
        return None
    me = state.get("seat_to_act")
    acts = [a for a in (state.get("action_log") or []) if a.get("action") not in _KM_BLINDS]
    if any(a.get("seat") == me for a in acts):
        return None
    if any(a.get("action") == "call" for a in acts):
        return None
    raises = [a for a in acts if a.get("action") in ("raise", "all_in")]
    if len(raises) != 1 or raises[0].get("seat") == me:
        return None
    players = state.get("players") or []
    opener = next((p for p in players if p.get("seat") == raises[0].get("seat")), None)
    if opener is None:
        return None
    n = sum(1 for p in players if p.get("state") != "busted")
    return {"raiser_seat": raises[0].get("seat"), "n_players": n, "opener": opener}


def reraise_vs_opener(state):
    g = preflop_geometry(state)
    if g is None:
        return []
    key = _model_key("pf_own_vs_rr1", False, _regime(g["n_players"]))
    return [(g["opener"].get("bot_id"), key)]


SITUATIONS = {"reraise_vs_opener": reraise_vs_opener}


def answer_keys(state, situation):
    """(bot_id, key) pairs for `situation` ([] when it does not apply). Never raises."""
    try:
        return SITUATIONS[situation](state)
    except Exception:
        return []


# ---------------------------------------------------------------------------------------------------------------
# steal (ev_steal): the hero raises first in; every player still to act answers it with the key "pf_vs_raise_<bl|nb>_<late|early>|<regime>"
# ---------------------------------------------------------------------------------------------------------------
def steal_geometry(state):
    """Facts of a first-in spot, or None: preflop, hero owes chips, no non-blind action but folds so far, hero has not acted.
    {"rank", "n_players", "behind": [player dicts of everyone still to act, seat order after the hero], "sb", "bb"}.
    rank = number of players still to act (1 small blind, 2 button, 3 cutoff, ...)."""
    if state.get("street") != "preflop":
        return None
    me = state.get("seat_to_act")
    log = state.get("action_log") or []
    acts = [a for a in log if a.get("action") not in _KM_BLINDS]
    if len(log) < 2 or log[0].get("action") != "small_blind" or log[1].get("action") != "big_blind":
        return None
    if any(a.get("action") != "fold" for a in acts) or any(a.get("seat") == me for a in acts):
        return None
    players = state.get("players") or []
    alive = [p for p in players if p.get("state") != "busted"]
    acted = {a.get("seat") for a in acts}
    behind = [p for p in alive if p.get("seat") != me and p.get("seat") not in acted]
    if not behind or all(p.get("seat") != me for p in alive):
        return None
    behind.sort(key=lambda p: (p.get("seat") - me) % max(1, len(players)))
    return {"rank": len(behind), "n_players": len(alive), "behind": behind, "sb": log[0].get("seat"), "bb": log[1].get("seat")}


def steal_answer_keys(state):
    """[(bot_id, key)] for every player still to act after a first-in raise by the hero; [] when the geometry does not match."""
    try:
        g = steal_geometry(state)
        if g is None:
            return []
        reg = _regime(g["n_players"])
        late = "late" if g["rank"] <= 3 else "early"
        out = []
        for p in g["behind"]:
            blind = "bl" if p.get("seat") in (g["sb"], g["bb"]) else "nb"
            out.append((p.get("bot_id"), _model_key("pf_vs_raise_%s_%s" % (blind, late), False, reg)))
        return out
    except Exception:
        return []


# ---------------------------------------------------------------------------------------------------------------
# ev_rr4 (rung three): the hero opened (its only action so far was a raise, everyone before it folded) and exactly one opponent re-raised it;
# everyone else has folded; the hero is to act.
# ---------------------------------------------------------------------------------------------------------------
def rr4_geometry(state):
    """None, or {"x": the re-raiser's player dict, "x_to": his raise-to amount, "n_players", "open_to"}.
    Preflop; the hero's only non-blind action is one raise that followed only folds; after it exactly one raise by one opponent and folds otherwise (no call);
    the hero owes chips."""
    try:
        if state.get("street") != "preflop":
            return None
        me = state.get("seat_to_act")
        acts = [a for a in (state.get("action_log") or []) if a.get("action") not in _KM_BLINDS]
        mine = [i for i, a in enumerate(acts) if a.get("seat") == me]
        if len(mine) != 1 or acts[mine[0]].get("action") != "raise":
            return None
        i = mine[0]
        if any(a.get("action") != "fold" for a in acts[:i]):
            return None
        after = acts[i + 1:]
        raises = [a for a in after if a.get("action") in ("raise", "all_in")]
        if len(raises) != 1 or any(a.get("action") not in ("fold", "raise", "all_in") for a in after):
            return None
        xs = raises[0].get("seat")
        if xs == me or (state.get("amount_owed") or 0) <= 0:
            return None
        players = state.get("players") or []
        x = next((p for p in players if p.get("seat") == xs), None)
        if x is None:
            return None
        n = sum(1 for p in players if p.get("state") != "busted")
        return {"x": x, "x_to": raises[0].get("amount"), "n_players": n, "open_to": acts[i].get("amount")}
    except Exception:
        return None


# ---------------------------------------------------------------------------------------------------------------
# ev_squeeze: before the flop exactly one raise (by the opener), at least one flat call, nobody has re-raised, the hero has not acted and owes chips.
# Every other player still in the hand (the opener, the callers, the players still to act, blinds included) has to fold for the squeeze to win the pot.
# ---------------------------------------------------------------------------------------------------------------
def sq_geometry(state):
    """None, or {"opener": player dict, "callers": [player dicts], "live": [player dicts of every other player still in the hand, opener first, then seat order after the hero],
    "n_players", "open_to"}. A caller is a player whose logged action after the raise was a call; a player still to act has not acted yet (a limper counts as live, not as a caller)."""
    try:
        if state.get("street") != "preflop" or (state.get("amount_owed") or 0) <= 0:
            return None
        me = state.get("seat_to_act")
        log = state.get("action_log") or []
        acts = [a for a in log if a.get("action") not in _KM_BLINDS]
        if any(a.get("seat") == me for a in acts):
            return None
        raises = [i for i, a in enumerate(acts) if a.get("action") in ("raise", "all_in")]
        if len(raises) != 1:
            return None
        k = raises[0]
        callers_seats = [a.get("seat") for a in acts[k + 1:] if a.get("action") == "call"]
        if not callers_seats:
            return None
        if any(a.get("action") not in ("fold", "call") for a in acts[k + 1:]):
            return None
        players = state.get("players") or []
        folded = {a.get("seat") for a in acts if a.get("action") == "fold"}
        opener_seat = acts[k].get("seat")
        opener = next((p for p in players if p.get("seat") == opener_seat), None)
        if opener is None:
            return None
        alive = [p for p in players if p.get("state") != "busted"]
        live = [p for p in alive if p.get("seat") != me and p.get("seat") not in folded]
        live.sort(key=lambda p: (0, 0) if p.get("seat") == opener_seat else (1, (p.get("seat") - me) % max(1, len(players))))
        callers = [p for p in live if p.get("seat") in callers_seats]
        if not callers:
            return None
        return {"opener": opener, "callers": callers, "live": live, "n_players": len(alive), "open_to": acts[k].get("amount")}
    except Exception:
        return None


def sq_answer_keys(state):
    """[(bot_id, key)] for every player still in the hand: the opener answers a re-raise of its own open (pf_own_vs_rr1), everyone else faces 2+ raises that are not theirs (pf_vs_multi_notown)."""
    try:
        g = sq_geometry(state)
        if g is None:
            return []
        reg = _regime(g["n_players"])
        out = []
        for p in g["live"]:
            name = "pf_own_vs_rr1" if p.get("seat") == g["opener"].get("seat") else "pf_vs_multi_notown"
            out.append((p.get("bot_id"), _model_key(name, False, reg)))
        return out
    except Exception:
        return []


# ---------------------------------------------------------------------------------------------------------------
# ev_rr4_sq (rung three in a squeezed pot): the hero opened (its only action so far, a raise after folds only), one or more players called, then one opponent re-raised (the squeeze);
# afterwards only folds and calls; the hero is to act and owes chips.
# ---------------------------------------------------------------------------------------------------------------
def rr4sq_geometry(state):
    """None, or {"x": the squeezer's player dict, "x_to", "callers": [player dicts of the callers still in the hand], "open_to", "n_players"}."""
    try:
        if state.get("street") != "preflop" or (state.get("amount_owed") or 0) <= 0:
            return None
        me = state.get("seat_to_act")
        acts = [a for a in (state.get("action_log") or []) if a.get("action") not in _KM_BLINDS]
        mine = [i for i, a in enumerate(acts) if a.get("seat") == me]
        if len(mine) != 1 or acts[mine[0]].get("action") != "raise":
            return None
        i = mine[0]
        if any(a.get("action") != "fold" for a in acts[:i]):
            return None
        after = acts[i + 1:]
        if any(a.get("action") not in ("fold", "call", "raise") for a in after):
            return None
        rs = [j for j, a in enumerate(after) if a.get("action") == "raise"]
        if len(rs) != 1:
            return None
        k = rs[0]
        if not any(a.get("action") == "call" for a in after[:k]):
            return None
        xs = after[k].get("seat")
        if xs == me:
            return None
        last = {}
        for a in after:
            last[a.get("seat")] = a.get("action")
        players = state.get("players") or []
        x = next((p for p in players if p.get("seat") == xs), None)
        if x is None:
            return None
        callers = [p for p in players if last.get(p.get("seat")) == "call" and p.get("seat") != xs]
        if not callers:
            return None
        n = sum(1 for p in players if p.get("state") != "busted")
        return {"x": x, "x_to": after[k].get("amount"), "callers": callers, "open_to": acts[i].get("amount"), "n_players": n}
    except Exception:
        return None


def rr4sq_caller_keys(state):
    """[(bot_id, key)] for the callers still in: each answers the hero's re-raise-back as a player facing 2+ raises, none its own (pf_vs_multi_notown)."""
    try:
        g = rr4sq_geometry(state)
        if g is None:
            return []
        reg = _regime(g["n_players"])
        return [(p.get("bot_id"), _model_key("pf_vs_multi_notown", False, reg)) for p in g["callers"]]
    except Exception:
        return []


# ---------------------------------------------------------------------------------------------------------------
# ev_hold: the hero re-raised before the flop (the opener's raise, the hero's re-raise, the opener's re-raise back), nobody called, everybody else folded; the hero is to act.
# ---------------------------------------------------------------------------------------------------------------
def hold_geometry(state):
    """None, or {"y": the opponent's player dict (the opener who re-raised back), "y_to", "n_players"}."""
    try:
        if state.get("street") != "preflop" or (state.get("amount_owed") or 0) <= 0:
            return None
        me = state.get("seat_to_act")
        acts = [a for a in (state.get("action_log") or []) if a.get("action") not in _KM_BLINDS]
        live = [a for a in acts if a.get("action") != "fold"]
        if len(live) != 3 or any(a.get("action") not in ("raise", "all_in") for a in live):
            return None
        a1, a2, a3 = live
        if a2.get("seat") != me or a1.get("seat") == me or a3.get("seat") != a1.get("seat"):
            return None
        if sum(1 for a in acts if a.get("seat") == me) != 1:
            return None
        players = state.get("players") or []
        y = next((p for p in players if p.get("seat") == a1.get("seat")), None)
        if y is None:
            return None
        n = sum(1 for p in players if p.get("state") != "busted")
        return {"y": y, "y_to": a3.get("amount"), "n_players": n}
    except Exception:
        return None


# ---------------------------------------------------------------------------------------------------------------
# level and blind-seat keys (s9/lv_keys.py; docs/season2/notes/ev-formula-audit.md findings 6 and 8). Added at the end: nothing above is changed.
# ---------------------------------------------------------------------------------------------------------------
def reraise_vs_opener_lv(state):
    """As reraise_vs_opener, with the key that holds only a player's answers to ONE re-raise of its OPEN (base lv_own1_vs_rr; pf_own_vs_rr1 also holds its answers after its own re-raises)."""
    g = preflop_geometry(state)
    if g is None:
        return []
    return [(g["opener"].get("bot_id"), _model_key("lv_own1_vs_rr", False, _regime(g["n_players"])))]


SITUATIONS["reraise_vs_opener_lv"] = reraise_vs_opener_lv


def steal_answer_keys_split(state):
    """As steal_answer_keys, but a blind is answered by its own seat's key lv_vs_raise_<sb|bb>_<late|early>|<regime>. -> [(bot_id, key, pooled key)]: the third item is the key of
    steal_answer_keys for the same player (equal to the second for a player outside the blinds), for a caller whose model does not hold the split key. [] when the geometry does not match."""
    try:
        g = steal_geometry(state)
        if g is None:
            return []
        reg = _regime(g["n_players"])
        late = "late" if g["rank"] <= 3 else "early"
        out = []
        for p in g["behind"]:
            seat = p.get("seat")
            if seat in (g["sb"], g["bb"]):
                pooled = _model_key("pf_vs_raise_bl_%s" % late, False, reg)
                out.append((p.get("bot_id"), _model_key("lv_vs_raise_%s_%s" % ("sb" if seat == g["sb"] else "bb", late), False, reg), pooled))
            else:
                pooled = _model_key("pf_vs_raise_nb_%s" % late, False, reg)
                out.append((p.get("bot_id"), pooled, pooled))
        return out
    except Exception:
        return []


def rr4sq_caller_keys_own(state):
    """As rr4sq_caller_keys, with each caller read from the callers' own key lv_caller_vs_rr|<regime> (first answer of a player who called the first raise to raises over its call; s9/sq_keys.py)
    in place of pf_vs_multi_notown, which mostly counts players with no chips in. [] when the geometry does not match. Read by ev_rr4_sq=v2."""
    try:
        g = rr4sq_geometry(state)
        if g is None:
            return []
        reg = _regime(g["n_players"])
        return [(p.get("bot_id"), _model_key("lv_caller_vs_rr", False, reg)) for p in g["callers"]]
    except Exception:
        return []
