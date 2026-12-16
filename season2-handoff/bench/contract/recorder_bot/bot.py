"""Recorder bot. LOCAL USE ONLY, never submit this.

Plays a simple legal strategy and appends every message it receives, verbatim
(one JSON object per line), to the file named in `record_path.txt` next to this
file. Subprocess mode can write files; the real sandbox cannot.
"""
import json
import os
import zlib

_HERE = os.path.dirname(os.path.abspath(__file__))
try:
    with open(os.path.join(_HERE, "record_path.txt")) as _f:
        _OUT = _f.read().strip()
except OSError:
    _OUT = ""


def _record(msg):
    if _OUT:
        with open(_OUT, "a") as f:
            f.write(json.dumps(msg) + "\n")


def decide(game_state):
    _record(game_state)
    if game_state.get("type") != "action_request":
        return {"ok": True}
    # deterministic pseudo-randomness from the hand id and pot: varied but repeatable
    h = zlib.crc32((game_state["hand_id"] + str(game_state["pot"])).encode()) % 100
    owed = game_state["amount_owed"]
    pot = game_state["pot"]
    if h < 4:
        return {"action": "all_in"}
    if h < 14:
        return {"action": "raise", "amount": game_state["min_raise_to"] * 2}
    if game_state["can_check"]:
        return {"action": "check"}
    if owed <= max(100, pot // 3):
        return {"action": "call"}
    return {"action": "fold"}
