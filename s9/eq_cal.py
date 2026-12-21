"""eq_cal: calibrated equity at stack-committing decisions after the flop. Build flag `eq_cal=<off|veto|veto_calls|sub>` (needs `--live-model`; `off` = bundled, never acts).
Notes: docs/season2/notes/eq-cal-v1.md. Table and generator: s9/eq_cal_tables.py, results/experiments/eqcal/.

Why: two autopsies with every card known (docs/season2/notes/bust-autopsy-ev3g.md, forecast-bust-autopsy.md) found the base's own equity
estimate far above the truth at the decision that commits the stack (own 0.63, true 0.19 after the flop on the rival field).

Calibration table: the mean TRUE equity (against the actual hands still in) of the hero's hand, binned only by what the bot knows:
street, made-hand class relative to the board, what is faced (size band of the bet relative to the pot before it, or a raise of our own
bet), opponents' bets and raises after the flop so far, heads-up or multi-way, single-raised or re-raised pot before the flop. Two tables
of the same shape: FACE (we face a bet: equity against every opponent still in) and BET (our own bet or raise: equity against the
opponents who called or raised it, "equity when called"). Thin cells were shrunk toward their parent cell by the generator.

Trigger: after the flop, the base action is a call / bet / raise that takes our total commitment in the hand past a quarter of the
hand-start stack, or a heads-up river call of a bet over half the pot.
  veto  facing a bet: keep a call only if FACE >= the call's price, else fold; keep a raise only if BET >= the price of the all-in it
        leads to, else call if FACE >= the call's price, else fold. Our own bet (nothing owed): if BET < 0.5, cut the size so the
        commitment stays at or under a quarter of the hand-start stack, or check when that leaves less than a third of the pot.
  sub   re-run the base's own postflop decision with its equity estimate replaced by the calibrated value (FACE when a bet is owed,
        BET when nothing is owed) and take what it returns.
  veto_calls  the call rule of veto only (calls, including the heads-up river call); bets and raises are left alone (counted, not changed).
Plain chip odds, no survival margin.

Debug counters (`eqc.*`): view_bad, trig, trig.<kind> (call / raise / bet / rivhu), base.<action>, own_milli, cal_milli, price_milli,
final.<action>, changed, changed.<kind>, cell.<face|bet>.<index> (for the feature-equality check), no_eq.
"""
from s9.features import feature, _int, _VALUE_CHECKS as _EQC_VALUE_CHECKS, _AUDIT_HOOK as _EQC_AUDIT
from s9.counters import fired as _eqc_fired
from s9.legacy_base import LAST_EQ as _EQC_LAST_EQ
from s9.legacy_base import rerun_postflop_with_eq as _eqc_rerun
try:
    from s9.live import LIVE as _EQC_LIVE
except ImportError:
    _EQC_LIVE = None
try:
    from s9.eq_cal_tables import EQC_FACE as _EQC_FACE, EQC_BET as _EQC_BET
except ImportError:
    _EQC_FACE = _EQC_BET = None

EQC_RANKS = "23456789TJQKA"
EQC_STREETS = ("flop", "turn", "river")
EQC_QUARTER = 0.25

# ---------------------------------------------------------------------------------------------------- made-hand class
# 0 nothing; 1 draw (flush draw or two-way straight draw, flop and turn); 2 weak pair (pair below the top board card, pocket pair under it);
# 3 top pair, kicker below T; 4 top pair, kicker T or better; 5 overpair; 6 two pair (both hole cards paired with the board);
# 7 set or trips; 8 straight or flush (a hole card in it); 9 full house or better (a hole card in it).
# A pair on a paired board is classed by our own pair only (the board pair is nobody's); trips with one hole card is 7.
EQC_NCLS = 10


def _eqc_straight_high(rset):
    """Highest straight top rank (0..12) in a set of ranks, ace low allowed; -1 when none."""
    rs = set(rset)
    if 12 in rs:
        rs.add(-1)
    best = -1
    for top in range(12, 2, -1):
        if all((top - i) in rs for i in range(5)):
            best = top
            break
    return best


