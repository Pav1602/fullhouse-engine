"""blind_raiser: sparring bot (our own code). The organiser reference bot `bots/aggressor` (raises 70% of the time) with ONE change:
when it is in a blind and the first voluntary action of the hand was a raise (a first-in raise, a steal) it always re-raises it to three times the raise
(the raise-to amount, at least the minimum re-raise; all-in when that is its whole stack).
Everything else is copied unchanged from bots/aggressor/bot.py (inlined: the contract check forbids importing it)."""
import random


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


def _faces_first_in_raise_in_blind(state):
    """True when I am in a blind, nobody has acted before me except folds and ONE raise by another seat (so that raise was first in),
    nobody else has called or raised since (folds are fine), and I owe chips."""
    if state["street"] != "preflop" or state["amount_owed"] <= 0:
        return False
    log = state["action_log"]
    if len(log) < 2 or log[0]["action"] != "small_blind" or log[1]["action"] != "big_blind":
        return False
    me = state["seat_to_act"]
    if me not in (log[0]["seat"], log[1]["seat"]):
        return False
    acts = [a for a in log if a["action"] not in ("small_blind", "big_blind")]
    if any(a["seat"] == me for a in acts):
        return False
    live = [a for a in acts if a["action"] != "fold"]
    return len(live) == 1 and live[0]["action"] in ("raise", "all_in") and live[0]["seat"] != me

BOT_NAME = "blind_raiser"


def _reraise_3x(state):
    stack, bet = state["your_stack"], state["your_bet_this_street"]
    mx = stack + bet
    if stack <= state["amount_owed"] or state["min_raise_to"] >= mx:
        return _call(state)
    target = max(3 * state["current_bet"], state["min_raise_to"])
    if target >= mx:
        return {"action": "all_in"}
    return {"action": "raise", "amount": int(target)}


def decide(state):
    if state.get("type") == "warmup" or "street" not in state:
        return {"ok": True}
    if _faces_first_in_raise_in_blind(state):
        return _reraise_3x(state)
    return _aggressor(state)
