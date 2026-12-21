"""Feature counters.

A feature calls fired(name) when it CHANGES the decision relative to what the base
would have done. In a debug build the counts for one decision ride back to the bench
in a small debug key of the action reply (the engine ignores extra reply keys,
engine/game.py:_validate reads only action and amount). In the real sandbox there is
no disk and stdout is the protocol, so the reply is the only channel. The release
build never emits it: tools/bundle.py sets DEBUG False and drops the debug-only
attach() below.
"""
DEBUG = False   # tools/bundle.py --debug flips this line

_COUNTS = {}


def fired(name, n=1):
    if DEBUG:
        _COUNTS[name] = _COUNTS.get(name, 0) + n


def counters_reset():
    _COUNTS.clear()


def counters_snapshot():
    return dict(_COUNTS)


#@release
def attach(reply):
    return reply
#@end
#@debug
TIMING_PREFIX = "live.t_"     # counters holding wall-clock time; sent under their own reply key


def attach(reply):
    if DEBUG and _COUNTS and isinstance(reply, dict):
        reply = dict(reply)
        dbg = {k: v for k, v in _COUNTS.items() if not k.startswith(TIMING_PREFIX)}
        tim = {k: v for k, v in _COUNTS.items() if k.startswith(TIMING_PREFIX)}
        if dbg:
            reply["_dbg"] = dbg
        if tim:
            reply["_dbg_timing"] = tim      # wall-clock values: the one key the contract's determinism check ignores
    return reply
#@end
