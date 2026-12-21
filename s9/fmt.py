"""fmt_from_game: blinds, big-blind-relative values and seat positions come from the game (default off; bundled only with the flag).

What it does when `fmt_from_game=on` is in FLAGS (every function returns the old behaviour when it is off):
  blinds    resolve(state) -> (small_blind, big_blind). The 2027 request carries `small_blind` and `big_blind`; the 2026 request does not, so the
            blinds are read from the posted entries of `action_log` (the engine puts small_blind and big_blind there at the start of every hand) and the
            largest big blind seen so far is kept (a short big blind posts less than nominal). Nothing seen: 50/100, the 2026 constants.
  features  features_state(state): the request the build-time features (EV rungs) read; it carries `small_blind` and `big_blind` whenever the real request
            did not. The tracker, the live model and the base decision keep the real request.
  chips     chip_ref(state, x) and chip_scale(state): the EV tables hold chips measured at a 100-chip big blind. Every decision rule on them is homogeneous
            of degree one in chips, so chip_ref expresses a chip amount of this game in table chips (x * 100 / big_blind) and chip_scale is big_blind / 100.
  seats     position_name(n, offset): table sizes of 7 to 10 seats map onto the six-seat names: the button, small blind and big blind keep theirs, the
            last two seats before the button are the cutoff and the hijack, every other seat plays as the earliest position (LJ).
            2 to 6 seats are unchanged (the base's own maps).
At six seats, 50/100 blinds and the 10,000 start every function here returns exactly what the build returns without the flag.
"""
from s9.features import fmt_from_game_on as _fm_flag
from s9.counters import fired as _fm_fired

_FM_REF_BB = 100
_FM_SEEN = {"sb": 0, "bb": 0}      # largest posted small / big blind seen so far (match-wide; the blinds of a table do not change)


def _fm_pos_int(x):
    return isinstance(x, int) and not isinstance(x, bool) and x > 0


def resolve(state):
    """(small_blind, big_blind) of this game: request keys when valid, else the posted blinds of `action_log`, else 50/100."""
    sbk, bbk = state.get("small_blind"), state.get("big_blind")
    if _fm_pos_int(sbk) and _fm_pos_int(bbk) and sbk <= bbk:
        _FM_SEEN["sb"], _FM_SEEN["bb"] = sbk, bbk
        return sbk, bbk
    for e in state.get("action_log") or []:
        a = e.get("action")
        amt = e.get("amount")
        if not _fm_pos_int(amt):
            continue
        if a == "big_blind" and amt > _FM_SEEN["bb"]:
            _FM_SEEN["bb"] = amt
        elif a == "small_blind" and amt > _FM_SEEN["sb"]:
            _FM_SEEN["sb"] = amt
    bb = _FM_SEEN["bb"] or 100
    sb = _FM_SEEN["sb"] or (bb // 2 if _FM_SEEN["bb"] else 50)
    return min(sb, bb), bb


def blinds_bb(state):
    """The game's big blind, or None when the flag is off (callers then keep their own constant)."""
    if not _fm_flag():
        return None
    return resolve(state)[1]


def features_state(state):
    """The request for the features: `state` itself when the flag is off or both blind keys are valid, else a shallow copy that carries them."""
    if not _fm_flag():
        return state
    try:
        sb, bb = resolve(state)
        if _fm_pos_int(state.get("small_blind")) and _fm_pos_int(state.get("big_blind")):
            return state
        out = dict(state)
        out["small_blind"], out["big_blind"] = sb, bb
        if bb != _FM_REF_BB:
            _fm_fired("fmt.blinds_not_100")
        return out
    except Exception:
        return state


def chip_scale(state):
    """big_blind / 100 (1.0 when the flag is off or the big blind is 100)."""
    bb = blinds_bb(state)
    if not bb or bb == _FM_REF_BB:
        return 1.0
    return bb / float(_FM_REF_BB)


def chip_ref(state, x):
    """`x` chips of this game expressed in 100-chip-big-blind table chips; `x` itself when the flag is off or the big blind is 100."""
    bb = blinds_bb(state)
    if not bb or bb == _FM_REF_BB:
        return x
    return x * float(_FM_REF_BB) / bb


def position_name(n, offset):
    """Position label for a table of n >= 7 seats, `offset` seats after the button (0 button, 1 small blind, 2 big blind); None when the flag is off or n < 7."""
    if n < 7 or not _fm_flag():
        return None
    if offset == 0:
        return "BTN"
    if offset == 1:
        return "SB"
    if offset == 2:
        return "BB"
    if offset == n - 1:
        return "CO"
    if offset == n - 2:
        return "HJ"
    return "LJ"
