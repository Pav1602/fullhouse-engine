"""trap_probe flag (s9/trap.py, idea E56): a randomised measurement, not a feature.

  nice -n 19 .venv/bin/python -m pytest tests/test_trap_probe.py -q -p no:warnings
"""
import importlib.util, sys, tempfile
from pathlib import Path
import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))
from s9 import features, counters, trap          # noqa: E402
from tools import bundle                          # noqa: E402

F = "ev_def3=v2,ev_hold=v2,ev_reraise=v13p,ev_rr4=min:ind:c,ev_rr4_sq=on,ev_steal=v3,ev_lvkeys=on,guard_can_raise=on,stack_from_game=on,eq_cal=veto,reanchor=on"


def _state(hid="m_h0007", street="flop", cards=("As", "Ah"), board=("Ad", "7c", "2d"), opps=1, owed=0, pot=300, stack=9000):
    players = [{"seat": 0, "bot_id": "hero", "stack": stack, "state": "active", "is_folded": False, "is_all_in": False}]
    for i in range(1, 6):
        live = i <= opps
        players.append({"seat": i, "bot_id": "b%d" % i, "stack": 9000, "state": "active" if live else "folded", "is_folded": not live, "is_all_in": False})
    return {"type": "action_request", "hand_id": hid, "street": street, "seat_to_act": 0, "pot": pot, "community_cards": list(board),
            "current_bet": owed, "min_raise_to": 100, "amount_owed": owed, "can_check": owed == 0, "your_cards": list(cards), "your_stack": stack,
            "your_bet_this_street": 0, "players": players, "action_log": []}


BET = {"action": "raise", "amount": 200}


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setitem(features.FLAGS, "trap_probe", "on")
    monkeypatch.setattr(counters, "DEBUG", True)
    monkeypatch.setattr(trap, "_TRAP_DONE", set())
    counters.counters_reset()
    yield
    counters.counters_reset()


def test_flag_default_off_and_values():
    features.validate_flag("trap_probe", "on"); features.validate_flag("trap_probe", "off")
    with pytest.raises(ValueError):
        features.validate_flag("trap_probe", "maybe")
    assert "trap_probe" not in features.FLAGS
    assert trap.trap_post(_state(), BET) == BET           # flag absent: untouched


def test_bundle_only_with_flag_and_needs_live_model():
    off, _ = bundle.build(debug=True, flags=bundle.parse_flags(F), live_model=True)
    assert "def trap_post" not in off
    on_, _ = bundle.build(debug=True, flags=bundle.parse_flags(F + ",trap_probe=on"), live_model=True)
    assert "def trap_post" in on_
    with pytest.raises(bundle.BundleError):
        bundle.build(flags=bundle.parse_flags("trap_probe=on"))


def test_both_arms_occur_and_are_deterministic(on):
    arms = {}
    for h in range(200):
        s = _state(hid="m_h%04d" % h)
        trap._TRAP_DONE.clear()
        r1 = trap.trap_post(s, BET)
        trap._TRAP_DONE.clear()
        assert trap.trap_post(s, BET) == r1               # same hand, street, cards: same coin
        arms[r1["action"]] = arms.get(r1["action"], 0) + 1
    assert set(arms) == {"check", "raise"} and 60 < arms["check"] < 140, arms


def test_override_is_a_legal_check_and_counted(on):
    for h in range(40):
        counters.counters_reset(); trap._TRAP_DONE.clear()
        r = trap.trap_post(_state(hid="m_h%04d" % h), BET)
        c = counters.counters_snapshot()
        assert c["trap.spot"] == 1 and (("trap.arm.trap" in c) != ("trap.arm.bet" in c))
        assert c.get("trap.override", 0) == (1 if r == {"action": "check"} else 0)
        assert c["trap.street"] == 1 and c["trap.opp_seat"] == 1 and c["trap.size"] == 200 and c["trap.pot"] == 300 and c["trap.eq_milli"] >= 800
        assert c["trap.f_d"] == -1 and c["trap.pos"] == 0     # no live tracker in this test


def test_only_first_eligible_spot_of_a_hand(on):
    s = _state(hid="m_h0001")
    first = trap.trap_post(s, BET)
    counters.counters_reset()
    assert trap.trap_post(_state(hid="m_h0001", street="turn", board=("Ad", "7c", "2d", "9h")), BET) == BET     # later spot of the same hand: base plays on
    assert counters.counters_snapshot() == {}
    assert first in ({"action": "check"}, BET)


@pytest.mark.parametrize("kw,base", [
    (dict(cards=("7h", "3s"), board=("Ad", "Kc", "9s")), BET),                                    # weak hand: equity below the bar
    (dict(opps=2), BET),                                                # two opponents
    (dict(street="river", board=("Ad", "7c", "2d", "9h", "3s")), BET),  # river
    (dict(owed=100), {"action": "raise", "amount": 400}),               # facing a bet: a raise, not a bet
    (dict(), {"action": "check"}),                                      # base checks
    (dict(), {"action": "call"}),
])
def test_not_eligible_is_untouched(on, kw, base):
    assert trap.trap_post(_state(**kw), base) == base
    assert "trap.spot" not in counters.counters_snapshot()


def test_all_in_bet_is_eligible(on):
    seen = set()
    for h in range(60):
        trap._TRAP_DONE.clear()
        r = trap.trap_post(_state(hid="m_h%04d" % h), {"action": "all_in"})
        seen.add(r["action"])
    assert seen == {"check", "all_in"}


def test_equity_is_seeded_and_sane():
    assert trap._trap_equity(["As", "Ah"], ["Ad", "7c", "2d"], 5) == trap._trap_equity(["As", "Ah"], ["Ad", "7c", "2d"], 5)
    assert trap._trap_equity(["As", "Ah"], ["Ad", "7c", "2d"], 5) > 0.9
    assert trap._trap_equity(["7h", "2s"], ["Ad", "Kc", "Qd"], 5) < 0.3


def test_bundled_debug_build_logs_a_row_and_flag_off_does_not():
    texts = {}
    for name, fl in (("on", F + ",trap_probe=on"), ("off", F)):
        txt, _ = bundle.build(debug=True, flags=bundle.parse_flags(fl), live_model=True)
        d = Path(tempfile.mkdtemp(prefix="trapb_")) / "bot.py"
        d.write_text(txt)
        spec = importlib.util.spec_from_file_location("trapbot_" + name, str(d)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        assert m.decide({"type": "warmup"}) == {"ok": True}
        texts[name] = m
    rows = 0
    for h in range(30):
        s = _state(hid="m_h%04d" % h)
        s["community_cards"] = ["Ad", "As", "2d"]; s["your_cards"] = ["Ah", "Ac"]
        r_on, r_off = texts["on"].decide(s), texts["off"].decide(dict(s))
        assert "trap.spot" not in (r_off.get("_dbg") or {})
        d = r_on.get("_dbg") or {}
        if "trap.spot" in d:
            rows += 1
            assert ("trap.arm.trap" in d) == (r_on["action"] == "check")
            assert r_off["action"] != "check" or r_on["action"] == "check"
    assert rows > 0