def eqc_class(hole, board):
    """Made-hand class 0..9 of the two hole cards on the board (3 to 5 cards). Pure function of the card strings."""
    hr = [EQC_RANKS.index(c[0]) for c in hole]
    hs = [c[1] for c in hole]
    br = [EQC_RANKS.index(c[0]) for c in board]
    bs = [c[1] for c in board]
    allr = hr + br
    alls = hs + bs
    cnt = {}
    for r in allr:
        cnt[r] = cnt.get(r, 0) + 1
    bcnt = {}
    for r in br:
        bcnt[r] = bcnt.get(r, 0) + 1
    # full house or better with a hole card in it
    trips = [r for r, n in cnt.items() if n >= 3]
    if any(cnt[r] >= 4 and r in hr for r in cnt):
        return 9
    for t in trips:
        for p, n in cnt.items():
            if p != t and n >= 2 and (t in hr or p in hr):
                return 9
    # flush with a hole card
    for s in set(hs):
        if alls.count(s) >= 5:
            return 8
    # straight better than the board's own
    if _eqc_straight_high(allr) > _eqc_straight_high(br):
        return 8
    # set or trips
    if any(t in hr for t in trips):
        return 7
    top = max(br)
    if hr[0] != hr[1] and bcnt.get(hr[0], 0) >= 1 and bcnt.get(hr[1], 0) >= 1:
        return 6
    if hr[0] == hr[1]:
        return 5 if hr[0] > top else 2
    paired = [r for r in hr if bcnt.get(r, 0) >= 1]
    if paired:
        r = paired[0]
        if r == top:
            kick = hr[1] if hr[0] == r else hr[0]
            return 4 if kick >= EQC_RANKS.index("T") else 3
        return 2
    if len(board) < 5:
        for s in set(hs):
            if alls.count(s) == 4:
                return 1
        outs = 0
        base = _eqc_straight_high(allr)
        for x in range(13):
            if x in cnt:
                continue
            if _eqc_straight_high(allr + [x]) > max(base, _eqc_straight_high(br + [x])):
                outs += 1
        if outs >= 2:
            return 1
    return 0


# ---------------------------------------------------------------------------------------------------- cell
# face band (FACE table): the bet faced relative to the pot before it: <0.4, 0.4-0.8, 0.8-1.3, >=1.3; 4 = they raised our bet.
# size band (BET table): chips we add relative to the pot before them: same edges; 4 = our raise over a bet.
EQC_EDGES = (0.4, 0.8, 1.3)
EQC_NFACE = 5
EQC_NAGG = 4               # opponents' bets and raises after the flop so far: 0, 1, 2, 3+
EQC_DIMS = (3, EQC_NCLS, EQC_NFACE, EQC_NAGG, 2, 2)      # street, class, face/size band, opp aggression, multi-way, re-raised pot
EQC_NCELL = 1
for _d in EQC_DIMS:
    EQC_NCELL *= _d


def eqc_band(x):
    for i, e in enumerate(EQC_EDGES):
        if x < e:
            return i
    return len(EQC_EDGES)


def eqc_cell(street, hole, board, band, n_agg, multiway, reraised):
    """Flat index into EQC_DIMS (row-major)."""
    v = (EQC_STREETS.index(street), eqc_class(hole, board), int(band), min(int(n_agg), EQC_NAGG - 1), 1 if multiway else 0, 1 if reraised else 0)
    i = 0
    for x, d in zip(v, EQC_DIMS):
        i = i * d + x
    return i


def eqc_aggressive(action, put_in, to_call):
    """A raise, or an all-in that put in more than was owed."""
    return action == "raise" or (action == "all_in" and _int(put_in) > _int(to_call))


def eqc_history(actions, me):
    """(preflop raises by anyone, opponents' bets and raises after the flop) from a list of action dicts with street, bot_id, action, put_in, to_call."""
    pre = post = 0
    for a in actions:
        if not eqc_aggressive(a.get("action"), a.get("put_in"), a.get("to_call")):
            continue
        if a.get("street") == "preflop":
            pre += 1
        elif a.get("bot_id") != me:
            post += 1
    return pre, post


