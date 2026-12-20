"""harness/judge.py against the real engine (engine/game.py): 20,000+ random legal and illegal replies in random seeded states.
Every reply is applied to a real PokerEngine; what the engine did (action label, chips moved) is compared with the judge's class."""
import random
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.game import PokerEngine  # noqa: E402
from harness.judge import LEGAL, classify_reply, is_engine_fold, judge_reply  # noqa: E402

N_REPLIES = 20000
ODD_NAMES = ["bet", "raise_to", "", None, 5, True, "all-in", "allin", "fold now", "Check!", [], {}]
CASES = [str.upper, str.title, lambda s: " " + s, lambda s: s + " \n"]


def make_reply(rng, st):
    r = rng.random()
    if r < 0.02:
        return {}
    if r < 0.02 + 0.10:
        return {"action": rng.choice(ODD_NAMES), "amount": rng.choice([0, 300, None])}
    name = rng.choice(LEGAL)
    if r > 0.97:
        name = rng.choice(CASES)(name)
    cap = st["your_stack"] + st["your_bet_this_street"]
    lo = st["min_raise_to"]
    amounts = [lo, lo, lo + rng.randrange(0, 600), cap, cap, cap + rng.randrange(1, 5000), lo - 1, lo - rng.randrange(1, 300), 0, -50,
               None, float(lo), str(lo), True, False, 10 ** 9, rng.randrange(0, 2 * cap + 2)]
    reply = {"action": name}
    if rng.random() < 0.93:
        reply["amount"] = rng.choice(amounts)
    return reply


def norm(reply):
    return str(reply["action"]).lower().strip() if isinstance(reply, dict) and "action" in reply else None


def play_all(n_replies=N_REPLIES, seed=20261220):
    rng = random.Random(seed)
    counts, bad = Counter(), []
    total, game = 0, 0
    while total < n_replies:
        game += 1
        n = rng.randrange(2, 7)
        ids = ["b%d" % i for i in range(n)]
        stacks = {b: rng.choice([60, 150, 400, 1000, 2500, 10000, rng.randrange(1, 12000)]) for b in ids}
        eng = PokerEngine("h%d" % game, ids, dealer_seat=rng.randrange(n), starting_stacks=stacks, seed=rng.randrange(10 ** 6))
        st = eng.start_hand()
        while st["type"] == "action_request":
            seat = st["seat_to_act"]
            reply = make_reply(rng, st)
            kind, reason = classify_reply(st, reply)
            p = eng.players[seat]
            pre_stack, pre_bet, owed, pre_inv = p.stack, p.bet_this_street, st["amount_owed"], p.total_invested
            cap, min_to = pre_stack + pre_bet, st["min_raise_to"]
            req = dict(st)
            st = eng.apply_action(seat, dict(reply))
            act = eng.action_log[-1]
            moved = p.total_invested - pre_inv      # chips put in by this action (stack is paid out when the hand ends)
            label, name = act["action"], norm(reply)
            ok = act["seat"] == seat
            explicit_fold = name == "fold"
            ok &= is_engine_fold(req, reply) == (label == "fold" and not explicit_fold)
            ok &= (judge_reply(req, reply) is None) == (kind == "clean")
            if kind == "fold":
                ok &= label == "fold" and moved == 0 and not explicit_fold
            elif kind == "converted" and reason != "action_name_normalized":
                if reason == "check_when_owing":
                    ok &= label == "call" and moved == min(owed, pre_stack)
                elif reason == "call_when_free":
                    ok &= label == "check" and moved == 0
                elif reason in ("raise_above_stack", "raise_when_cannot_cover_min"):
                    ok &= label == "all_in" and moved == pre_stack
                elif reason == "raise_below_min":
                    ok &= (label == "raise" and moved == min_to - pre_bet) or (label == "all_in" and moved == pre_stack and min_to >= cap)
                elif reason == "raise_amount_not_int":
                    ok &= label in ("raise", "all_in")
                elif reason != "action_name_normalized":
                    ok = False
            if kind == "clean" or reason == "action_name_normalized":
                if name in ("fold", "check"):
                    ok &= label == name and moved == 0
                elif name == "call":
                    ok &= label == "call" and moved == min(owed, pre_stack)
                elif name == "all_in":
                    ok &= label == "all_in" and moved == pre_stack
                else:   # clean raise: min_to <= amount <= cap
                    amt = reply["amount"]
                    ok &= (label == "raise" and moved == amt - pre_bet) or (label == "all_in" and amt == cap and moved == pre_stack)
                if kind == "clean" and reason:
                    counts["soft:" + reason] += 1
            counts[(kind, reason)] += 1
            if not ok:
                bad.append((req, reply, kind, reason, act, moved))
            total += 1
    return counts, bad, total


@pytest.fixture(scope="module")
def played():
    return play_all()


def test_judge_agrees_with_engine_every_time(played):
    counts, bad, total = played
    assert total >= N_REPLIES
    assert not bad, "%d disagreements, first: %r" % (len(bad), bad[0])


def test_every_class_is_seen(played):
    counts, _, _ = played
    for k in [("fold", "bad_action_name"), ("fold", "missing_action"), ("converted", "check_when_owing"), ("converted", "call_when_free"),
              ("converted", "raise_below_min"), ("converted", "raise_above_stack"), ("converted", "raise_when_cannot_cover_min"),
              ("converted", "raise_amount_not_int"), ("converted", "action_name_normalized"), ("clean", None), ("clean", "fold_when_free")]:
        assert counts[k] >= 30, (k, counts[k])


def test_non_dict_reply():
    rng = random.Random(1)
    eng = PokerEngine("h", ["a", "b", "c"], seed=3)
    st = eng.start_hand()
    for bad in ([], "fold", None, 5, ["fold"]):
        assert classify_reply(st, bad) == ("fold", "non_dict_reply")
        assert is_engine_fold(st, bad) and judge_reply(st, bad) == "non_dict_reply"
        with pytest.raises(AttributeError):          # the engine itself cannot read it; runners turn the failure into a fold
            eng.apply_action(st["seat_to_act"], bad)


def test_names_match_old_judge_and_clean_cases():
    req = {"type": "action_request", "can_check": False, "amount_owed": 100, "min_raise_to": 300, "your_stack": 1000, "your_bet_this_street": 0}
    free = dict(req, can_check=True, amount_owed=0)
    assert judge_reply(req, {"action": "check"}) == "check_when_owing"
    assert judge_reply(free, {"action": "call"}) == "call_when_free"
    assert judge_reply(free, {"action": "check"}) is None and judge_reply(req, {"action": "call"}) is None
    assert judge_reply(req, {"action": "raise", "amount": 299}) == "raise_below_min"
    assert judge_reply(req, {"action": "raise", "amount": 1001}) == "raise_above_stack"
    assert judge_reply(req, {"action": "raise", "amount": 1000}) is None
    assert judge_reply(dict(req, your_stack=200), {"action": "raise", "amount": 200}) == "raise_when_cannot_cover_min"
    assert judge_reply(req, {"action": "raise"}) == "raise_amount_not_int"
    assert classify_reply(free, {"action": "fold"}) == ("clean", "fold_when_free")
    assert not is_engine_fold(free, {"action": "fold"}) and is_engine_fold(req, {"action": "bet"})
