"""Build-time feature registry.

A feature is a function  f(state, ctx, base, param) -> reply dict or None.  It sees the
action request, a shared context (cheap preflop facts, parsed once per decision) and the
base decision, and may return an override. A feature runs only when its flag is present in
FLAGS, which tools/bundle.py writes at build time (`--flags name=value,...`). With FLAGS
empty, apply_features() returns the base reply untouched and runs no feature code, so the
bundle plays exactly as the base.

Every override passes legal_guard() (amount inside [min_raise_to, stack + bet], call only
when something is owed, check only when free) and is counted under the feature's own name
with fired(name) when it differs from the base reply. A rejected override is counted as
`<name>.rejected` and the base reply stands. A feature that throws is counted as
`<name>.error` and the base reply stands.
"""
from s9.counters import fired as _ffired

FLAGS = {}          # tools/bundle.py rewrites this line; {} = every feature off

_REGISTRY = []      # (name, function), in registration order = priority order
_BLINDS = ("small_blind", "big_blind")


def feature(name):
    def deco(fn):
        _REGISTRY.append((name, fn))
        return fn
    return deco


def validate_flag(name, value):
    """Build-time check (tools/bundle.py): raises ValueError for an unknown feature or a bad value."""
    if name == GUARD_FREE_CHECK_FLAG:
        if str(value) not in ("on", "off"):
            raise ValueError("%s must be on or off, got %r" % (GUARD_FREE_CHECK_FLAG, value))
        return
    if name in (GUARD_CAN_RAISE_FLAG, STACK_FROM_GAME_FLAG, FMT_FROM_GAME_FLAG, SEATED_COUNT_FLAG, REANCHOR_FLAG, TRAP_PROBE_FLAG):
        if str(value) not in ("on", "off"):
            raise ValueError("%s must be on or off, got %r" % (name, value))
        return
    if name == GATE_FLAG:
        if not str(value).isdigit() or not 2 <= int(value) <= 6:
            raise ValueError("%s must be an integer 2..6, got %r" % (GATE_FLAG, value))
        return
    if name not in dict(_REGISTRY):
        raise ValueError("unknown feature %r (known: %s)" % (name, ", ".join(n for n, _ in _REGISTRY)))
    check = _VALUE_CHECKS.get(name)
    if check:
        check(value)


_VALUE_CHECKS = {}
_TERMINAL = set()      # feature names whose decision is final: when one of them applies and agrees with the base, later features do not run

# Optional gate (not a feature): `sh_gate=N` in FLAGS turns every feature off unless at most N players are still in the
# match (len(state["players"]): the engine deals only players with chips). Absent = no gate, no extra code runs.
GATE_FLAG = "sh_gate"

# Final-reply guard (s9/main.py): default ON; `guard_free_check=off` in FLAGS restores the old reply.
GUARD_FREE_CHECK_FLAG = "guard_free_check"


# Format flags (default OFF; absent = no extra code runs).
# guard_can_raise=on: a raise or all-in reply to a request whose can_raise is false becomes a call (chips owed) or a check.
# stack_from_game=on: s9/legacy_base.py takes the match starting stack from the hero's first request instead of 10,000.
GUARD_CAN_RAISE_FLAG = "guard_can_raise"
STACK_FROM_GAME_FLAG = "stack_from_game"


def stack_from_game_on():
    return str(FLAGS.get(STACK_FROM_GAME_FLAG, "off")) == "on"


# fmt_from_game=on: blinds, big-blind-relative values and seat positions come from the game (s9/fmt.py); default off.
FMT_FROM_GAME_FLAG = "fmt_from_game"


# seated_count=on: s9/legacy_base.py counts players dealt into the hand (not players still unfolded) for the heads-up branch and field widening; default off.
SEATED_COUNT_FLAG = "seated_count"


def seated_count_on():
    return str(FLAGS.get(SEATED_COUNT_FLAG, "off")) == "on"


# reanchor=on: s9/tracker.py replaces chained hand-start stacks by the ones the request shows when they disagree (stacks reset or topped up between hands); default off.
REANCHOR_FLAG = "reanchor"

# trap_probe=on: s9/trap.py, the randomised trap-or-bet measurement of idea E56 (a probe, not a feature); default off, bundled only with the flag, needs --live-model.
TRAP_PROBE_FLAG = "trap_probe"


def reanchor_on():
    return str(FLAGS.get(REANCHOR_FLAG, "off")) == "on"


def fmt_from_game_on():
    return str(FLAGS.get(FMT_FROM_GAME_FLAG, "off")) == "on"


def can_raise_guard(state, reply):
    """Raise/all-in sent while the request says can_raise is false (2027 requests only; 2026 has no such key) becomes a
    call when chips are owed and a check when none are (counted `guard.can_raise`). The 2027 engine would do the same."""
    try:
        if str(FLAGS.get(GUARD_CAN_RAISE_FLAG, "off")) != "on":
            return reply
        if not isinstance(reply, dict) or reply.get("action") not in ("raise", "all_in"):
            return reply
        if state.get("can_raise") is False:
            _ffired("guard.can_raise")
            return {"action": "call"} if _int(state.get("amount_owed")) > 0 else {"action": "check"}
    except Exception:
        pass
    return reply


def free_check_guard(state, reply):
    """A fold when checking is free becomes a check (counted `guard.free_check`). Both request formats carry can_check
    and amount_owed (2027 adds can_raise only); without can_check, nothing owed means a free check."""
    try:
        if str(FLAGS.get(GUARD_FREE_CHECK_FLAG, "on")) == "off":
            return reply
        if not isinstance(reply, dict) or reply.get("action") != "fold":
            return reply
        free = state["can_check"] if "can_check" in state else _int(state.get("amount_owed"), 1) == 0
        if free is True:
            _ffired("guard.free_check")
            return {"action": "check"}
    except Exception:
        pass
    return reply