# ---------------------------------------------------------------------------------------------------- the rule
def _check_eqc(value):
    if str(value) not in ("off", "veto", "veto_calls", "sub", "veto_nt", "veto_tr"):
        raise ValueError("eq_cal value must be off, veto, veto_calls, sub, veto_nt or veto_tr, got %r" % value)


_EQC_VALUE_CHECKS["eq_cal"] = _check_eqc


def eqc_value(table, cell):
    return None if table is None or cell is None else table[cell] / 1000.0


def _eqc_view(L):
    """(current-hand view, full tracker record) or (None, None) when missing or doubted."""
    try:
        v = L.current_hand()
        if not v or any(f != "incomplete" for f in (v.get("tracker_flags") or [])) or not isinstance(v.get("actions"), list):
            return None, None
        hv = L.tr.get_hand(v["hand_num"])
        if not hv or not hv.get("start_stacks") or not hv.get("invested"):
            return None, None
        return v, hv
    except Exception:
        return None, None


def eqc_decide(state, base, param, actions, S0, inv0, face_tab=None, bet_tab=None, rerun=None):
    """The rule on one request. `actions` = tracker action dicts of this hand so far; S0 / inv0 = our hand-start stack and chips in
    the hand before this decision. Returns (override or None, info dict for the counters). Pure apart from `rerun` (sub only)."""
    face_tab = _EQC_FACE if face_tab is None else face_tab
    bet_tab = _EQC_BET if bet_tab is None else bet_tab
    info = {}
    street = state.get("street")
    act = base.get("action")
    owed_full, stack = _int(state.get("amount_owed")), _int(state.get("your_stack"))
    my_bet, cur_bet, pot = _int(state.get("your_bet_this_street")), _int(state.get("current_bet")), _int(state.get("pot"))
    owed = min(owed_full, stack)
    if act == "call" and owed > 0:
        add = owed
    elif act == "raise":
        add = min(_int(base.get("amount")) - my_bet, stack)
    elif act == "all_in":
        add = stack
    else:
        return None, None
    if add <= 0:
        return None, None
    aggressive = add > owed_full
    kind = ("raise" if owed_full > 0 else "bet") if aggressive else "call"
    me_seat = state.get("seat_to_act")
    players = state.get("players") or []
    me = next((p for p in players if p.get("seat") == me_seat), None)
    if me is None:
        return None, None
    live = [p for p in players if p.get("seat") != me_seat and not p.get("is_folded") and p.get("state") not in ("busted", "folded")]
    n_opp = len(live)
    over_half = owed_full > 0 and owed_full / float(max(1, pot - owed_full)) > 0.5
    rivhu = kind == "call" and street == "river" and n_opp == 1 and over_half
    if not (inv0 + add > EQC_QUARTER * S0 or rivhu):
        return None, None
    info["kind"] = "rivhu" if (rivhu and not inv0 + add > EQC_QUARTER * S0) else kind
    info["base"] = act
    pre, agg = eqc_history(actions, me.get("bot_id"))
    hole, board = state.get("your_cards") or [], state.get("community_cards") or []
    multi, rr = n_opp > 1, pre >= 2
    cf = cb = None
    if owed_full > 0:
        band = 4 if my_bet > 0 else eqc_band(owed_full / float(max(1, pot - owed_full)))
        cf = eqc_cell(street, hole, board, band, agg, multi, rr)
    if aggressive:
        band = 4 if owed_full > 0 else eqc_band(add / float(max(1, pot)))
        cb = eqc_cell(street, hole, board, band, agg, multi, rr)
    face, bet = eqc_value(face_tab, cf), eqc_value(bet_tab, cb)
    info.update({"cf": cf, "cb": cb})
    call_price = owed / float(pot - (owed_full - owed) + owed) if owed > 0 else None
    allin_price = None
    if aggressive:
        mine = stack + my_bet
        opp_max = max([_int(p.get("stack")) + _int(p.get("bet_this_street")) for p in live] or [0])
        e_ = min(mine, opp_max)
        hero_add, opp_add = max(0, e_ - my_bet), max(0, e_ - cur_bet)
        allin_price = hero_add / float(max(1, pot + hero_add + opp_add))
    new = None
    if str(param) == "veto_calls":            # the call rule (and the heads-up river call rule) only; bets and raises are left alone
        if kind == "call":
            info["cal"], info["price"] = face, call_price
            new = None if face >= call_price else {"action": "fold"}
    elif str(param) in ("veto", "veto_nt", "veto_tr"):      # veto_nt: no own-bet trims; veto_tr: the own-bet trims only (audit test builds, s9/audit.py); veto = both
        if kind == "call" and str(param) != "veto_tr":
            info["cal"], info["price"] = face, call_price
            new = None if face >= call_price else {"action": "fold"}
        elif kind == "raise" and str(param) != "veto_tr":
            info["cal"], info["price"] = bet, allin_price
            if bet < allin_price:
                new = {"action": "call"} if face >= call_price else {"action": "fold"}
        elif kind == "bet" and str(param) != "veto_nt":
            info["cal"], info["price"] = bet, 0.5
            if bet < 0.5:
                allowed = int(EQC_QUARTER * S0) - inv0
                if allowed < add:
                    if allowed < pot / 3.0 or my_bet + allowed < _int(state.get("min_raise_to")):
                        new = {"action": "check"}
                    else:
                        new = {"action": "raise", "amount": int(my_bet + allowed)}
    elif str(param) == "sub":
        e = face if owed_full > 0 else bet
        info["cal"], info["price"] = e, (call_price if kind == "call" else allin_price if kind == "raise" else 0.5)
        r = rerun(state, e) if rerun is not None else None
        if isinstance(r, dict) and r != base:
            new = r
    info["final"] = (new or base).get("action")
    return new, info


