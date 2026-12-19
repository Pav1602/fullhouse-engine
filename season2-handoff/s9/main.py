"""skantbot9 entry point: decide(game_state). Never raises.

Order inside one decision: budget starts, private rng advances, tracker (if the module
is present) sees the message inside a guard, then the legacy base decides, then build-time features (s9/features.py) may override. If anything
throws or the budget is spent the reply is a safe legal action.
"""
from s9.budget import budget_begin as _budget_begin
from s9.counters import fired as _fired, counters_reset as _counters_reset, attach as _counters_attach
from s9.features import apply_features as _apply_features, free_check_guard as _free_check_guard, can_raise_guard as _can_raise_guard, shortraise_guard as _shortraise_guard
from s9.features import newmatch_on as _nm_flag_on, anymsg_on as _am_flag_on
from s9.rng import rng_begin_decision as _rng_begin_decision
from s9.legacy_base import legacy_decide as _legacy_decide, equity_vs_random as _warm_equity
import random as _random
import copy as _copy
import types as _types
import collections as _collections
try:        # fmt_from_game (s9/fmt.py): bundled only with the flag; the features then read a request that carries the game's blinds
    from s9.fmt import features_state as _fmt_features_state
except ImportError:
    _fmt_features_state = None

try:        # trap_probe (s9/trap.py): bundled only with its flag
    from s9.trap import trap_post as _trap_post
except ImportError:
    _trap_post = None

try:
    from s9.tracker import Tracker as _TrackerClass
except Exception:
    _TrackerClass = None
_TRACKER = None
#@live
from s9.live import live_update as _live_update, live_ensure as _live_ensure, ENABLED as _LIVE_ENABLED
if _LIVE_ENABLED:
    _TrackerClass = None          # the live module owns the one tracker instance
#@end

CEILING_S = 0.75          # per-decision wall-clock ceiling; the hard limit is 2 s on half a core
_LEGAL = ("fold", "check", "call", "raise", "all_in")


def _is_legal_reply(a):
    return isinstance(a, dict) and a.get("action") in _LEGAL


def _fallback(state, base):
    """Safe legal action: check when free, else the base decision if we have one, else fold."""
    try:
        if state.get("can_check"):
            return {"action": "check"}
    except Exception:
        pass
    if _is_legal_reply(base):
        return _shortraise_guard(state, base)
    return {"action": "fold"}


def _pipeline(state, budget):
    """Tracker update (guarded) then the legacy base. Replaced in tests to inject faults."""
    global _TRACKER
    if _TrackerClass is not None:
        try:
            if _TRACKER is None:
                _TRACKER = _TrackerClass()
            _TRACKER.update(state)
        except Exception:
            _fired("guard.tracker_error")
#@live
    _live_update(state)           # never raises (guarded inside); updates tracker + opponent model
#@end
    return _legacy_decide(state)


def _warmup():
#@live
    try:
        _live_ensure()
    except Exception:
        pass
#@end
    try:
        _warm_equity(["As", "Kd"], [], n_sims=50, rng=_random.Random(1))
    except Exception:
        pass
    return {"ok": True}


# ---- flag anymsg=act: a message with every key of an action request (bench/contract/schema.json, action_request keys, none of them ever absent) is one, whatever its type
_REQUEST_KEYS = ("action_log", "amount_owed", "can_check", "community_cards", "current_bet", "hand_id", "match_action_log", "min_raise_to", "players", "pot",
                 "seat_to_act", "street", "your_bet_this_street", "your_cards", "your_stack")


def _looks_like_request(m):
    try:
        return isinstance(m, dict) and all(k in m for k in _REQUEST_KEYS)
    except Exception:
        return False


# ---- flag newmatch=reset: a hand number lower than the last sane one, or a warmup after hands were played, starts a new match: every module-level state goes back to its
# value at import (the snapshot below), so the match is played as in a fresh process.
_NM_SNAP = None         # {(namespace index, name): deep copy at import}; names starting _NM_ are never part of it
_NM_LAST = None         # hand number of the last request whose number agrees with its own match_action_log
_NM_PLAYED = False      # a request was answered since the last reset
_NM_NOTE = []           # counter names to fire once the decision's counters have been reset
_NM_SKIP_TYPES = (_types.ModuleType, _types.FunctionType, _types.BuiltinFunctionType, _types.MethodType, type)


def _nm_namespaces():
    return [globals()]           # the single-file bundle: one namespace (in the source tree this reaches main.py's own values only)


def _nm_eligible(name, v):
    return not (name.startswith("__") or name.startswith("_NM_") or isinstance(v, _NM_SKIP_TYPES))


