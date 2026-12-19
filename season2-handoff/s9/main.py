"""skantbot9 entry point: decide(game_state). Never raises.

Order inside one decision: budget starts, private rng advances, tracker (if the module
is present) sees the message inside a guard, then the legacy base decides, then build-time features (s9/features.py) may override. If anything
throws or the budget is spent the reply is a safe legal action.
"""
from s9.budget import budget_begin as _budget_begin
from s9.counters import fired as _fired, counters_reset as _counters_reset, attach as _counters_attach
from s9.features import apply_features as _apply_features, free_check_guard as _free_check_guard, can_raise_guard as _can_raise_guard
from s9.rng import rng_begin_decision as _rng_begin_decision
from s9.legacy_base import legacy_decide as _legacy_decide, equity_vs_random as _warm_equity
import random as _random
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
        return base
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


def decide(game_state):
    base = None
    try:
        kind = game_state.get("type") if isinstance(game_state, dict) else None
        if kind == "warmup":
            return _warmup()
        if kind != "action_request":
            return {"ok": True}
        _counters_reset()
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
        return _counters_attach(_free_check_guard(game_state, _can_raise_guard(game_state, base)))     # last word: never fold when a check is free
    except Exception:
        try:
            _fired("guard.exception")
            return _counters_attach(_fallback(game_state, base))
        except Exception:
            return {"action": "fold"}
