"""Judge a bot reply against the engine's own rule (engine/game.py PokerEngine._validate, lines 383-415).  The engine is the truth.

What the engine really does with a reply (dict `raw`):
  (a) turned into a FOLD (the only truly illegal replies):
        action name, after str().lower().strip(), not one of fold/check/call/raise/all_in      (game.py:387-391)  reasons: bad_action_name,
        missing_action (no "action" key: engine default is "fold", game.py:385).  A reply that is not a dict makes `raw.get` raise
        AttributeError inside the engine; the runners turn any bot failure into a fold (sandbox/match.py:77-90), reason: non_dict_reply.
  (b) silently CONVERTED (the engine plays something else, no error):
        check_when_owing     "check" while owing -> a call of the amount owed                    (game.py:395-396)
        call_when_free       "call" with nothing owed -> a check                                 (game.py:398-399)
        raise_below_min      raise amount under min_raise_to -> raised to the minimum            (game.py:402-403)
        raise_above_stack    raise amount above stack + bet this street -> all-in                (game.py:404-406)
        raise_when_cannot_cover_min   raise when stack + bet < min_raise_to -> all-in            (game.py:402-406)
        raise_amount_not_int amount not an int (None, text, float, bool): int(amount or 0), failure -> 0, then as above  (game.py:389-392)
        action_name_normalized   "Call ", "RAISE": lower-cased and stripped, then played as normal                         (game.py:385)
  (c) clean: everything else.  An explicit "fold" with nothing owed is clean but dominated (soft note fold_when_free).
Reason names are those of the earlier judges (results/experiments/rc1/fuzz/fuzzlib.py judge_legal), so old logs stay readable.  The old
judge called every (b) case "strict" illegal; the engine does not fold them, it converts them.

How to call (one example each):

    from harness.judge import judge_reply, is_engine_fold, classify_reply
    judge_reply(req, {"action": "check"})        # -> "check_when_owing" when the request has can_check False, else None
    is_engine_fold(req, {"action": "bet"})       # -> True: the engine folds an unknown action name
    classify_reply(req, {"action": "call"})      # -> ("converted", "call_when_free"); kinds: "clean", "converted", "fold"

`req` is the engine's action_request dict (needs can_check/amount_owed fields, min_raise_to, your_stack, your_bet_this_street).
"""

LEGAL = ("fold", "check", "call", "raise", "all_in")
SOFT_REASONS = ("fold_when_free",)


def _isint(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _fields(req):
    try:
        if not isinstance(req, dict):
            return None
        for k in ("min_raise_to", "your_stack", "your_bet_this_street"):
            if not _isint(req[k]):
                return None
        owed = req["amount_owed"] if "amount_owed" in req else None
        if owed is not None and not _isint(owed):
            return None
        free = bool(req["can_check"]) if "can_check" in req else (owed == 0 if owed is not None else None)
        if free is None:
            return None
        return free, req["min_raise_to"], req["your_stack"] + req["your_bet_this_street"]
    except (KeyError, TypeError):
        return None


def classify_reply(request, reply):
    """-> (kind, reason).  kind: "fold" (engine turns the reply into a fold), "converted" (engine plays something else), "clean".
    reason is None for a plain clean reply; clean may carry the soft note "fold_when_free"."""
    if not isinstance(reply, dict):
        return "fold", "non_dict_reply"
    if "action" not in reply:
        return "fold", "missing_action"
    raw_name = reply["action"]
    name = str(raw_name).lower().strip()
    if name not in LEGAL:
        return "fold", "bad_action_name"
    f = _fields(request)
    reason = None
    if f is not None:
        free, min_to, cap = f
        if name == "check" and not free:
            return "converted", "check_when_owing"
        if name == "call" and free:
            return "converted", "call_when_free"
        if name == "raise":
            amt = reply.get("amount")
            if not _isint(amt):
                return "converted", "raise_amount_not_int"
            if cap < min_to:
                return "converted", "raise_when_cannot_cover_min"
            if amt < min_to:
                return "converted", "raise_below_min"
            if amt > cap:
                return "converted", "raise_above_stack"
        if name == "fold" and free:
            reason = "fold_when_free"
    if not (isinstance(raw_name, str) and raw_name == name):
        return "converted", "action_name_normalized"
    return "clean", reason


def judge_reply(request, reply):
    """None for a clean reply (including the soft fold_when_free), otherwise a short reason string (cases a and b above)."""
    kind, reason = classify_reply(request, reply)
    return None if kind == "clean" else reason


def is_engine_fold(request, reply):
    """True when the engine folds although the reply did not ask for a fold: case (a).  An explicit "fold" is the bot's own choice: False."""
    return classify_reply(request, reply)[0] == "fold"
