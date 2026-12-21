"""Collect the `_dbg` counters a debug-build bot attaches to its action replies.

In the real sandbox a bot has no writable disk and stdout is the protocol, so the only
way out is the reply itself. engine/game.py:_validate reads only `action` and `amount`
(extra keys are ignored); sandbox/match.py:BotProcess.act returns the parsed reply. We
wrap that one method from the bench side, no vendored file is edited:

    from bench.dbgcollect import install
    col = install()          # in the process that calls sandbox.match.run_match
    ... run_match(...) ...
    col.summary()            # {bot_id: {"replies": n, "dbg_replies": n, "counts": {name: total}}}

The wrapper removes `_dbg` from the reply before the engine sees it. bench/runner.py
installs it in a worker when BENCH_COLLECT_DBG=1 and stores the summary under "dbg".
"""
import json
import os
import threading


class Collector:
    def __init__(self):
        self._lock = threading.Lock()
        self.bots = {}

    def record(self, bot_id, reply):
        with self._lock:
            b = self.bots.setdefault(bot_id, {"replies": 0, "dbg_replies": 0, "counts": {}})
            b["replies"] += 1
            if isinstance(reply, dict) and "_dbg_timing" in reply:       # timings ride in their own key (non-deterministic)
                t = reply.pop("_dbg_timing")
                if isinstance(t, dict):
                    reply.setdefault("_dbg", {})
                    for k, v in t.items():
                        reply["_dbg"][k] = v
            if isinstance(reply, dict) and "_dbg" in reply:
                d = reply.pop("_dbg")
                b["dbg_replies"] += 1
                if isinstance(d, dict):
                    for k, v in d.items():
                        if isinstance(v, (int, float)):
                            if k.endswith("_max"):      # keys ending in _max are worst-case values, not totals
                                b["counts"][k] = max(b["counts"].get(k, 0), v)
                            else:
                                b["counts"][k] = b["counts"].get(k, 0) + v

    def summary(self):
        return {k: {"replies": v["replies"], "dbg_replies": v["dbg_replies"], "counts": dict(sorted(v["counts"].items()))}
                for k, v in sorted(self.bots.items())}


def _dec_log(bot_id, game_state, reply):
    """BENCH_DEC_LOG=<dir>: append one line per request of bot `hero` (hand_id, action, amount) to <dir>/<match id>.jsonl, to compare two builds decision for decision. Off when unset."""
    sd = os.environ.get("BENCH_STATE_LOG")      # BENCH_STATE_LOG=<dir>: also the full request of every hero decision, <dir>/<match id>.states.jsonl (replay of a match through a bundle in-process)
    if sd and bot_id == "hero" and isinstance(game_state, dict):
        try:
            mid = str(game_state.get("hand_id")).rsplit("_h", 1)[0]
            with open(os.path.join(sd, mid + ".states.jsonl"), "a") as f:
                f.write(json.dumps(game_state) + "\n")
        except Exception:
            pass
    d = os.environ.get("BENCH_DEC_LOG")
    if not d or bot_id != "hero" or not isinstance(game_state, dict) or game_state.get("type") != "action_request":
        return
    try:
        hid = str(game_state.get("hand_id"))
        mid = hid.rsplit("_h", 1)[0]
        with open(os.path.join(d, mid + ".jsonl"), "a") as f:
            f.write(json.dumps([hid, game_state.get("street"), game_state.get("amount_owed"), reply.get("action") if isinstance(reply, dict) else None, reply.get("amount") if isinstance(reply, dict) else None]) + "\n")
    except Exception:
        pass


def install(match_module=None):
    """Wrap BotProcess.act once; returns the Collector (idempotent per module)."""
    if match_module is None:
        from sandbox import match as match_module
    cls = match_module.BotProcess
    if getattr(cls, "_dbg_collector", None) is not None:
        return cls._dbg_collector
    col = Collector()
    orig = cls.act

    def act(self, game_state):
        reply = orig(self, game_state)
        col.record(self.bot_id, reply)
        _dec_log(self.bot_id, game_state, reply)
        return reply

    cls.act = act
    cls._dbg_collector = col
    return col