def _eqc_run(state, base, param):
    if str(param) == "off" or not isinstance(base, dict) or state.get("street") not in EQC_STREETS:
        return None
    if base.get("action") not in ("call", "raise", "all_in"):
        return None
    L = _EQC_LIVE
    if L is None or not L._ok() or _EQC_FACE is None:
        return None
    v, hv = _eqc_view(L)
    if v is None:
        _eqc_fired("eqc.view_bad")
        return None
    me = v.get("me")
    S0, inv0 = _int(hv["start_stacks"].get(me), -1), _int(hv["invested"].get(me), -1)
    if S0 <= 0 or inv0 < 0 or S0 - inv0 != _int(state.get("your_stack")):
        _eqc_fired("eqc.view_bad")
        return None
    new, info = eqc_decide(state, base, param, v["actions"], S0, inv0, rerun=_eqc_rerun)
    if info is None:
        return None
    if new is not None and _EQC_AUDIT[0] is not None and not _EQC_AUDIT[0].gate(state, "trim" if info["kind"] == "bet" else "eq_cal", base, new):     # audit coin: withheld
        new = None
        info["final"] = base.get("action")
    _eqc_fired("eqc.trig")
    _eqc_fired("eqc.trig." + info["kind"])
    _eqc_fired("eqc.base." + str(info["base"]))
    eqv = _EQC_LAST_EQ
    if eqv[0] == state.get("hand_id") and eqv[1] == state.get("street") and eqv[2] == len(state.get("action_log") or []) and eqv[3] is not None:
        _eqc_fired("eqc.own_milli", int(round(1000 * float(eqv[3]))))
    else:
        _eqc_fired("eqc.no_eq")
    if info.get("cal") is not None:
        _eqc_fired("eqc.cal_milli", int(round(1000 * info["cal"])))
    if info.get("price") is not None:
        _eqc_fired("eqc.price_milli", int(round(1000 * info["price"])))
    if info.get("cf") is not None:
        _eqc_fired("eqc.cellf", info["cf"] + 1)
    if info.get("cb") is not None:
        _eqc_fired("eqc.cellb", info["cb"] + 1)
    _eqc_fired("eqc.final." + str(info["final"]))
    if new is not None:
        _eqc_fired("eqc.changed")
        _eqc_fired("eqc.changed." + info["kind"])
    return new


@feature("eq_cal")
def _eq_cal(state, ctx, base, param):
    return _eqc_run(state, base, param)
