"""Free-check guard (s9/features.py free_check_guard, called last in s9/main.py decide)."""
import os
import sys

import pytest

S2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, S2)

from s9 import counters, features, main  # noqa: E402

S2026 = dict(type="action_request", street="preflop", amount_owed=0, can_check=True, your_stack=9000, min_raise_to=200)
S2027 = dict(S2026, can_raise=True)
OWED = dict(S2026, amount_owed=100, can_check=False)


@pytest.fixture(autouse=True)
def _dbg(monkeypatch):
    monkeypatch.setattr(counters, "DEBUG", True)
    monkeypatch.setattr(features, "FLAGS", {})
    counters.counters_reset()


@pytest.mark.parametrize("state", [S2026, S2027])
def test_fires_on_free_fold_both_formats(state):
    assert features.free_check_guard(state, {"action": "fold"}) == {"action": "check"}
    assert counters.counters_snapshot()["guard.free_check"] == 1


def test_no_can_check_key_uses_amount_owed():
    st = {k: v for k, v in S2027.items() if k != "can_check"}
    assert features.free_check_guard(st, {"action": "fold"}) == {"action": "check"}


def test_does_not_fire_when_something_owed_or_not_fold():
    assert features.free_check_guard(OWED, {"action": "fold"}) == {"action": "fold"}
    assert features.free_check_guard(S2026, {"action": "raise", "amount": 300}) == {"action": "raise", "amount": 300}
    assert "guard.free_check" not in counters.counters_snapshot()


def test_flag_off_restores_old_reply(monkeypatch):
    monkeypatch.setattr(features, "FLAGS", {"guard_free_check": "off"})
    assert features.free_check_guard(S2026, {"action": "fold"}) == {"action": "fold"}
    assert "guard.free_check" not in counters.counters_snapshot()


def test_validate_flag():
    features.validate_flag("guard_free_check", "off")
    with pytest.raises(ValueError):
        features.validate_flag("guard_free_check", "maybe")


@pytest.mark.parametrize("state,flags,expect,count", [(S2026, {}, "check", 1), (S2027, {}, "check", 1),
                                                       (S2027, {"guard_free_check": "off"}, "fold", None), (OWED, {}, "fold", None)])
def test_through_decide(monkeypatch, state, flags, expect, count):
    monkeypatch.setattr(features, "FLAGS", flags)
    monkeypatch.setattr(main, "_pipeline", lambda st, b: {"action": "fold"})
    r = main.decide(dict(state, hand_id="g1", seat_to_act=0, players=[], action_log=[]))
    assert r["action"] == expect
    assert r.get("_dbg", {}).get("guard.free_check") == count
