"""Chaos bot for tracker tests. Records every request to $TRK_DIR/<bot_id>.jsonl
and answers with random legal and deliberately illegal replies."""
import json
import os
import random

_rng = None
_fh = None


def _garbage_amount(r, st):
    stack = st.get("your_stack", 1000)
    return r.choice([None, "abc", "250", " 300 ", -5, 0, 1, 10 ** 30, float("nan"),
                     12.7, True, [], {}, "", 99, 150, stack, stack + 1,
                     stack * 3, st.get("min_raise_to", 200) - 1,
                     st.get("min_raise_to", 200), st.get("min_raise_to", 200) + 37])


def decide(st):
    global _rng, _fh
    if st.get("type") != "action_request":
        return {"ok": True}
    me = st["players"][st["seat_to_act"]]["bot_id"]
    if _rng is None:
        _rng = random.Random(os.environ.get("TRK_SEED", "0") + ":" + me)
        _fh = open(os.path.join(os.environ["TRK_DIR"], me + ".jsonl"), "a")
    _fh.write(json.dumps(st) + "\n")
    _fh.flush()
    r = _rng
    x = r.random()
    calm = os.environ.get("TRK_CALM") == "1"
    if calm:   # long matches: mostly passive, rare big garbage
        if x < 0.01:
            raise RuntimeError("chaos")
        if x < 0.03:
            return {"action": r.choice(["bet", "RAISE ", "", 5, None, "Call", " fold", "check "]),
                    "amount": _garbage_amount(r, st)}
        if x < 0.08:
            return {"action": "check"}
        if x < 0.0825:
            return {"action": "all_in", "amount": r.choice([None, None, 5, "x"])}
        if x < 0.0925:
            return {"action": "raise", "amount": _garbage_amount(r, st)}
        if x < 0.15:
            mr = st["min_raise_to"]
            return {"action": "raise", "amount": mr + r.choice([0, 0, 0, 50, 100, 300, 800])}
        if x < 0.55:
            return {"action": "call"}
        if x < 0.92:
            return {"action": "fold"}
        return {"action": "check" if st["can_check"] else "call"}
    if x < 0.01:
        raise RuntimeError("chaos")
    if x < 0.05:
        return {"action": r.choice(["bet", "RAISE ", "", 5, None, "Call", "ALL_IN", " fold", "check "]),
                "amount": _garbage_amount(r, st)}
    if x < 0.12:
        return {"action": "check"}                      # even when a bet is owed
    if x < 0.14:
        return {"action": "all_in", "amount": r.choice([None, None, 5, "x"])}
    if x < 0.17:
        return {"action": "raise", "amount": _garbage_amount(r, st)}
    if x < 0.27:
        mr = st["min_raise_to"]
        return {"action": "raise", "amount": mr + r.choice([0, 0, 0, 50, 100, 300, 800])}
    if x < 0.57:
        return {"action": "call"}
    if x < 0.82:
        return {"action": "fold"}
    return {"action": "check" if st["can_check"] else "call"}
