"""Turn an abstract hand record into opponent-model observations (bot_id, key, outcome).

Abstract hand record (plain dict):
  players        list of bot ids dealt in
  preflop_order  bot ids in preflop acting order (first to act ... SB, BB last; heads-up: SB first, BB last)
  sb, bb         bot ids;  blinds {bot_id: chips posted};  bb_amount int
  actions        ordered list of dicts: bot_id, street (0 preflop..3 river), action (fold/check/call/raise/all_in),
                 put_in (chips added), pot_before, to_call (chips owed before acting), stack_before

Adapters: from_real_hand (tools.real_logs.Hand), from_engine_events (official engine hand record),
from_tracker_view (s9.tracker.Tracker.get_hand output).

Keys are strings "<base>|<flag>"; `model_key` merges sparse flags. Outcome indices per base in OUTCOMES.
Standard library only. Never raises: bad hands give [].
"""
from __future__ import annotations

FOLD, CALL, RAISE = 0, 1, 2
K_MAX = 6

# outcome labels per base-key family
_FIRST = ("fold", "limp", "raise")
_FACE = ("fold", "call", "raise")
_BET = ("check", "bet")
OUTCOMES = {}

POT_BUCKETS = (0.4, 0.8, 1.3)          # bet / pot
STK_BUCKETS = (0.10, 0.25, 0.50)       # call / stack
OPEN_BINS = (2.25, 2.75, 3.25, 4.5)    # opening raise in BB: <2.25, 2.5, 3, 3.25-4.5, >4.5
RR_PRE_BINS = (2.5, 3.25, 4.25)        # re-raise multiple of the bet faced
RR_POST_BINS = (2.0, 2.75, 3.5)
BET_BINS = POT_BUCKETS                 # bet / pot
AUX_PREFIX = ("fbs_", "pb_", "lv_")    # alternative keying of an observation already counted (fbs_; lv_ = by raise level or blind seat, s9/lv_keys.py), or a count read by one rule only (pb_, s9/ev_postflop.py): prediction only


def _bin(x, edges):
    for i, e in enumerate(edges):
        if x < e:
            return i
    return len(edges)


def regime(n):
    return "r6" if n >= 5 else ("r4" if n >= 3 else "r2")


def is_aux(key):
    return key.startswith(AUX_PREFIX)


def base_of(key):
    return key.split("|", 1)[0]


def n_outcomes(base):
    if base.startswith("sz_open"):
        return 5
    if base.startswith("sz_rr_pre"):
        return 4
    if base.startswith("sz_rr_post"):
        return 4
    if base.startswith("sz_bet"):
        return 4
    if base.startswith("crash"):
        return 2
    if base.startswith(("cbet_", "probe_")):
        return 2
    return 3


# --------------------------------------------------------------------------------------------- merging
def model_key(base, hu, reg):
    """Merge rule (fixed after counting keys on FIT; see docs). Flags kept only where they carry signal:
    preflop first-in already encodes table size by players behind, so no flags there; facing-raise keys keep the
    regime; postflop keys keep pot type (HU vs multiway); streets turn+river are merged; stack-share keys
    are merged over streets."""
    b = base
    if b.startswith("pf_first"):
        return b
    if b.startswith("pf_"):
        if b == "pf_own_vs_rr2":            # 0.07 per 100 hands: merged into pf_own_vs_rr1
            b = "pf_own_vs_rr1"
        return b + "|" + reg
    if b.startswith("pb_"):                 # answer to the first bet of a street in a heads-up spot (ev_stab, ev_cbet)
        return b + "|hu"
    if b.startswith("lv_"):                 # a preflop answer filed a second time, by the level of the player's own raise or by its blind seat (s9/lv_keys.py): regime kept, as the pf_ key it refines
        return b + "|" + reg
    if b.startswith(("crash", "sz_")):
        return b.replace("_turn", "_late").replace("_river", "_late")
    # postflop: merge turn+river
    b = b.replace("_turn", "_late").replace("_river", "_late")
    b = b.replace("_p3", "_p2")            # bets above 1.3 pot are 0.3 per 100 hands: merged with 0.8-1.3
    if b.startswith("fbs_"):
        b = b.replace("_flop", "").replace("_late", "")
    return b + "|" + ("hu" if hu else "mw")


