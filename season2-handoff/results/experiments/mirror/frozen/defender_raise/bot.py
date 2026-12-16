"""defender_raise: sparring bot (our own code). The organiser reference bot `bots/aggressor` (raises 70% of the time) with ONE change:
its answer to a re-raise after it has opened. defender_raise answers the first re-raise with the minimum re-raise back (all-in if that is its whole stack), then calls any further raise.
Everything else is copied unchanged from bots/aggressor/bot.py (inlined: the contract check forbids importing it)."""
import random

BOT_NAME = "defender_raise"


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


def _my_open_was_reraised(state):
    """(True, my raises so far) when I opened this hand, someone else raised after me, and I owe chips."""
    if state["street"] != "preflop" or state["amount_owed"] <= 0:
        return False, 0
    me = state["seat_to_act"]
    acts = [a for a in state["action_log"] if a["action"] not in ("small_blind", "big_blind")]
    raises = [a for a in acts if a["action"] in ("raise", "all_in")]
    mine = [a for a in raises if a["seat"] == me]
    if not mine or raises[0]["seat"] != me or raises[-1]["seat"] == me:
        return False, 0
    return True, len(mine)


def decide(state):
    if state.get("type") == "warmup" or "street" not in state:
        return {"ok": True}
    faced, mine = _my_open_was_reraised(state)
    if faced:
        if mine == 1:
            stack, bet = state["your_stack"], state["your_bet_this_street"]
            if stack <= state["amount_owed"]:
                return {"action": "all_in"}
            if state["min_raise_to"] >= stack + bet:
                return {"action": "all_in"}
            return {"action": "raise", "amount": state["min_raise_to"]}
        return _call(state)
    return _aggressor(state)
