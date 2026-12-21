"""trap_probe=on: a randomised PROBE (a measurement, not a feature). Idea E56 in IDEAS.md; note docs/season2/notes/trap-probe.md.

After the base and every other feature have produced their final reply, at the first eligible spot of a hand:
  street flop or turn, nothing to call, the final reply is a bet (raise or all_in with nothing owed), exactly one opponent still in the hand,
  and the hand's raw equity against one random hand on this board is at least TRAP_EQ,
a coin seeded from (hand number, street, our cards) says: heads = check instead ("trap"), tails = keep the bet ("bet").
Only the first eligible spot of a hand is randomised; later decisions of the hand play as the base would. The base itself is untouched
(no change to its random stream, caches or state): the equity and the coin use their own seeded streams.

Debug-build log, one row per eligible spot, as counters of that reply (all integers; harnesses add match, hand and the opponent's bot id):
  trap.spot, trap.arm.trap | trap.arm.bet, trap.street (1 flop, 2 turn), trap.pos (1 first to act, 2 last, 0 unknown), trap.pot,
  trap.size (the base bet's amount; the stack for an all_in), trap.allin, trap.opp_seat, trap.f_n / trap.f_d (the opponent's bets / chances when checked
  to on this street, hands before this one, read by the tracker from match_action_log; f_d = -1 when the tracker is not available), trap.eq_milli.
Counters trap.override (the check replaced the bet), trap.error, trap.eq_below (bet spots under the equity bar).
"Checked to": the opponent acts on a street with nothing to call, no bet yet, and someone before him on the street has checked.
"""
import random as _trap_random
from s9.features import FLAGS as _TRAP_FLAGS, legal_guard as _trap_legal, _int as _trap_int, _AUDIT_HOOK as _TRAP_AUDIT
from s9.counters import fired as _trap_fired
from s9.rng import _mix64 as _trap_mix64, _fnv64 as _trap_fnv64
from s9.live import LIVE as _TRAP_LIVE

TRAP_EQ = 0.80
TRAP_SIMS = 1500
_TRAP_ACC = {}        # bot_id -> street -> [bets, chances]
_TRAP_SEEN = set()    # hand numbers already counted
_TRAP_DONE = set()    # hand ids whose first eligible spot has been used
_TRAP_RANKS = "23456789TJQKA"


def _trap_hand_num(hid):
    try:
        i = str(hid).rfind("_h")
        return int(str(hid)[i + 2:]) if i >= 0 else None
    except ValueError:
        return None


def _trap_seed(state, street):
    hn = _trap_hand_num(state.get("hand_id"))
    key = "%s|%s|%s" % (hn if hn is not None else state.get("hand_id"), street, ",".join(sorted(state.get("your_cards") or [])))
    return _trap_mix64(_trap_fnv64(key))


def _trap_equity(cards, board, seed, n=TRAP_SIMS):
    """Raw equity against one random hand on this board (ties count half), Monte Carlo with its own seeded stream."""
    import eval7
    rng = _trap_random.Random(seed ^ 0xA5A5A5A5)
    mine = [eval7.Card(c) for c in cards]
    bd = [eval7.Card(c) for c in board]
    used = set(cards) | set(board)
    deck = [eval7.Card(r + s) for r in _TRAP_RANKS for s in "shdc" if (r + s) not in used]
    need = 5 - len(bd)
    w = 0.0
    for _ in range(n):
        smp = rng.sample(deck, 2 + need)
        fb = bd + smp[2:]
        a, b = eval7.evaluate(mine + fb), eval7.evaluate(smp[:2] + fb)
        w += 1.0 if a > b else (0.5 if a == b else 0.0)
    return w / n


