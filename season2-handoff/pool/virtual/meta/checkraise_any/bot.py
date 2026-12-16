"""checkraise_any: sparring bot (our own code), the new crude habit of the postflop mirror test. The organiser reference bot `bots/shark` before the flop (copied unchanged). After the flop it checks whenever it can, and when it faces a bet it
always raises: to three times the current bet (at least the minimum raise; all-in when that is its whole stack). Inlined: the contract check forbids importing another bot."""
import random

BOT_NAME = "checkraise_any"

STRONG_HANDS = {
    ("A", "A"), ("K", "K"), ("Q", "Q"), ("J", "J"), ("T", "T"),
    ("A", "K"), ("A", "Q"), ("A", "J"), ("K", "Q"),
}


def hand_strength(cards):
    ranks = tuple(sorted([c[0] for c in cards], reverse=True))
    suited = cards[0][1] == cards[1][1]
    if ranks in STRONG_HANDS:
        return "strong"
    if ranks[0] in "AKQJT" or suited:
        return "medium"
    return "weak"


def _preflop(state):
    owed = state["amount_owed"]
    pot = state["pot"]
    stack = state["your_stack"]
    seat = state["seat_to_act"]
    n = len(state["players"])
    position = seat / max(n - 1, 1)
    strength = hand_strength(state["your_cards"])
    if strength == "strong":
        raise_to = min(state["min_raise_to"] * 3, stack + state["your_bet_this_street"])
        return {"action": "raise", "amount": raise_to}
    if strength == "medium" and position > 0.5:
        if owed < pot * 0.2:
            return {"action": "call"}
    if state["can_check"]:
        return {"action": "check"}
    return {"action": "fold"}


def decide(state):
    if state.get("type") == "warmup" or "street" not in state:
        return {"ok": True}
    if state["street"] == "preflop":
        return _preflop(state)
    if state["can_check"]:
        return {"action": "check"}
    cap = state["your_stack"] + state["your_bet_this_street"]
    target = max(3 * state["current_bet"], state["min_raise_to"])
    if state.get("can_raise", True) is False or state["your_stack"] <= state["amount_owed"] or target >= cap:
        return {"action": "all_in"} if state["amount_owed"] >= state["your_stack"] or target >= cap else {"action": "call"}
    return {"action": "raise", "amount": int(target)}
