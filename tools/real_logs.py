"""Loader for real Fullhouse season 1 match files (see docs/season2/notes/real-data-analysis.md).

Format facts the loader relies on (all verified by tests/test_real_logs.py):
  * action_log has no street markers and no stacks; streets are rebuilt by betting-round closure.
  * 'small_blind'/'big_blind' amounts are the chips actually posted (a short stack posts less).
  * 'call'  amount = chips added by this action (increment).
  * 'raise' amount = RAISE-TO total for the current street (chips added = amount - already in this street).
  * 'all_in' amount = chips added by this action (increment).
  * 'pot' = total chips committed by everybody in the hand, uncalled bets included.
  * Stacks are not given; they are tracked from 10,000 using winners[] amounts.

Usage:
    python3 -I tools/real_logs.py            # prints a summary over data/real_s1/matches
    from tools.real_logs import load_matches, iter_hands
"""
from __future__ import annotations

import csv
import json
import os
import sys
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MATCH_DIR = os.path.join(ROOT, "data", "real_s1", "matches")
MANIFEST = os.path.join(ROOT, "data", "real_s1", "MANIFEST.csv")
START_STACK = 10000
RAISE_AFTER_ALLIN = "incr"
ALLIN_MODE = "rem"   # diagnostic switch: "to" (street total) or "incr"
STREETS = ("preflop", "flop", "turn", "river")


@dataclass
class Act:
    idx: int
    seat: int
    bot_id: str
    action: str            # fold check call raise all_in small_blind big_blind
    amount: int            # as recorded in the file
    street: int            # 0 preflop .. 3 river
    put: int               # chips actually added by this action
    pot_before: int
    to_call: int           # chips needed to match the current bet before acting (uncapped)
    street_bet_before: int # chips this seat had already put in on this street
    cur_bet_before: int    # highest street total before acting
    stack_before: int      # chips behind before acting
    raise_to: int          # street total after the action (0 for fold/check)
    all_in_after: bool
    free_fold: bool = False  # fold when to_call == 0


@dataclass
class Hand:
    match_id: str
    tournament: str
    hand_num: int
    seats: list              # [{seat, bot_id, name, stack}] for players dealt in
    button: int
    sb_seat: int
    bb_seat: int
    positions: dict          # seat -> 'BTN','SB','BB','UTG','HJ','CO'
    acts: list
    board: list
    revealed: dict           # bot_id -> [c1, c2] (showdown only)
    winners: list            # [{bot_id, amount}]
    pot: int
    street_ended: str
    stack_end: dict          # bot_id -> stack after the hand
    issues: list = field(default_factory=list)   # reconstruction problems (empty = clean)
    dup_of: str = ""         # non-empty if the match_id appeared in more than one file
    notes: list = field(default_factory=list)    # benign quirks (all_in amount field etc.)

    def bot_seat(self, bot_id):
        for s in self.seats:
            if s["bot_id"] == bot_id:
                return s["seat"]
        return None


def _positions(order_after_bb, sb, bb):
    """order_after_bb: in-hand seats in preflop action order starting UTG (BB last).
    Returns (seat -> label, button seat). Heads-up: SB is the button."""
    n = len(order_after_bb)
    if n <= 2:
        return {sb: "BTN", bb: "BB"}, sb
    pos = {sb: "SB", bb: "BB"}
    rest = [s for s in order_after_bb if s not in (sb, bb)]      # UTG .. BTN in action order
    names = ["BTN", "CO", "HJ", "UTG"]
    for k, s in enumerate(reversed(rest)):
        pos[s] = names[k] if k < 3 else "UTG"
    btn = next((s for s, l in pos.items() if l == "BTN"), sb)
    return pos, btn


