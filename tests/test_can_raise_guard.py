"""Format flags `guard_can_raise` (s9/features.py can_raise_guard, hooked in s9/main.py decide) and `stack_from_game` (s9/legacy_base.py _init_stack,
_latch_match_start). Both default OFF.

  .venv/bin/python -m pytest tests/test_can_raise_guard.py -q -p no:warnings

Every bundle is built into a pytest temporary directory; nothing under bots/variants/ is written. The corpus tests replay recorded request streams
(results/s9_equiv/records.jsonl.gz = 2026 requests; results/experiments/format/corpus_2027.jsonl.gz = 2027 requests recorded from ev2g by
results/experiments/format/record_corpus.py) through the frozen results/gate1/frozen/ev2g/bot.py and through fresh builds.
"""
import copy
import gzip
import importlib.util
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))

from s9 import counters, features, main, legacy_base as LB   # noqa: E402
from tools import bundle as B                                 # noqa: E402

RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"
CORPUS_2027 = S2 / "results" / "experiments" / "format" / "corpus_2027.jsonl.gz"
FROZEN_EV2G = S2 / "results" / "gate1" / "frozen" / "ev2g" / "bot.py"
EV2G_FLAGS = {"ev_reraise": "v12", "ev_steal": "on"}
BUILD = None
REPORT = {}

S27 = dict(type="action_request", street="flop", amount_owed=0, can_check=True, can_raise=False, your_stack=9000, min_raise_to=200)
OWED27 = dict(S27, amount_owed=50, can_check=False)


@pytest.fixture(scope="session", autouse=True)
def builds(tmp_path_factory):
    global BUILD
    BUILD = tmp_path_factory.mktemp("fmt_bundles")
    yield
    print("\nCAN-RAISE-GUARD REPORT", json.dumps(REPORT, indent=1, sort_keys=True, default=str))


@pytest.fixture(autouse=True)
def _dbg(monkeypatch):
    monkeypatch.setattr(counters, "DEBUG", True)
    monkeypatch.setattr(features, "FLAGS", {})
    monkeypatch.setattr(LB, "_MATCH_START", None)
    monkeypatch.setattr(LB, "_MATCH_H0", None)
    counters.counters_reset()


# ------------------------------------------------------------------------------------------------ guard_can_raise, unit
@pytest.mark.parametrize("reply", [{"action": "raise", "amount": 400}, {"action": "all_in"}])
def test_raise_when_not_allowed_becomes_check_or_call(monkeypatch, reply):
    monkeypatch.setattr(features, "FLAGS", {"guard_can_raise": "on"})
    assert features.can_raise_guard(S27, reply) == {"action": "check"}
    assert features.can_raise_guard(OWED27, reply) == {"action": "call"}
    assert counters.counters_snapshot()["guard.can_raise"] == 2


def test_untouched_cases(monkeypatch):
    monkeypatch.setattr(features, "FLAGS", {"guard_can_raise": "on"})
    r = {"action": "raise", "amount": 400}
    assert features.can_raise_guard(dict(S27, can_raise=True), r) == r              # raising allowed
    st = {k: v for k, v in S27.items() if k != "can_raise"}
    assert features.can_raise_guard(st, r) == r                                     # 2026 request: no key, never fires
    for a in ({"action": "fold"}, {"action": "call"}, {"action": "check"}):
        assert features.can_raise_guard(OWED27, a) == a
    assert "guard.can_raise" not in counters.counters_snapshot()


def test_flag_off_or_absent_changes_nothing(monkeypatch):
    r = {"action": "all_in"}
    assert features.can_raise_guard(S27, r) == r
    monkeypatch.setattr(features, "FLAGS", {"guard_can_raise": "off"})
    assert features.can_raise_guard(S27, r) == r
    assert "guard.can_raise" not in counters.counters_snapshot()


def test_validate_flags():
    for f in ("guard_can_raise", "stack_from_game"):
        features.validate_flag(f, "on")
        features.validate_flag(f, "off")
        with pytest.raises(ValueError):
            features.validate_flag(f, "maybe")