def _int(x, default=0):
    try:
        return int(x)
    except (TypeError, ValueError):
        return default


def legal_guard(state, reply):
    """True when `reply` is a legal action for this request (min_raise_to, amount_owed, your_stack)."""
    try:
        if not isinstance(reply, dict):
            return False
        act = reply.get("action")
        owed = _int(state.get("amount_owed"))
        if act == "fold":
            return True
        if act == "check":
            return owed == 0
        if act == "call":
            return owed > 0
        if act == "all_in":
            return _int(state.get("your_stack")) > 0
        if act == "raise":
            amt = reply.get("amount")
            if not isinstance(amt, int) or isinstance(amt, bool):
                return False
            stack, bet = _int(state.get("your_stack")), _int(state.get("your_bet_this_street"))
            return stack > owed and _int(state.get("min_raise_to")) <= amt <= stack + bet
        return False
    except Exception:
        return False


def make_ctx(state):
    """Preflop facts shared by features. Cheap: one pass over action_log."""
    log = state.get("action_log") or []
    me = state.get("seat_to_act")
    acts = [a for a in log if a.get("action") not in _BLINDS]
    return {
        "street": state.get("street"),
        "me": me,
        "acts": acts,
        "raises": [a for a in acts if a.get("action") in ("raise", "all_in")],
        "calls": [a for a in acts if a.get("action") == "call"],
        "i_acted": any(a.get("seat") == me for a in acts),
    }


def apply_features(state, base):
    if not FLAGS:
        return base
    gate = FLAGS.get(GATE_FLAG)
    if gate is not None:
        try:
            if len(state.get("players") or []) > int(gate):
                return base
        except Exception:
            return base
    ctx = None
    for name, fn in _REGISTRY:
        param = FLAGS.get(name)
        if param is None:
            continue
        try:
            if ctx is None:
                ctx = make_ctx(state)
            ov = fn(state, ctx, base, param)
        except Exception:
            _ffired(name + ".error")
            continue
        if ov is None or ov == base:
            if ov is not None and name in _TERMINAL:
                return base
            continue
        if not legal_guard(state, ov):
            _ffired(name + ".rejected")
            continue
        _ffired(name)
        return ov
    return base


# ---------------------------------------------------------------------------------------
# probe_reraise: a crude PROBE, not a strategy. Measures how many chips unconditional
# re-raising of a single opener is worth against agents that fold too much.
# Value "<size>:<filter>"; size in {min, 3x}, filter in {any, top50}.
# ---------------------------------------------------------------------------------------
_TOP50 = None


def _chen(r1, r2, suited):
    """Chen formula score for ranks r1 >= r2 (0=deuce .. 12=ace)."""
    pts = {12: 10.0, 11: 8.0, 10: 7.0, 9: 6.0}.get(r1, (r1 + 2) / 2.0)
    if r1 == r2:
        return max(5.0, 2 * pts)
    if suited:
        pts += 2
    gap = r1 - r2 - 1
    pts -= {0: 0, 1: 1, 2: 2, 3: 4}.get(gap, 5)
    if gap <= 1 and r1 < 10:
        pts += 1
    return float(-(-pts // 1))


def _top50_classes():
    """The set of (high rank, low rank, suited) classes covering the better half of the 1326 combos by Chen score."""
    global _TOP50
    if _TOP50 is None:
        cls = []
        for r1 in range(13):
            for r2 in range(r1 + 1):
                if r1 == r2:
                    cls.append((_chen(r1, r2, False), r1, r2, False, 6))
                else:
                    cls.append((_chen(r1, r2, True), r1, r2, True, 4))
                    cls.append((_chen(r1, r2, False), r1, r2, False, 12))
        cls.sort(key=lambda c: (-c[0], -c[1], -c[2], not c[3]))
        keep, acc = set(), 0
        for sc, r1, r2, s, n in cls:
            if acc >= 663:      # half of 1326 combos
                break
            keep.add((r1, r2, s))
            acc += n
        _TOP50 = keep
    return _TOP50


def _in_top50(cards):
    rk = "23456789TJQKA"
    a, b = cards[0], cards[1]
    r1, r2 = rk.index(a[0]), rk.index(b[0])
    if r1 < r2:
        r1, r2 = r2, r1
    return (r1, r2, a[1] == b[1] and a[0] != b[0]) in _top50_classes()


def _check_probe(value):
    size, _, filt = str(value).partition(":")
    if size not in ("min", "3x") or filt not in ("any", "top50"):
        raise ValueError("probe_reraise value must be <min|3x>:<any|top50>, got %r" % value)


_VALUE_CHECKS["probe_reraise"] = _check_probe


@feature("probe_reraise")
def _probe_reraise(state, ctx, base, param):
    size, filt = (str(param).split(":") + ["any"])[:2]
    if ctx["street"] != "preflop" or ctx["i_acted"] or ctx["calls"] or len(ctx["raises"]) != 1:
        return None
    if ctx["raises"][0].get("seat") == ctx["me"] or _int(state.get("amount_owed")) <= 0:
        return None
    if filt == "top50" and not _in_top50(state.get("your_cards") or []):
        return None
    mn = _int(state.get("min_raise_to"))
    mx = _int(state.get("your_stack")) + _int(state.get("your_bet_this_street"))
    if mx < mn:
        return None
    amt = mn if size == "min" else max(mn, 3 * _int(state.get("current_bet")))
    if amt >= mx:
        return {"action": "all_in"}
    return {"action": "raise", "amount": int(amt)}