# --------------------------------------------------------------------------------------------- core
def observe_hand(hand, raw=False):
    """-> list of (bot_id, key, outcome). raw=True returns (bot_id, base, outcome, hu, regime) tuples."""
    try:
        return _observe(hand, raw)
    except Exception:
        return []


def _observe(hand, raw):
    out = []
    players = list(hand["players"])
    n = len(players)
    if n < 2:
        return out
    reg = regime(n)
    order = list(hand["preflop_order"])
    sb, bb = hand["sb"], hand["bb"]
    bbamt = hand.get("bb_amount") or max(hand["blinds"].values() or [100]) or 100
    folded = set()
    street_in = dict(hand["blinds"])           # chips in on current street
    cur_bet = max(street_in.values()) if street_in else 0
    street = 0
    n_raises = 0                               # raises this street (preflop: raises so far)
    n_limps = 0
    last_raise_bet_before = 0
    own_last_raise_idx = {}                    # bot -> n_raises count right after its last raise (this street)
    open_behind = None
    aggressor_prev = None                      # last bettor/raiser of previous street
    aggressor_cur = None
    street_bettor = None                       # first bettor this street
    pos_idx = {b: i for i, b in enumerate(order)}
    pf_raiser_last = None
    prev_ct = False                            # the street before this one (a postflop street) had no bet or raise
    pf_call_at = {}                            # bot -> raises so far at its last preflop call (0 = a limp)
    pf_callers1 = 0                            # preflop calls of the first raise so far

    def emit(bot, base, outc, hu):
        if raw:
            out.append((bot, base, outc, hu, reg))
        else:
            out.append((bot, model_key(base, hu, reg), outc))

    for a in hand["actions"]:
        bot, st, act = a["bot_id"], a["street"], a["action"]
        put, pot_b, owed, stk = a["put_in"], a["pot_before"], a["to_call"], a["stack_before"]
        if st != street:                       # new street
            prev_ct = st >= 2 and st == street + 1 and aggressor_cur is None
            aggressor_prev = aggressor_cur
            aggressor_cur = None
            street = st
            street_in = {}
            cur_bet = 0
            n_raises = 0
            own_last_raise_idx = {}
            street_bettor = None
        alive = n - len(folded)
        hu = alive == 2
        if act == "check" and owed > 0:        # engine quirk: check facing all-in; skip
            continue
        if act == "all_in":
            act_n = "raise" if put > owed else "call"
        else:
            act_n = act
        if act_n == "call" and owed == 0:
            continue
        o = FOLD if act_n == "fold" else (RAISE if act_n == "raise" else CALL)
        raise_to = street_in.get(bot, 0) + put
        if owed == 0:
            # nothing owed: crash signature + check/bet decisions (preflop BB option handled below)
            if st > 0 or True:
                emit(bot, "crash", 1 if act_n == "fold" else 0, hu)
        if st == 0:
            has_raised = bot in own_last_raise_idx
            if owed == 0 and act_n != "fold":
                # BB option
                if n_raises == 0 and bot == bb:
                    emit(bot, "pf_limped_bb", RAISE if act_n == "raise" else CALL, hu)
            elif owed > 0:
                if n_raises == 0 and n_limps == 0:
                    behind = max(0, len(order) - 1 - pos_idx.get(bot, len(order) - 1))
                    bk = min(behind, 4)
                    if bk >= 1:
                        emit(bot, "pf_first_b%d" % bk if bk < 4 else "pf_first_b4", o, hu)
                elif n_raises == 0:
                    emit(bot, "pf_limped_other", o, hu)
                elif n_raises == 1 and not has_raised:
                    blind = "bl" if bot in (sb, bb) else "nb"
                    late = "late" if (open_behind is not None and open_behind <= 3) else "early"
                    emit(bot, "pf_vs_raise_%s_%s" % (blind, late), o, hu)
                    if blind == "bl":                  # the same answer filed by blind seat (prediction only; read by ev_steal=v3)
                        emit(bot, "lv_vs_raise_%s_%s" % ("sb" if bot == sb else "bb", late), o, hu)
                    if pf_callers1 >= 1 and bot not in pf_call_at:     # a squeeze opportunity: one raise, one or more callers, no chips of its own in beyond a blind; the raise share is the player's squeeze share (prediction only; read by ev_rr4_sq=v2, s9/sq_keys.py)
                        emit(bot, "lv_sqopp", o, hu)
                elif has_raised:
                    k = n_raises - own_last_raise_idx[bot]
                    emit(bot, "pf_own_vs_rr1" if k == 1 else "pf_own_vs_rr2", o, hu)
                    if k == 1:                         # the same answer filed by the level of the player's own raise: 1 = its open, 2 = its re-raise, 3 = later (prediction only; read by ev_reraise=v13 with ev_lvkeys=on)
                        emit(bot, "lv_own%d_vs_rr" % min(own_last_raise_idx[bot], 3), o, hu)
                else:
                    emit(bot, "pf_vs_multi_notown", o, hu)
                    if pf_call_at.get(bot) == 1:       # the same answer filed apart for a player who CALLED the first raise and now faces one or more raises over its call (prediction only; read by ev_rr4_sq=v2)
                        emit(bot, "lv_caller_vs_rr", o, hu)
            if act_n == "raise":
                if n_raises == 0:
                    emit(bot, "sz_open", _bin(raise_to / float(bbamt), OPEN_BINS), hu)
                    open_behind = max(0, len(order) - 1 - pos_idx.get(bot, len(order) - 1))
                elif cur_bet > 0:
                    emit(bot, "sz_rr_pre", _bin(raise_to / float(cur_bet), RR_PRE_BINS), hu)
        else:
            sname = ("flop", "turn", "river")[st - 1]
            bet_over = None
            if owed == 0:
                if act_n != "fold":
                    base = ("cbet_" if (aggressor_prev == bot) else "probe_") + sname
                    emit(bot, base, 1 if act_n == "raise" else 0, hu)
            else:
                if bot == street_bettor or bot in own_last_raise_idx:
                    emit(bot, "rrbet_" + sname, o, hu)
                else:
                    if n_raises == 1 and hu:           # answer to the first bet of the street, heads-up: cbet (flop bet by the last raiser before the flop) or stab (turn or river after a checked-through street)
                        spot = "cbet" if (st == 1 and street_bettor is not None and street_bettor == aggressor_prev) else ("stab" if (st >= 2 and prev_ct) else None)
                        if spot:
                            emit(bot, "pb_" + spot, o, hu)
                    pre_pot = pot_b - owed
                    r = (owed / float(pre_pot)) if pre_pot > 0 else 9.9
                    emit(bot, "fb_%s_p%d" % (sname, _bin(r, POT_BUCKETS)), o, hu)
                    share = min(owed, stk) / float(stk) if stk > 0 else 1.0
                    emit(bot, "fbs_%s_s%d" % (sname, _bin(share, STK_BUCKETS)), o, hu)
            if act_n == "raise":
                if cur_bet == 0:
                    if pot_b > 0:
                        emit(bot, "sz_bet_" + ("flop" if st == 1 else "late"), _bin(raise_to / float(pot_b), BET_BINS), hu)
                elif cur_bet > 0:
                    emit(bot, "sz_rr_post", _bin(raise_to / float(cur_bet), RR_POST_BINS), hu)
        # ---- state update
        if act_n == "fold":
            folded.add(bot)
        elif act_n == "raise":
            n_raises += 1
            own_last_raise_idx[bot] = n_raises
            aggressor_cur = bot
            if st > 0:
                if street_bettor is None:
                    street_bettor = bot
            street_in[bot] = raise_to
            cur_bet = max(cur_bet, raise_to)
        else:
            street_in[bot] = street_in.get(bot, 0) + put
            if st == 0 and n_raises == 0 and owed > 0:
                n_limps += 1
            if st == 0 and owed > 0:               # a preflop call (bookkeeping of the lv_sqopp / lv_caller_vs_rr keys only)
                pf_call_at[bot] = n_raises
                if n_raises == 1:
                    pf_callers1 += 1
            cur_bet = max(cur_bet, street_in[bot])
    return out