@pytest.mark.parametrize("flags,state,base,expect,count", [
    ({"guard_can_raise": "on"}, S27, {"action": "raise", "amount": 400}, "check", 1),
    ({"guard_can_raise": "on"}, OWED27, {"action": "all_in"}, "call", 1),
    ({}, OWED27, {"action": "all_in"}, "all_in", None),
    ({"guard_can_raise": "on"}, dict(OWED27, can_raise=True), {"action": "all_in"}, "all_in", None)])
def test_through_decide(monkeypatch, flags, state, base, expect, count):
    monkeypatch.setattr(features, "FLAGS", flags)
    monkeypatch.setattr(main, "_pipeline", lambda st, b: dict(base))
    r = main.decide(dict(state, hand_id="g1_h0001", seat_to_act=0, players=[], action_log=[]))
    assert r["action"] == expect
    assert r.get("_dbg", {}).get("guard.can_raise") == count


# ------------------------------------------------------------------------------------------------ stack_from_game, unit
def _first_req(stack, posted=0, hid="m_h0000", seat=3):
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100}]
    if posted:
        log = [{"seat": seat, "action": "big_blind", "amount": posted}]
    return {"hand_id": hid, "seat_to_act": seat, "your_stack": stack, "action_log": log}


def test_init_stack_is_constant_unless_flag_on(monkeypatch):
    LB._latch_match_start(_first_req(4900, posted=100))
    assert LB._init_stack() == 10000                                  # flag off: the latch value is not used
    monkeypatch.setattr(features, "FLAGS", {"stack_from_game": "on"})
    assert LB._init_stack() == 5000                                   # latched 4900 + 100 posted


def test_latch_rules(monkeypatch):
    monkeypatch.setattr(features, "FLAGS", {"stack_from_game": "on"})
    assert LB._init_stack() == 10000                                  # nothing seen yet
    LB._latch_match_start(_first_req(9000, hid="m_h0007"))
    assert LB._MATCH_START is None                                    # first request not in hand 0: keep the constant
    st = _first_req(1900, posted=100)
    LB._latch_match_start(st)
    assert LB._init_stack() == 2000
    later = _first_req(1500, hid="m_h0000")
    later["action_log"].append({"seat": 3, "action": "raise", "amount": 300})
    LB._latch_match_start(later)                                      # same hand: not re-latched
    assert LB._init_stack() == 2000
    LB._latch_match_start(_first_req(4900, posted=100, hid="n_h0000"))    # a new match in the same process
    assert LB._init_stack() == 5000


def test_standing_modifier_input_at_start(monkeypatch):
    """At the first hand of a 2,000-chip match the standing delta is 0 with the flag, -8000 without."""
    seen = {}
    for flag, want in (("off", -8000), ("on", 0)):
        monkeypatch.setattr(features, "FLAGS", {"stack_from_game": flag})
        monkeypatch.setattr(LB, "_MATCH_START", None)
        monkeypatch.setattr(LB, "_MATCH_H0", None)
        gs = {"hand_id": "z_h0000", "seat_to_act": 0, "your_stack": 1900, "action_log": [{"seat": 0, "action": "big_blind", "amount": 100}]}
        try:
            LB.legacy_decide(gs)                                      # incomplete request: only the standing update before it fails is needed
        except Exception:
            pass
        seen[flag] = LB.our_match_delta
        assert seen[flag] == want


# ------------------------------------------------------------------------------------------------ bundles and corpus replay
def _write(d, **kw):
    text, _ = B.build(**kw)
    d.mkdir(parents=True, exist_ok=True)
    f = d / "bot.py"
    f.write_text(text, encoding="utf-8")
    return f


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _replay(args):
    mid, states, bundle = args
    m = _load(bundle, "r_" + mid.replace(".", "_"))
    assert m.decide({"type": "warmup"}) == {"ok": True}
    return mid, [m.decide(copy.deepcopy(s)) for s in states]


def _corpus(path, limit):
    by = {}
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            by.setdefault(d["m"], []).append(d["state"])
    mids, n = [], 0
    for m in sorted(by):
        if n >= limit:
            break
        mids.append(m)
        n += len(by[m])
    return by, mids


