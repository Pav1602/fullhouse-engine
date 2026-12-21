"""audit flag (s9/audit.py, idea E57): the within-match coin-flip audit. Debug builds with the live model only.

  nice -n 19 .venv/bin/python -m pytest tests/test_audit.py -q -p no:warnings
The full correctness run on the 10,405-request corpus is results/experiments/audit/t_correct.py (counts in correct.json); this file checks the pieces and one corpus match.
"""
import copy, gzip, importlib.util, json, sys
from pathlib import Path
import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))
from s9 import features, audit      # noqa: E402
from tools import bundle             # noqa: E402

BASE = "ev_def3=v2,ev_hold=v2,ev_reraise=v13p,ev_rr4=min:ind:c,ev_rr4_sq=on,ev_steal=v3,ev_lvkeys=on,guard_can_raise=on,stack_from_game=on,eq_cal=veto,reanchor=on"


def test_flag_values():
    assert features.audit_parse("coin:0.3") == (None, 0.3)
    assert features.audit_parse("mod:ev_steal:1") == ("ev_steal", 1.0)
    for bad in ("coin", "coin:2", "mod:nope:0.5", "mod:ev_steal", "x:1"):
        with pytest.raises(ValueError):
            features.audit_parse(bad)
    features.validate_flag("audit", "coin:0.3")
    assert "audit" not in features.FLAGS and features._AUDIT_HOOK[0] is None      # default off, no hook


def test_bundle_rules():
    with pytest.raises(bundle.BundleError):
        bundle.build(debug=False, flags=bundle.parse_flags(BASE + ",audit=coin:0.3"), live_model=True)
    with pytest.raises(bundle.BundleError):
        bundle.build(debug=True, flags=bundle.parse_flags("audit=coin:0.3"))
    off, _ = bundle.build(debug=True, flags=bundle.parse_flags(BASE), live_model=True)
    on, _ = bundle.build(debug=True, flags=bundle.parse_flags(BASE + ",audit=coin:0.3"), live_model=True)
    assert "def lv_pair" not in off and "def lv_pair" in on
    assert "eq_cal value must be" in off and "veto_nt" in off        # the test values exist in every build, unused by default


def _state(h):
    return {"hand_id": "m_h%04d" % h, "street": "flop", "seat_to_act": 0, "pot": 300, "amount_owed": 0, "your_stack": 9000,
            "players": [{"seat": s, "state": "active", "is_folded": False} for s in range(4)], "action_log": []}


def test_coin_is_deterministic_independent_and_about_p(monkeypatch):
    monkeypatch.setitem(features.FLAGS, "audit", "coin:0.3")
    monkeypatch.setattr(audit, "_aud_hidden", lambda: 12345)
    a = [audit._aud_withheld(_state(h), "ev_steal") for h in range(4000)]
    b = [audit._aud_withheld(_state(h), "ev_hold") for h in range(4000)]
    assert a == [audit._aud_withheld(_state(h), "ev_steal") for h in range(4000)]
    assert abs(sum(a) / 4000 - 0.3) < 0.03 and abs(sum(b) / 4000 - 0.3) < 0.03
    both = sum(1 for x, y in zip(a, b) if x and y) / 4000
    assert abs(both - 0.09) < 0.025                                  # independent: P(both) = .09
    monkeypatch.setattr(audit, "_aud_hidden", lambda: 999)
    assert a != [audit._aud_withheld(_state(h), "ev_steal") for h in range(4000)]      # the hidden seed matters
    monkeypatch.setitem(features.FLAGS, "audit", "mod:ev_hold:1")
    assert all(audit._aud_withheld(_state(h), "ev_hold") for h in range(50)) and not any(audit._aud_withheld(_state(h), "ev_steal") for h in range(50))
    monkeypatch.setitem(features.FLAGS, "audit", "coin:0")
    assert not any(audit._aud_withheld(_state(h), "ev_hold") for h in range(50))


def test_targets():
    s = _state(1); s["seat_to_act"] = 0
    s["action_log"] = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100}, {"seat": 3, "action": "raise", "amount": 250}]
    assert audit._aud_targets(s, "ev_hold") == [3]
    assert audit._aud_targets(s, "trim") == [1, 2, 3]
    s["action_log"] = s["action_log"][:2]
    assert audit._aud_targets(s, "ev_steal") == [1, 2, 3]


def _load(flags, name):
    text, _ = bundle.build(debug=True, flags=bundle.parse_flags(flags), live_model=True)
    p = Path(__import__("tempfile").mkdtemp(prefix="aud_")) / "bot.py"; p.write_text(text)
    spec = importlib.util.spec_from_file_location(name, str(p)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.decide({"type": "warmup"}) == {"ok": True}
    return m


def test_one_corpus_match_apply_and_withhold():
    states = []
    with gzip.open(S2 / "results/s9_equiv/records.jsonl.gz", "rt") as f:
        first = None
        for line in f:
            d = json.loads(line); first = first or d["m"]
            if d["m"] != first:
                break
            states.append(d["state"])
    ref = _load(BASE, "aud_ref")
    app = _load(BASE + ",audit=coin:0", "aud_app")
    wh = _load(BASE + ",audit=mod:ev_steal:1", "aud_wh")
    off = _load(BASE.replace("ev_steal=v3", "ev_steal=off"), "aud_off")
    spots = 0
    for s in states:
        r0, r1, r2, r3 = (m.decide(copy.deepcopy(s)) for m in (ref, app, wh, off))
        k = lambda r: (r.get("action"), r.get("amount"))
        assert k(r0) == k(r1) and k(r2) == k(r3)
        spots += any(x.startswith("aud.s.ev_steal.withheld") for x in (r2.get("_dbg") or {}))
    assert spots > 0


def test_e61_class():
    from s9.e61 import e61_class as c
    assert c(["Ah", "Kd"], ["2c", "7s", "9h"]) == "overcards"
    assert c(["9d", "9c"], ["2c", "7s", "Kh"]) == "pair"
    assert c(["Jh", "Th"], ["2h", "7h", "9d"]) == "flush_draw"
    assert c(["Jd", "Tc"], ["9h", "8s", "2c"]) == "open_ended"
    assert c(["Jd", "Tc"], ["9h", "7s", "2c"]) == "gutshot"
    assert c(["As", "Kd"], ["Qc", "Jh", "Ts"]) is None
    assert c(["7h", "2d"], ["Ac", "Ks", "9h"]) is None