def _trap_scan(cur):
    """Add every finished hand before `cur` that the tracker holds to the per-opponent bet-when-checked-to counts (once each)."""
    tr = getattr(_TRAP_LIVE, "tr", None)
    if tr is None:
        return False
    for h in tr.hand_numbers():
        if h >= cur or h in _TRAP_SEEN:
            continue
        v = tr.get_hand(h)
        if not v or not v.get("complete") or v.get("ambiguous_actions"):
            if cur - h > 40:
                _TRAP_SEEN.add(h)
            continue
        _TRAP_SEEN.add(h)
        street, bet_seen, check_seen = None, False, False
        for a in v.get("actions") or []:
            st = a.get("street")
            if st not in ("flop", "turn", "river"):
                continue
            if st != street:
                street, bet_seen, check_seen = st, False, False
            act = a.get("action")
            if not bet_seen and check_seen and a.get("to_call") == 0 and act in ("check", "raise", "all_in"):
                c = _TRAP_ACC.setdefault(a.get("bot_id"), {}).setdefault(st, [0, 0])
                c[1] += 1
                c[0] += 0 if act == "check" else 1
            if act in ("raise", "all_in"):
                bet_seen = True
            elif act == "check":
                check_seen = True
    return True


def _trap_position(cur, street, me_id):
    """1 = we act first on this street, 2 = last (the opponent has already acted on it), 0 = unknown."""
    try:
        v = getattr(_TRAP_LIVE, "tr", None).get_hand(cur)
        acts = (v or {}).get("actions")
        if acts is None:
            return 0
        return 2 if any(a.get("street") == street and a.get("bot_id") != me_id for a in acts) else 1
    except Exception:
        return 0


def trap_post(state, base):
    """Final-reply hook (s9/main.py), after apply_features. Returns the reply to use."""
    if str(_TRAP_FLAGS.get("trap_probe", "off")) != "on":
        return base
    street = state.get("street")
    hid = state.get("hand_id")
    if street not in ("flop", "turn") or hid in _TRAP_DONE or not isinstance(base, dict):
        return base
    if base.get("action") not in ("raise", "all_in") or _trap_int(state.get("amount_owed")) != 0 or _trap_int(state.get("current_bet")) != 0:
        return base
    me = state.get("seat_to_act")
    players = state.get("players") or []
    opps = [p for p in players if p.get("seat") != me and not p.get("is_folded") and p.get("state") not in ("busted", "folded")]
    if len(opps) != 1:
        return base
    cards, board = list(state.get("your_cards") or []), list(state.get("community_cards") or [])
    if len(cards) != 2 or len(board) != (3 if street == "flop" else 4):
        return base
    seed = _trap_seed(state, street)
    eq = _trap_equity(cards, board, seed)
    if eq < TRAP_EQ:
        _trap_fired("trap.eq_below")
        return base
    _TRAP_DONE.add(hid)
    hn = _trap_hand_num(hid)
    me_id = next((p.get("bot_id") for p in players if p.get("seat") == me), None)
    opp = opps[0]
    fn, fd = 0, -1
    try:
        if hn is not None and _trap_scan(hn):
            c = _TRAP_ACC.get(opp.get("bot_id"), {}).get(street, [0, 0])
            fn, fd = c[0], c[1]
    except Exception:
        fn, fd = 0, -1
    trap = (_trap_mix64(seed ^ 0x5DEECE66D) >> 63) == 1
    _ah = _TRAP_AUDIT[0]
    if _ah is not None and _TRAP_FLAGS.get("audit") is not None:      # audit=l2:<p>: the audit's coin replaces the probe's 50% coin (module "trap": apply = check)
        _chk = {"action": "check"}
        trap = bool(_trap_legal(state, _chk) and _ah.gate(state, "trap", base, _chk))
    allin = base.get("action") == "all_in"
    size = (_trap_int(state.get("your_stack")) + _trap_int(state.get("your_bet_this_street"))) if allin else _trap_int(base.get("amount"))
    _trap_fired("trap.spot")
    _trap_fired("trap.arm.trap" if trap else "trap.arm.bet")
    _trap_fired("trap.street", 1 if street == "flop" else 2)
    _trap_fired("trap.pos", _trap_position(hn, street, me_id) if hn is not None else 0)
    _trap_fired("trap.pot", _trap_int(state.get("pot")))
    _trap_fired("trap.size", size)
    _trap_fired("trap.allin", 1 if allin else 0)
    _trap_fired("trap.opp_seat", _trap_int(opp.get("seat")))
    _trap_fired("trap.f_n", fn)
    _trap_fired("trap.f_d", fd if fd >= 0 else -1)
    _trap_fired("trap.eq_milli", int(round(eq * 1000)))
    if trap:
        chk = {"action": "check"}
        if _trap_legal(state, chk):
            _trap_fired("trap.override")
            return chk
        _trap_fired("trap.rejected")
    return base
