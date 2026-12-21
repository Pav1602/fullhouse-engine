"""sticky_reraiser: sparring bot (our own code). The organiser reference bot `bots/aggressor` (raises 70% of the time, never folds) with TWO blind habits:
1. before the flop, facing an open (exactly one raise so far, by another seat, nobody has re-raised) with a legal re-raise, it re-raises to the minimum legal re-raise;
2. after it has raised, when someone re-raises over it, it never folds: it calls (all-in when it cannot cover).
Everything else is copied unchanged from bots/aggressor/bot.py (inlined: the contract check forbids importing it)."""
import random

BOT_NAME = "sticky_reraiser"


def _aggressor(state):
    stack = state["your_stack"]
    min_r = state["min_raise_to"]
    if random.random() < 0.7:
        raise_to = min(min_r * random.randint(2, 4), stack + state["your_bet_this_street"])
        raise_to = max(raise_to, min_r)
        return {"action": "raise", "amount": raise_to}
    if state["can_check"]:
        return {"action": "check"}
    return {"action": "call"}


def _call(state):
    if state["amount_owed"] >= state["your_stack"]:
        return {"action": "all_in"}
    return {"action": "call"}


def _preflop_raises(state):
    """(number of raises or all-ins so far this hand, my own number of raises) before the flop."""
    me = state["seat_to_act"]
    n = mine = 0
    for a in state["action_log"]:
        if a["action"] in ("raise", "all_in"):
            n += 1
            if a["seat"] == me:
                mine += 1
    return n, mine


def decide(state):
    if state.get("type") == "warmup" or "street" not in state:
        return {"ok": True}
    if state["street"] == "preflop" and state["amount_owed"] > 0:
        n, mine = _preflop_raises(state)
        stack, bet = state["your_stack"], state["your_bet_this_street"]
        if n == 1 and mine == 0 and state.get("can_raise", True) and stack > state["amount_owed"] and state["min_raise_to"] < stack + bet:
            return {"action": "raise", "amount": int(state["min_raise_to"])}
        if mine >= 1 and n > mine:
            return _call(state)
    return _aggressor(state)