# --------------------------------------------------------------------------------------------- adapters
def _bb_amount(blinds):
    """Big blind in chips from the posted blinds (the largest); 100 only if nothing was posted. The engine and the
    tracker do not carry the nominal blind, so a short big blind that posts less than nominal reads low."""
    try:
        return max(blinds.values()) or 100
    except Exception:
        return 100


def _order_from_ring(ring, sb, bb):
    """ring: bot ids in seat order; returns preflop acting order ending at BB (first actor = after BB)."""
    i = ring.index(bb)
    o = ring[i + 1:] + ring[:i + 1]
    if len(ring) == 2:
        o = [sb, bb]
    return o


def from_real_hand(h):
    """tools.real_logs.Hand -> abstract record, or None if the hand is not clean."""
    if h.issues or not h.acts or len(h.seats) < 2:
        return None
    seat_bot = {s["seat"]: s["bot_id"] for s in h.seats}
    ring = [seat_bot[s] for s in sorted(seat_bot)]
    sbid, bbid = seat_bot[h.sb_seat], seat_bot[h.bb_seat]
    blinds, acts = {}, []
    for a in h.acts:
        if a.action in ("small_blind", "big_blind"):
            blinds[a.bot_id] = a.put
            continue
        acts.append({"bot_id": a.bot_id, "street": a.street, "action": a.action, "put_in": a.put,
                     "pot_before": a.pot_before, "to_call": a.to_call, "stack_before": a.stack_before})
    return {"match_id": h.match_id, "hand_num": h.hand_num, "players": ring, "preflop_order": _order_from_ring(ring, sbid, bbid),
            "sb": sbid, "bb": bbid, "blinds": blinds, "bb_amount": 100, "actions": acts}


