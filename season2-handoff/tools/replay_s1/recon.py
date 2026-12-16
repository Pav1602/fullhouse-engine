"""Rebuild, from real season-1 match JSON files, the exact action requests the
official sandbox (sandbox/match.py @ a80b269) would have sent to our bot.

The official PokerEngine (season2-handoff/engine/game.py, identical to the old
repo engine/game.py) is driven with the recorded actions. Board and known hole
cards are injected; unknown hole cards get distinct placeholders. Everything
else (pot, stacks, players[], min_raise_to, action_log ...) is produced by the
engine itself, so field semantics are the engine's own.

Run with the 3.10 venv:  season2-handoff/.venv/bin/python -I ...
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))        # fullhouse-engine
SEASON2 = os.path.join(ROOT, "season2-handoff")
sys.path.insert(0, SEASON2)
import eval7                                    # noqa: E402
from engine.game import PokerEngine, STARTING_STACK   # noqa: E402

OURS = {
    "9fa3d814-e6de-455f-ba9b-3ac87b2e185c": "IveyBot",
    "695ec11e-4f7a-4bdd-b9d5-6b4987927f48": "skantbot8",
}
MATCH_GLOBS = [
    os.path.join(ROOT, "q1 results", "iveybot", "*.json"),
    os.path.join(ROOT, "q1 results", "recent_matches", "*.json"),
    os.path.join(ROOT, "q1 results", "skantbot8", "skantbot8", "*.json"),
]
MATCH_LOG_MAX = 200

HAND_ID_FORMATS = {
    "H1": lambda mid, n: "%s_h%04d" % (mid, n),          # official match.py format
    "H2": lambda mid, n: "match-%s_h%04d" % (mid, n),
    "H3": lambda mid, n: "%s_h%d" % (mid, n),
    "H4": lambda mid, n: "%s_%d" % (mid, n),
}


def load_matches():
    """Unique complete matches, keyed by match_id, sorted by id."""
    out = {}
    for pat in MATCH_GLOBS:
        for f in sorted(glob.glob(pat)):
            d = json.load(open(f))
            if "hands" not in d or d.get("status") != "complete":
                continue
            out.setdefault(d["match_id"], (f, d))
    return dict(sorted(out.items()))


def validate_raw(raw, st):
    """Re-implementation of PokerEngine._validate on a state dict (the engine
    object is gone by the time the bot has answered). Self-tested in recon."""
    act = str(raw.get("action", "fold")).lower().strip()
    try:
        amount = int(raw.get("amount") or 0)
    except (TypeError, ValueError):
        amount = 0
    if act not in ("fold", "check", "call", "raise", "all_in"):
        return ("fold", 0)
    owed = st["amount_owed"]
    if act in ("check", "call"):
        return ("check", 0) if owed == 0 else ("call", owed)
    if act == "raise":
        amount = max(amount, st["min_raise_to"])
        chips_needed = amount - st["your_bet_this_street"]
        if chips_needed >= st["your_stack"]:
            return ("all_in", st["your_stack"] + st["your_bet_this_street"])
        return ("raise", amount)
    if act == "all_in":
        return ("all_in", st["your_stack"] + st["your_bet_this_street"])
    return (act, amount)


def _placeholder_cards(used, k):
    out = []
    for r in "23456789TJQKA":
        for s in "shdc":
            c = r + s
            if c not in used and len(out) < k:
                out.append(c)
                used.add(c)
    return out


def reconstruct_match(mid, d, hand_id_fmt="H1"):
    """Returns dict(hands=[...], problems=[...], stats).
    Each hand: dict(hand_num, hand_id, alive, decisions=[...], complete=state).
    decision: dict(state, our_bot, real=(action, amount), known_cards, self_ok).
    """
    fmt = HAND_ID_FORMATS[hand_id_fmt]
    order = [b["bot_id"] for b in sorted(d["bots"], key=lambda b: b["seat"])]
    stacks = {b: STARTING_STACK for b in order}
    ours_here = [b for b in order if b in OURS]
    match_log = []
    hands, problems = [], []
    nsb_formula_ok = 0

    for h in d["hands"]:
        n_hand = h["hand_num"]
        p0 = len(problems)
        alive = [b for b in order if stacks[b] > 0]
        n = len(alive)
        alog = h["action_log"]
        if n < 2 or not alog or alog[0]["action"] != "small_blind":
            problems.append((n_hand, "no_sb_or_alive<2"))
            break
        sb = alog[0]["seat"]
        dealer = sb if n == 2 else (sb - 1) % n
        nsb_formula_ok += (dealer == n_hand % n)
        hid = fmt(mid, n_hand)
        eng = PokerEngine(hand_id=hid, bot_ids=alive, dealer_seat=dealer,
                          starting_stacks={b: stacks[b] for b in alive})
        st = eng.start_hand()
        # inject cards
        board = list(h["community_cards"])
        used = set(board)
        known = {}
        for bid, cards in h["revealed_cards"].items():
            if bid in alive:
                known[bid] = list(cards)
                used.update(cards)
        for p in eng.players:
            if p.bot_id in known:
                p.hole_cards = [eval7.Card(c) for c in known[p.bot_id]]
            else:
                p.hole_cards = [eval7.Card(c) for c in _placeholder_cards(used, 2)]
        eng._deck_cards = [eval7.Card(c) for c in board]
        eng._deck_idx = 0
        st = eng._build_state(eng._utg_seat())   # start_hand() built its state BEFORE we injected the cards
        # blinds must agree
        if [e for e in eng.action_log] != alog[:2]:
            problems.append((n_hand, "blind_mismatch %s vs %s" % (eng.action_log, alog[:2])))
        decisions = []
        ok = True
        for ent in alog[2:]:
            if st.get("type") != "action_request":
                problems.append((n_hand, "engine_ended_early"))
                ok = False
                break
            seat = st["seat_to_act"]
            if seat != ent["seat"]:
                problems.append((n_hand, "seat_mismatch engine=%s file=%s" % (seat, ent["seat"])))
                ok = False
                break
            bid = alive[seat]
            sreq = json.loads(json.dumps(st))
            sreq["match_action_log"] = [dict(x) for x in match_log[-MATCH_LOG_MAX:]]
            real = (ent["action"], ent["amount"])
            if bid in OURS:
                decisions.append(dict(
                    state=sreq, our_bot=bid, real=real,
                    known_cards=bid in known,
                    self_ok=(validate_raw({"action": ent["action"], "amount": ent["amount"]}, st) == real
                             or ent["action"] == "all_in")))
            match_log.append({"hand_num": n_hand, "seat": seat, "bot_id": bid,
                              "action": ent["action"], "amount": ent["amount"]})
            st = eng.apply_action(seat, {"action": ent["action"], "amount": ent["amount"]})
            if eng.action_log[-1]["action"] != ent["action"] or eng.action_log[-1]["amount"] != ent["amount"]:
                problems.append((n_hand, "action_norm_diff engine=%s file=%s" % (eng.action_log[-1], ent)))
        if ok and st.get("type") != "hand_complete":
            problems.append((n_hand, "engine_not_complete"))
            ok = False
        # winners / pot check against the file
        won = {}
        for w in h["winners"]:
            won[w["bot_id"]] = won.get(w["bot_id"], 0) + w["amount"]
        if ok:
            if eng.pot != h["pot"]:
                problems.append((n_hand, "pot engine=%s file=%s" % (eng.pot, h["pot"])))
            if sum(won.values()) != eng.pot:
                problems.append((n_hand, "winners_sum %s != pot %s" % (sum(won.values()), eng.pot)))
            if not st.get("showdown") and len(won) == 1:
                if list(won)[0] != [p.bot_id for p in eng.players if not p.is_folded][0]:
                    problems.append((n_hand, "uncontested_winner_mismatch"))
        # stack chain from the file's winners, not the placeholder showdown
        start = dict(eng._starting_stacks)
        for p in eng.players:
            stacks[p.bot_id] = start[p.bot_id] - p.total_invested + won.get(p.bot_id, 0)
        complete = None
        if ok:
            complete = json.loads(json.dumps(st))
            complete["final_stacks"] = {p.bot_id: stacks[p.bot_id] for p in eng.players}
            complete["winners"] = h["winners"]
            complete["all_hole_cards"] = {p.bot_id: [str(c) for c in p.hole_cards] for p in eng.players}
        if len(problems) > p0:      # unreliable hand (e.g. truncated, empty winners): drop it and stop the match here
            break
        hands.append(dict(hand_num=n_hand, hand_id=hid, alive=alive, decisions=decisions,
                          complete=complete, ok=ok, known=known))
    final_ok = all(stacks[b["bot_id"]] == b["final_stack"] for b in d["bots"])
    return dict(hands=hands, problems=problems, ours=ours_here, final_stack_match=final_ok,
                dealer_formula_ok=nsb_formula_ok, n_hands=len(d["hands"]))


if __name__ == "__main__":
    ms = load_matches()
    print("unique complete matches:", len(ms))
    tot_p = 0
    for mid, (f, d) in ms.items():
        r = reconstruct_match(mid, d)
        has = [OURS[b] for b in r["ours"]]
        nd = sum(len(h["decisions"]) for h in r["hands"])
        print(mid[:8], "hands", r["n_hands"], "problems", len(r["problems"]), "final_stack_ok", r["final_stack_match"],
              "dealer_formula_ok", r["dealer_formula_ok"], "ours", has, "our_decisions", nd)
        for p in r["problems"][:3]:
            print("   ", p)
        tot_p += len(r["problems"])
    print("total problems", tot_p)