def reconstruct_match(path: str, dup_of: str = "") -> Iterator[Hand]:
    with open(path) as fh:
        d = json.load(fh)
    mid = d["match_id"]
    orig_seat = {b["bot_id"]: b["seat"] for b in d["bots"]}
    all_bots = sorted(orig_seat, key=lambda b: orig_seat[b])
    name = {b["bot_id"]: b.get("bot_name") for b in d["bots"]}
    stack = {b["bot_id"]: START_STACK for b in d["bots"]}
    lost = False   # set once stack tracking can no longer be trusted (any real issue or chip leak)
    for h in d["hands"]:
        issues = []
        notes = []
        if lost:
            issues.append("tracking_lost_earlier")
        log = h["action_log"]
        start = dict(stack)
        # Seat numbers in action_log are indices into the list of bots still alive (compacted, ordered by
        # original seat), not the original seat numbers.
        alive = [b for b in all_bots if start[b] > 0]
        seat_bot = {i: b for i, b in enumerate(alive)}
        in_hand = sorted(seat_bot)
        if len(alive) < 2:
            # Engine kept logging hands after only one bot had chips; nothing real is played.
            yield Hand(mid, d["tournament"], h["hand_num"], [], -1, -1, -1, {}, [], h["community_cards"],
                       h["revealed_cards"], h["winners"], h["pot"], h["street_ended"], dict(stack),
                       ["match_over_one_player_left"], dup_of)
            continue
        if len(log) < 2 or log[0]["action"] != "small_blind" or log[1]["action"] != "big_blind":
            issues.append("blinds_not_first")
            yield Hand(mid, d["tournament"], h["hand_num"], [], -1, -1, -1, {}, [], h["community_cards"],
                       h["revealed_cards"], h["winners"], h["pot"], h["street_ended"], dict(stack), issues, dup_of)
            continue
        sb, bb = log[0]["seat"], log[1]["seat"]
        # action order preflop: cyclic after BB
        def cyc(seats, after, inclusive=False):
            seats = sorted(seats)
            out = [s for s in seats if s > after] + [s for s in seats if s <= after]
            if inclusive and after in seats:
                out = [after] + [s for s in out if s != after]
            return out
        order_pre = cyc(in_hand, bb)
        positions, button = _positions(order_pre, sb, bb)
        for s in in_hand:
            if s not in positions:
                positions[s] = "?"
        put_total = Counter()
        folded, allin = set(), set()
        cs = {}
        cur = 0
        pot = 0
        street = 0
        acts: list[Act] = []
        for x in (log[0]["seat"], log[1]["seat"]):
            if x not in in_hand and x in seat_bot:
                issues.append(f"blind_poster_has_no_chips_seat{x}")
                in_hand = sorted(in_hand + [x])
        stk = {s: start[seat_bot[s]] for s in in_hand}

        def post(seat, amt, kind, idx):
            nonlocal pot
            if seat not in stk:
                issues.append(f"blind_from_unseated_seat_{seat}")
                return
            put = min(amt, stk[seat])
            if put != amt:
                issues.append("blind_exceeds_stack")
            acts.append(Act(idx, seat, seat_bot[seat], kind, amt, 0, put, pot, 0, 0, 0, stk[seat], put,
                            stk[seat] - put == 0))
            stk[seat] -= put
            put_total[seat] += put
            cs[seat] = cs.get(seat, 0) + put
            pot += put
            if stk[seat] == 0:
                allin.add(seat)

        post(sb, log[0]["amount"], "small_blind", 0)
        post(bb, log[1]["amount"], "big_blind", 1)
        cur = max(cs.values()) if cs else 0
        # pending = seats that still owe a decision this street
        pending = [s for s in order_pre if s not in allin]
        last_actor = bb
        street_allin_seen = False
        fr_count = 0          # number of full (re-opening) raises this street
        acted_at = {}         # seat -> fr_count when it last acted
        last_raise_size = max(cur, 100)
        for i, a in enumerate(log[2:], start=2):
            s = a["seat"]
            act = a["action"]
            amt = a["amount"]
            if s not in stk:
                issues.append(f"action_from_unseated_seat_{s}")
                continue
            if not pending:  # betting round closed: next street
                street += 1
                cs = {}
                cur = 0
                last_raise_size = 100
                street_allin_seen = False
                fr_count = 0
                acted_at = {}
                live = [x for x in in_hand if x not in folded and x not in allin]
                # post-flop the first to act is the first live seat after the button (heads-up: the BB)
                pending = [x for x in cyc(in_hand, button) if x in live]
                last_actor = None
                if street > 3:
                    issues.append("more_than_four_streets")
            if s in allin and stk[s] == 0 and act in ("fold", "check") and s not in pending:
                notes.append(f"all_in_player_asked_to_act_i{i}")   # e.g. blind-all-in bot folds, harmless
            elif s in folded or s in allin:
                issues.append(f"acted_after_out_seat{s}_i{i}")
            elif s not in pending:
                issues.append(f"out_of_turn_i{i}")
            elif pending and pending[0] != s:
                issues.append(f"out_of_turn_i{i}")
            have = cs.get(s, 0)
            to_call = max(0, cur - have)
            sbefore = stk[s]
            put = 0
            raise_to = 0
            if act == "fold":
                folded.add(s)
            elif act == "check":
                if to_call > 0:
                    # Engine quirk: a 'check' facing an all-in is accepted and commits no chips.
                    notes.append(f"check_facing_bet_i{i}")
            elif act == "call":
                put = min(amt, sbefore)
                if to_call == 0:
                    issues.append(f"call_nothing_to_call_i{i}")
                elif amt != to_call and amt != min(to_call, sbefore):
                    issues.append(f"call_amount_mismatch_i{i}")
                raise_to = have + put
            elif act == "raise":
                inc = amt - have
                closed = s in acted_at and acted_at[s] == fr_count
                if closed:
                    notes.append(f"raise_when_not_reopened_i{i}")
                if RAISE_AFTER_ALLIN == "incr" and closed:
                    inc = amt
                put = min(inc, sbefore)
                if have + inc <= cur:
                    issues.append(f"raise_not_above_bet_i{i}")
                if inc > sbefore:
                    issues.append(f"raise_exceeds_stack_i{i}")
                raise_to = have + put
            elif act == "all_in":
                put = {"to": min(amt - have, sbefore), "incr": min(amt, sbefore), "rem": sbefore}[ALLIN_MODE]
                # amount field is unreliable for all_in; the chips committed are the whole remaining stack
                # (verified by pot conservation). Soft note only.
                if amt - have != sbefore:
                    notes.append(f"all_in_amount_field_ne_stack_i{i}")
                raise_to = have + put
            else:
                issues.append(f"unknown_action_{act}")
            stk[s] -= put
            put_total[s] += put
            cs[s] = have + put
            pot_b = pot
            pot += put
            is_all = stk[s] == 0 and act in ("call", "raise", "all_in")
            if is_all:
                allin.add(s)
            if act == "all_in":
                street_allin_seen = True
            acts.append(Act(i, s, seat_bot[s], act, amt, street, put, pot_b, to_call, have, cur, sbefore,
                            raise_to, is_all, free_fold=(act == "fold" and to_call == 0)))
            if s in pending:
                pending.remove(s)
            if act in ("raise", "all_in", "call") and cs[s] > cur:
                # aggression (a short all-in call that does not exceed the bet is not)
                cur_new = cs[s]
                if cur_new - cur >= last_raise_size:
                    fr_count += 1
                    last_raise_size = cur_new - cur
                cur = cur_new
                live = [x for x in in_hand if x not in folded and x not in allin and x != s]
                # cyclic order after the aggressor
                pending = [x for x in cyc(in_hand, s) if x in live]
            acted_at[s] = fr_count
            last_actor = s
            if act == "fold" and s in pending:
                pending.remove(s)
        # showdown / pot checks
        if pot != h["pot"]:
            issues.append(f"pot_mismatch_{pot}_vs_{h['pot']}")
        win = Counter()
        for w in h["winners"]:
            win[w["bot_id"]] += w["amount"]
        if not h["winners"]:
            live = [x for x in in_hand if x not in folded]
            if len(live) == 1:
                win[seat_bot[live[0]]] += h["pot"]
                notes.append("winner_inferred_all_others_folded")
            else:
                issues.append("winners_missing_showdown")
        if sum(win.values()) != h["pot"] and h["winners"]:
            issues.append("winners_sum_ne_pot")
        for s, b in seat_bot.items():
            stack[b] = start[b] - put_total.get(s, 0) + win.get(b, 0)
        for x in (a["seat"] for a in log):
            if x not in seat_bot:
                issues.append(f"seat_index_out_of_range_{x}")
        for b in win:
            if b not in stack:
                issues.append("winner_not_in_match")
        if any(v < 0 for v in stack.values()):
            issues.append("negative_stack")
        if sum(stack.values()) != START_STACK * len(all_bots) or any(
                not x.startswith("tracking_lost") and not x.startswith("match_over") for x in issues):
            if sum(stack.values()) != START_STACK * len(all_bots):
                issues.append("chip_conservation_violated")
            lost = True
        seats_info = [{"seat": s, "bot_id": seat_bot[s], "name": name[seat_bot[s]], "stack": start[seat_bot[s]],
                       "orig_seat": orig_seat[seat_bot[s]]} for s in in_hand]
        yield Hand(mid, d["tournament"], h["hand_num"], seats_info, button, sb, bb, positions, acts,
                   h["community_cards"], h["revealed_cards"], h["winners"], h["pot"], h["street_ended"],
                   dict(stack), issues, dup_of, notes)
    # final stacks vs file
    final_issue = [b["bot_id"] for b in d["bots"] if stack[b["bot_id"]] != b["final_stack"]]
    if final_issue:
        # emitted as a pseudo-hand so callers/tests can see it
        yield Hand(mid, d["tournament"], -1, [], -1, -1, -1, {}, [], [], {}, [], 0, "final_check",
                   dict(stack), [f"final_stack_mismatch_{b[:8]}" for b in final_issue], dup_of)