def from_engine_events(hd, match_id="", big_blind=None):
    """Official engine hand record (sandbox.match.run_match()['hands'][i]) -> abstract record.
    The record does not carry the nominal big blind; pass `big_blind` when known (else the largest posted blind is used)."""
    ev = hd["events"]
    blinds, acts = {}, []
    stacks = None
    pot = 0
    stk0 = {}
    for e in ev:
        if e["type"] == "blind":
            blinds[e["bot_id"]] = e["amount"]
            pot = e["pot"]
            if e["action"] == "small_blind":
                sbid = e["bot_id"]
            else:
                bbid = e["bot_id"]
    ring = list(hd["final_stacks"])
    # engine seat order = order of seat numbers
    seat_of = {}
    for e in ev:
        if e["type"] in ("blind", "action"):
            seat_of[e["bot_id"]] = e["seat"]
    ring = sorted(seat_of, key=lambda b: seat_of[b])
    # players that never acted/posted (none expected): ignore
    street_pos = {}
    cur_street_bet = max(blinds.values())
    cs = dict(blinds)
    street = 0
    stack_now = {}
    for e in ev:
        if e["type"] == "street_start":
            idx = ("preflop", "flop", "turn", "river").index(e["street"])
            if idx != street:
                street, cs, cur_street_bet = idx, {}, 0
        elif e["type"] == "action":
            b = e["bot_id"]
            put = e["pot_after"] - pot
            owed = max(0, cur_street_bet - cs.get(b, 0))
            sb4 = e["stack_after"] + put
            acts.append({"bot_id": b, "street": street, "action": e["action"], "put_in": put, "pot_before": pot,
                         "to_call": owed, "stack_before": sb4})
            pot = e["pot_after"]
            cs[b] = cs.get(b, 0) + put
            cur_street_bet = max(cur_street_bet, cs[b])
    return {"match_id": match_id, "hand_num": hd["hand_num"], "players": ring,
            "preflop_order": _order_from_ring(ring, sbid, bbid), "sb": sbid, "bb": bbid,
            "blinds": blinds, "bb_amount": big_blind or _bb_amount(blinds), "actions": acts}


def from_tracker_view(v):
    """s9.tracker.Tracker.get_hand(h) -> abstract record, or None if ambiguous/incomplete."""
    if not v or not v.get("complete") or v.get("ambiguous_actions") or not v.get("players"):
        return None
    ring = list(v["players"])
    blinds = {b["bot_id"]: b["amount"] for b in v["blinds"]}
    acts = [{"bot_id": a["bot_id"], "street": ("preflop", "flop", "turn", "river").index(a["street"]),
             "action": a["action"], "put_in": a["put_in"], "pot_before": a["pot_before"], "to_call": a["to_call"],
             "stack_before": a["stack_before"]} for a in v["actions"]]
    return {"match_id": "", "hand_num": v["hand_num"], "players": ring,
            "preflop_order": _order_from_ring(ring, v["sb"], v["bb"]), "sb": v["sb"], "bb": v["bb"],
            "blinds": blinds, "bb_amount": (v.get("big_blind") if isinstance(v.get("big_blind"), int) and v.get("big_blind") > 0 else None) or _bb_amount(blinds), "actions": acts}