def _replay_all(by, mids, bundles):
    jobs = [(m, by[m], b) for m in mids for b in bundles]
    with ProcessPoolExecutor(max_workers=4) as ex:
        res = list(ex.map(_replay, jobs))
    k = len(bundles)
    return [res[i:i + k] for i in range(0, len(res), k)]


def test_bundler_builds_and_rejects():
    f = _write(BUILD / "ev2g_fmt", live_model=True, flags=dict(EV2G_FLAGS, guard_can_raise="on", stack_from_game="on"))
    assert "can_raise_guard" in f.read_text(encoding="utf-8")
    with pytest.raises(B.BundleError):
        B.build(live_model=True, flags={"guard_can_raise": "yes"})


def test_flags_off_and_stack_from_game_at_10000_equal_frozen_ev2g_on_2026_corpus():
    """Flags absent, flags explicitly off, guard on (2026 requests have no can_raise key), stack_from_game on (corpus matches start at 10,000):
    0 replies differ from the frozen ev2g on >= 10,000 recorded requests."""
    if not RECORDS.exists() or not FROZEN_EV2G.exists():
        pytest.skip("records or frozen ev2g missing")
    arms = {"absent": EV2G_FLAGS, "off": dict(EV2G_FLAGS, guard_can_raise="off", stack_from_game="off"),
            "guard_on": dict(EV2G_FLAGS, guard_can_raise="on"), "stack_on": dict(EV2G_FLAGS, stack_from_game="on")}
    bundles = [FROZEN_EV2G] + [_write(BUILD / ("c26_" + k), live_model=True, flags=v) for k, v in arms.items()]
    by, mids = _corpus(RECORDS, 10_000)
    diff = {k: 0 for k in arms}
    n = 0
    for row in _replay_all(by, mids, bundles):
        base = row[0][1]
        for (k, _), (_, out) in zip(arms.items(), row[1:]):
            assert len(out) == len(base)
            diff[k] += sum(a != b for a, b in zip(base, out))
        n += len(base)
    REPORT["corpus_2026"] = {"requests": n, "matches": len(mids), "differing_vs_frozen_ev2g": diff}
    assert n >= 10_000 and all(v == 0 for v in diff.values())


def test_guard_on_differs_only_where_can_raise_is_false_on_2027_corpus():
    if not CORPUS_2027.exists() or not FROZEN_EV2G.exists():
        pytest.skip("2027 corpus or frozen ev2g missing")
    off = _write(BUILD / "c27_off", live_model=True, flags=dict(EV2G_FLAGS, guard_can_raise="off"))
    on = _write(BUILD / "c27_on", live_model=True, flags=dict(EV2G_FLAGS, guard_can_raise="on"))
    both = _write(BUILD / "c27_both", live_model=True, flags=dict(EV2G_FLAGS, guard_can_raise="on", stack_from_game="on"))
    by, mids = _corpus(CORPUS_2027, 10 ** 9)
    n = d_off = d_on = d_both = d_on_ok = n_cannot_raise_raise = n_cannot = 0
    for row in _replay_all(by, mids, [FROZEN_EV2G, off, on, both]):
        mid = row[0][0]
        for st, a, o, g, b in zip(by[mid], row[0][1], row[1][1], row[2][1], row[3][1]):
            n += 1
            d_off += a != o
            cannot = st.get("can_raise") is False
            n_cannot += cannot
            was = cannot and a.get("action") in ("raise", "all_in")
            n_cannot_raise_raise += was
            if a != g:
                d_on += 1
                d_on_ok += was and g == ({"action": "call"} if st.get("amount_owed", 0) > 0 else {"action": "check"})
            else:
                assert not was                                        # every disallowed raise was replaced
            d_both += a != b
    REPORT["corpus_2027"] = {"requests": n, "matches": len(mids), "can_raise_false_requests": n_cannot, "frozen_raise_or_allin_there": n_cannot_raise_raise,
                             "differing_flag_off": d_off, "differing_guard_on": d_on, "differing_guard_on_not_explained": d_on - d_on_ok,
                             "differing_guard_and_stack_on": d_both}
    assert n_cannot_raise_raise > 0 and d_off == 0
    assert d_on == n_cannot_raise_raise and d_on_ok == d_on
    assert d_both == d_on                                            # stack_from_game at 10,000 adds nothing
