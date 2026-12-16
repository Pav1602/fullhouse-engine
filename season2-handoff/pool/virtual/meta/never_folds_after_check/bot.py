"""never_folds_after_check: sparring bot (our own code) for the postflop rules (ev_stab, ev_cbet). A plain loose-passive player with ONE habit.
Before the flop: raises strong hands (AA-TT, AK, AQ, AJ, KQ) to three times the minimum raise, calls any raise of up to 8 big blinds with a playable hand (a pair, two suited cards, two cards of T or higher, or connectors
down to 54; roughly 45% of hands), otherwise checks when free and folds. After the flop: checks when it can, except that in late position it bets 60% of the pot 40% of the time (as bots/shark does); facing a bet it calls
when the bet is at most a quarter of the pot (a sixth in early position) and folds otherwise, EXCEPT that it never folds to a bet when (a) the street is the flop, or (b) the street before it was checked through (nobody bet
or raised on it, as far as this bot saw: it remembers, per hand, on which streets it was asked and whether a bet was on the table or it made one). In those spots it calls (all-in when it cannot cover).
Own code, inlined (the contract check forbids importing another bot); the postflop part is bots/shark's."""
import random

BOT_NAME = "never_folds_after_check"

STRONG_HANDS = {
    ("A", "A"), ("K", "K"), ("Q", "Q"), ("J", "J"), ("T", "T"),
    ("A", "K"), ("A", "Q"), ("A", "J"), ("K", "Q"),
}
_RANKS = "23456789TJQKA"
_MEM = {"hand": None, "asked": set(), "bet": set()}


def _strong(cards):
    return tuple(sorted([c[0] for c in cards], reverse=True)) in STRONG_HANDS


def _playable(cards):
    r = sorted((_RANKS.index(c[0]) for c in cards), reverse=True)
    suited = cards[0][1] == cards[1][1]
    if r[0] == r[1] or suited or r[1] >= _RANKS.index("T"):
        return True
    return r[0] - r[1] == 1 and r[1] >= _RANKS.index("4")


def _preflop(state):
    owed, stack, bb = state["amount_owed"], state["your_stack"], 100
    cards = state["your_cards"]
    if _strong(cards):
        return {"action": "raise", "amount": min(state["min_raise_to"] * 3, stack + state["your_bet_this_street"])}
    if state["can_check"]:
        return {"action": "check"}
    if _playable(cards) and owed <= 8 * bb:
        return {"action": "call"}
    return {"action": "fold"}


def _post(state):
    owed, pot, stack = state["amount_owed"], state["pot"], state["your_stack"]
    position = state["seat_to_act"] / max(len(state["players"]) - 1, 1)
    if state["can_check"]:
        if position > 0.6 and random.random() < 0.4:
            bet = max(min(int(pot * 0.6), stack + state["your_bet_this_street"]), state["min_raise_to"])
            return {"action": "raise", "amount": bet}
        return {"action": "check"}
    threshold = 0.25 if position > 0.5 else 0.15
    if pot > 0 and owed / pot <= threshold:
        return {"action": "call"}
    return {"action": "fold"}


def decide(state):
    if state.get("type") == "warmup" or "street" not in state:
        return {"ok": True}
    street = state["street"]
    if street == "preflop":
        return _preflop(state)
    if _MEM["hand"] != state.get("hand_id"):
        _MEM["hand"], _MEM["asked"], _MEM["bet"] = state.get("hand_id"), set(), set()
    _MEM["asked"].add(street)
    if state.get("current_bet", 0) > 0 or state["amount_owed"] > 0:
        _MEM["bet"].add(street)
    r = _post(state)
    if r["action"] == "raise":
        _MEM["bet"].add(street)
    if state["amount_owed"] > 0 and r["action"] == "fold":
        prev = {"turn": "flop", "river": "turn"}.get(street)
        if street == "flop" or (prev in _MEM["asked"] and prev not in _MEM["bet"]):
            return {"action": "all_in"} if state["amount_owed"] >= state["your_stack"] else {"action": "call"}
    return r