def _nm_snapshot():
    global _NM_SNAP
    snap = {}
    for i, ns in enumerate(_nm_namespaces()):
        for name, v in list(ns.items()):
            if _nm_eligible(name, v):
                snap[(i, name)] = v
    try:
        _NM_SNAP = _copy.deepcopy(snap)
    except Exception:            # one value cannot be copied: copy the others one by one, in one memo so shared objects stay shared
        memo, ok = {}, {}
        for k, v in snap.items():
            try:
                ok[k] = _copy.deepcopy(v, memo)
            except Exception:
                pass
        _NM_SNAP = ok


def _nm_put(dst, src):
    """Make dst equal to src in place (other references to dst stay valid); False when the type has no in-place form."""
    t = type(src)
    if type(dst) is not t:
        return False
    if t is list:
        dst[:] = src
    elif t in (dict, _collections.OrderedDict, _collections.defaultdict):
        dst.clear()
        dst.update(src)
    elif t is set:
        dst.clear()
        dst.update(src)
    elif t is _collections.deque:
        dst.clear()
        dst.extend(src)
    elif isinstance(src, _random.Random):
        dst.setstate(src.getstate())
    elif hasattr(src, "__dict__") and hasattr(dst, "__dict__"):
        dst.__dict__.clear()
        dst.__dict__.update(src.__dict__)
    else:
        return False
    return True


def _nm_restore():
    """Every snapshotted module-level value back to its value at import."""
    global _NM_LAST, _NM_PLAYED
    if _NM_SNAP is None:
        return
    fresh = _copy.deepcopy(_NM_SNAP)
    spaces = _nm_namespaces()
    for (i, name), v in fresh.items():
        try:
            ns = spaces[i]
            cur = ns.get(name)
            if cur is v:
                continue
            if name in ns and _nm_put(cur, v):
                continue
            ns[name] = v
        except Exception:
            pass
    _NM_LAST, _NM_PLAYED = None, False
    _NM_NOTE.append("newmatch.reset")


def _nm_hand_number(m):
    try:
        hid = m.get("hand_id")
        i = hid.rfind("_h")
        return int(hid[i + 2:]) if i >= 0 else None
    except Exception:
        return None


def _nm_sane(m, n):
    """The number in hand_id is plausible next to the hand numbers the request's own match_action_log carries (a number far ahead is a poisoned one)."""
    try:
        log = [e.get("hand_num") for e in m.get("match_action_log") or [] if isinstance(e, dict)]
        log = [x for x in log if isinstance(x, int) and not isinstance(x, bool)]
        return n - (max(log) if log else 0) <= 20
    except Exception:
        return False


def _nm_before_request(m):
    """Called for every action request when newmatch=reset: returns after a reset when the number went back."""
    global _NM_LAST, _NM_PLAYED
    n = _nm_hand_number(m)
    if n is not None and _nm_sane(m, n):
        if _NM_LAST is not None and n < _NM_LAST:
            _nm_restore()
            try:
                _warmup()            # what the fresh process had done before its first request
            except Exception:
                pass
        _NM_LAST = n
    _NM_PLAYED = True


def decide(game_state):
    base = None
    try:
        kind = game_state.get("type") if isinstance(game_state, dict) else None
        if kind == "warmup":
            if _NM_PLAYED and _nm_flag_on():
                _nm_restore()
            return _warmup()
        if kind != "action_request":
            if _am_flag_on() and _looks_like_request(game_state):
                game_state = dict(game_state, type="action_request")
                _NM_NOTE.append("anymsg.act")
            else:
                return {"ok": True}
        if _nm_flag_on():
            _nm_before_request(game_state)
        _counters_reset()
        while _NM_NOTE:
            _fired(_NM_NOTE.pop())
        budget = _budget_begin(CEILING_S)
        _fired("dbg.decisions")
        _rng_begin_decision(game_state)
        base = _pipeline(game_state, budget)
        if not _is_legal_reply(base):
            _fired("guard.illegal_base")
            return _counters_attach(_fallback(game_state, None))
        try:
            base = _apply_features(game_state if _fmt_features_state is None else _fmt_features_state(game_state), base)      # no-op unless the build enabled a feature
        except Exception:
            _fired("guard.feature_error")
        if _trap_post is not None:      # trap_probe: after every feature, on the final reply
            try:
                base = _trap_post(game_state, base)
            except Exception:
                _fired("trap.error")
        if budget.expired():
            _fired("guard.budget_spent")
            return _counters_attach(_fallback(game_state, base))
        return _counters_attach(_free_check_guard(game_state, _shortraise_guard(game_state, _can_raise_guard(game_state, base))))     # last word: never fold when a check is free
    except Exception:
        try:
            _fired("guard.exception")
            return _counters_attach(_fallback(game_state, base))
        except Exception:
            return {"action": "fold"}


if _nm_flag_on():
    _nm_snapshot()
