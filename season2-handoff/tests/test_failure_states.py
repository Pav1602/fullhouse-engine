"""Failure states (docs/season2/notes/failure-folds.md): states in which a bot's failure is turned into a fold by the engine,
checked on both vendored engines (2026 = engine/game.py, 2027 = engine_2027/engine/game.py) with the scripted driver
tools/real_analysis/fail_drive.py.

  .venv/bin/python -m pytest tests/test_failure_states.py -q          (about 30 s, one process)

1. engine facts (task 3): is a player who still has chips asked to act when every other live player is all-in, and is an
   all-in player ever asked?
2. our bots (task 4): ev2 and base_flags_off, >= 2,000 requests per engine in the states above; zero illegal replies,
   exceptions or decisions over 0.5 s.
3. IveyBot's four real free-check folds (match 6aebe735, hands 73/78/83/88): rebuilt requests, many hole-card pairs; no
   fold from skantbot8, ev2 or base_flags_off.
4. KNOWN BUG (xfail, strict): preflop heads-up branches of the legacy base return fold without checking can_check.
"""
import json
import os
import random
import sys

import pytest

S2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, S2)

from tools.real_analysis import fail_drive as D            # noqa: E402
from tools.real_analysis import fail_engine as E            # noqa: E402

BOT_PATHS = {"ev2g": "bots/variants/ev2g/bot.py", "ev2": "bots/variants/ev2/bot.py", "base_flags_off": "bots/variants/base_flags_off/bot.py", "skantbot8": "bots/skantbot8/bot.py"}
_BOTS = {}


def bot(name, tag=""):
    key = (name, tag)
    if key not in _BOTS:
        _BOTS[key] = D.load_bot(os.path.join(S2, BOT_PATHS[name]), "ft_%s_%s" % (name, tag))
    return _BOTS[key]


# ---------------------------------------------------------------------------------------------- 1. engine facts
def _scn(i):
    name = list(E.SCENARIOS)[i]
    sc = E.SCENARIOS[name]
    return {y: E.probe(y, sc["stacks"], sc["dealer"], sc["script"]) for y in (2026, 2027)}


def test_lone_player_with_chips_is_asked_on_later_streets_only_on_2026():
    r = _scn(1)                                  # L2: a shoves preflop, b folds, c (deep) calls
    streets26 = [q["street"] for q in r[2026]["requests"] if q["seat"] == 2]
    assert streets26 == ["preflop", "flop", "turn", "river"]
    for q in r[2026]["requests"]:
        if q["street"] != "preflop":
            assert q["can_check"] and q["owed"] == 0 and q["stack"] > 0       # offered: check, bet (raise), all_in, fold
    assert [q["street"] for q in r[2027]["requests"]] == ["preflop"] * 3      # no request after the call: board runs out
    assert r[2027]["hand_over"]


def test_lone_player_after_flop_shove_and_call():
    r = _scn(0)                                  # L1
    after = lambda y: [q["street"] for q in r[y]["requests"] if q["seat"] == 1 and q["street"] in ("turn", "river")]
    assert after(2026) == ["turn", "river"]
    assert after(2027) == []


def test_all_in_player_asked_to_act_only_on_2026():
    r = _scn(2)                                  # L3: heads-up, dealer = SB posts 30 chips all-in
    first = r[2026]["requests"][0]
    assert first["stack"] == 0 and not first["can_check"] and first["owed"] == 70       # asked with nothing behind
    assert r[2027]["requests"] == []             # E27 game.py start_hand: run it out


def test_can_raise_false_after_short_all_in_2027_only():
    r = _scn(5)                                  # L6
    q27 = [q for q in r[2027]["requests"] if q["street"] == "preflop"]
    assert [q["can_raise"] for q in q27[-2:]] == [False, False]                          # d and a re-asked, may only call or fold
    assert len([q for q in r[2026]["requests"] if q["street"] == "preflop"]) == 4        # 2026: not re-asked


# ---------------------------------------------------------------------------------------------- 2. our bots
COVER_ALL = ("lone_active", "other_all_in", "call_only", "free_check", "facing_bet", "after_short_all_in_this_street", "stack<1bb")


@pytest.mark.parametrize("year", [2026, 2027])
@pytest.mark.parametrize("name", ["ev2", "base_flags_off"])
def test_scripted_states_no_illegal_reply_exception_or_slow_decision(name, year):
    r = D.run_hero(year, bot(name, str(year)), 2500, seed=11)
    assert r.requests >= 2500
    for t in COVER_ALL:
        assert r.tagcount[t] > 0, "state never reached: " + t
    if year == 2026:
        assert r.tagcount["lone_active_free"] > 0 and r.tagcount["actor_already_all_in"] > 0
    else:
        assert r.tagcount["can_raise_false"] > 0
    special = sum(r.tagcount[k] for k in ("lone_active", "other_all_in", "actor_already_all_in", "after_short_all_in_this_street",
                                          "can_raise_false", "call_only", "stack<1bb"))
    assert special >= 1000
    assert dict(r.hard) == {}, (dict(r.hard), r.examples)
    assert r.exceptions == []
    assert r.slow == [] and r.max_s < 0.5


