"""e61=on: price one fold directly (idea E61; a PROBE for the coin audit, layer 2, default off). Bundled only with its flag.

Where the base folds to a FLOP bet of at most the pot (one bet, not raised) while hero holds something to improve to - a pair (a hole card paired with the board or a pocket pair),
a flush draw (four to a suit using a hole card), a straight draw (open-ended or gutshot, using a hole card) or two overcards (both hole cards above the board's top card) -
call instead; every later decision is the base's own. Class priority: pair, flush draw, open-ended, gutshot, overcards.
Audit facts (aud.s.e61.*): cls.<class>, ip (hero acts last of the live players postflop: 1/0), frac (the bet as a share of the pot before it, in thousandths).
Players dealt in = the request's player count (the harness reads it). Counters `e61.seen` (base fold, flop, facing a bet), `e61.call`."""
from s9.features import feature, _int, _AUDIT_PENDING as _E61_PEND, _VALUE_CHECKS as _E61_VC
from s9.counters import fired as _e61_fired

_E61_R = "23456789TJQKA"


def _check_e61(value):
    if str(value) not in ("on", "off"):
        raise ValueError("e61 must be on or off, got %r" % value)


_E61_VC["e61"] = _check_e61


def e61_class(cards, board):
    """Hand class of hero's two cards on a three-card board, or None."""
    if len(cards) != 2 or len(board) != 3:
        return None
    hr = [_E61_R.index(c[0]) for c in cards]
    br = [_E61_R.index(c[0]) for c in board]
    if hr[0] == hr[1] or any(h in br for h in hr):
        return "pair"
    for suit in "shdc":
        if sum(1 for c in cards + board if c[1] == suit) >= 4 and any(c[1] == suit for c in cards):
            return "flush_draw"
    allr = set(hr) | set(br)
    if 12 in allr:
        allr = allr | {-1}
    outs = set()
    for r in range(-1, 13):
        if r in allr:
            continue
        s2 = allr | {r}
        for lo in range(-1, 9):
            win = set(range(lo, lo + 5))
            if win <= s2 and (win & set(hr) or (12 in hr and -1 in win)) and r in win:
                outs.add(r if r >= 0 else 12)
                break
    # a straight draw needs the draw itself (not a made straight): any completing rank, and hero not already holding five in a row
    if any(set(range(lo, lo + 5)) <= allr for lo in range(-1, 9)):      # a made straight is not a draw (the base would not fold it)
        return None
    if len(outs) >= 2:
        return "open_ended"
    if len(outs) == 1:
        return "gutshot"
    if min(hr) > max(br):
        return "overcards"
    return None


def _ip(state):
    log = state.get("action_log") or []
    pl = [p for p in (state.get("players") or [])]
    if len(log) < 2 or log[0].get("action") != "small_blind" or not pl:
        return 0
    n = max(p.get("seat", 0) for p in pl) + 1
    sb = log[0].get("seat")
    me = state.get("seat_to_act")
    live = [p.get("seat") for p in pl if not p.get("is_folded") and p.get("state") not in ("busted", "folded")]
    key = lambda s: (s - sb) % n
    return 1 if me in live and key(me) == max(key(s) for s in live) else 0


@feature("e61")
def _e61(state, ctx, base, param):
    if str(param) != "on" or state.get("street") != "flop" or not isinstance(base, dict) or base.get("action") != "fold":
        return None
    owed, pot = _int(state.get("amount_owed")), _int(state.get("pot"))
    if owed <= 0 or _int(state.get("your_bet_this_street")) != 0 or pot - owed <= 0:
        return None
    pls = state.get("players") or []
    bets = {_int(p.get("bet_this_street")) for p in pls if _int(p.get("bet_this_street")) > 0 and not p.get("is_folded")}
    if len(bets) != 1 or owed > pot - owed:                  # one bet on the street (not raised), at most the pot
        return None
    cls = e61_class(list(state.get("your_cards") or []), list(state.get("community_cards") or []))
    if cls is None:
        return None
    _e61_fired("e61.seen")
    ov = {"action": "call"}
    _E61_PEND[0] = {"cls": cls, "ip": _ip(state), "frac": int(round(1000.0 * owed / (pot - owed)))}
    _e61_fired("e61.call")
    return ov