def manifest_rows():
    with open(MANIFEST) as fh:
        return list(csv.DictReader(fh))


def load_matches(dedupe: bool = True):
    """Yield (manifest_row, path) for each match file; dedupe skips files whose match_id was already seen."""
    rows = manifest_rows()
    for r in rows:
        if dedupe and r.get("dup_of"):
            continue
        yield r, os.path.join(MATCH_DIR, r["new_name"])


def iter_hands(dedupe: bool = True, include_final_check: bool = False) -> Iterator[Hand]:
    for r, p in load_matches(dedupe):
        for h in reconstruct_match(p, r.get("dup_of", "")):
            if h.hand_num == -1 and not include_final_check:
                continue
            yield h


def report(out_csv=None):
    """Summary of reconstruction quality; optionally write the list of non-clean hands to a CSV."""
    rows, n, clean = [], 0, 0
    quirks = Counter()
    for r, p in load_matches(dedupe=False):
        for h in reconstruct_match(p, r.get("dup_of", "")):
            if h.hand_num == -1:
                rows.append((r["new_name"], -1, "final_stack_check", ";".join(h.issues)))
                continue
            n += 1
            for x in h.notes:
                quirks[x.rsplit("_i", 1)[0]] += 1
            if h.issues:
                rows.append((r["new_name"], h.hand_num, h.issues[0].rsplit("_i", 1)[0], ";".join(h.issues[:4])))
            else:
                clean += 1
    if out_csv:
        with open(out_csv, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["file", "hand_num", "first_issue", "issues"])
            w.writerows(rows)
    return n, clean, rows, quirks


if __name__ == "__main__":
    out = os.path.join(ROOT, "data", "real_s1", "hands_unreconstructable.csv")
    n, clean, rows, quirks = report(out)
    print(f"hand records (all 45 files, duplicates included): {n}; clean: {clean}; not clean: {n - clean}")
    print("engine quirks seen (not errors):", dict(quirks))
    print("written", out)