# ---------------------------------------------------------------------------------------------- 3. IveyBot's four folds
def _ivey_requests():
    from tools import real_logs as RL
    path = os.path.join(S2, "data", "real_s1", "matches", "m34_6aebe735.json")
    raw = {h["hand_num"]: h for h in json.load(open(path))["hands"]}
    out = []
    for h in RL.reconstruct_match(path):
        if h.hand_num not in (73, 78, 83, 88):
            continue
        act = next(a for a in h.acts if a.bot_id.startswith("9fa3d814") and a.free_fold)
        log = raw[h.hand_num]["action_log"][:act.idx]
        folded = {e["seat"] for e in log if e["action"] == "fold"}
        stk = {s["seat"]: s["stack"] for s in h.seats}
        me = next(s["seat"] for s in h.seats if s["bot_id"].startswith("9fa3d814"))
        players = [dict(seat=s["seat"], bot_id=s["bot_id"], stack=stk[s["seat"]], state="folded" if s["seat"] in folded else "active",
                        is_folded=s["seat"] in folded, is_all_in=False, bet_this_street=0, hole_cards=None) for s in h.seats]
        out.append(dict(type="action_request", hand_id="6aebe735_h%04d" % h.hand_num, street="flop", seat_to_act=me, pot=act.pot_before,
                        community_cards=h.board[:3], current_bet=0, min_raise_to=100, amount_owed=0, can_check=True,
                        your_cards=None, your_stack=act.stack_before, your_bet_this_street=0, players=players, action_log=log,
                        match_action_log=[]))
    return out


@pytest.mark.parametrize("name", ["skantbot8", "ev2", "base_flags_off"])
def test_iveybot_free_check_folds_do_not_reproduce(name):
    reqs = _ivey_requests()
    assert len(reqs) == 4
    b = bot(name, "ivey")
    b.decide({"type": "warmup"})
    rng = random.Random(5)
    ranks, suits = "23456789TJQKA", "shdc"
    deck = [r + s for r in ranks for s in suits]
    n = 0
    for base in reqs:
        for _ in range(150):
            cards = rng.sample([c for c in deck if c not in base["community_cards"]], 2)
            req = json.loads(json.dumps(dict(base, your_cards=cards)))
            reply = b.decide(req)
            n += 1
            assert reply["action"] != "fold", (name, base["hand_id"], cards)
    assert n == 600


# ---------------------------------------------------------------------------------------------- 4. latent bug
def _hu_preflop_state_free_check():
    """Heads-up preflop, nothing owed (can_check true), log shows the opponent's re-raise that hero has already matched.
    The legacy base counts log aggressors and ignores can_check in its HU facing-a-raise branches."""
    log = [{"seat": 0, "action": "small_blind", "amount": 50}, {"seat": 1, "action": "big_blind", "amount": 100},
           {"seat": 0, "action": "raise", "amount": 250}, {"seat": 1, "action": "raise", "amount": 750}]
    pl = [dict(seat=i, bot_id="p%d" % i, stack=9250, state="active", is_folded=False, is_all_in=False, bet_this_street=750, hole_cards=None) for i in (0, 1)]
    return dict(type="action_request", hand_id="latent_h0001", street="preflop", seat_to_act=0, pot=1500, community_cards=[], current_bet=750,
                min_raise_to=1400, amount_owed=0, can_check=True, your_cards=["7d", "2c"], your_stack=9250, your_bet_this_street=750,
                players=pl, action_log=log, match_action_log=[])


_OLD = "existing build without the free-check guard (bug still present; s9/legacy_base.py:1674-1743, ev2 bundle 4966-5035; see failure-folds.md)"


@pytest.mark.parametrize("name", [
    "ev2g", "ev2",     # ev2 is rebuilt from current s9 by tests/test_ev_engine.py's session fixture, so it carries the guard
    pytest.param("skantbot8", marks=pytest.mark.xfail(strict=True, reason=_OLD)),
    pytest.param("base_flags_off", marks=pytest.mark.xfail(strict=True, reason=_OLD))])
def test_never_fold_when_check_is_free_preflop_hu(name):
    b = bot(name, "latent")
    b.decide({"type": "warmup"})
    assert b.decide(_hu_preflop_state_free_check())["action"] != "fold"
