"""river_size=pub (s9/river_size.py): the sizing and its clamps on hand-made requests, the counter of changed bets, the flag-off identity with the frozen ev8b on the recorded request corpus,
the collector row in bench/evcollect.py, and the bundles. docs/season2/notes/river-size-pricing.md.

  .venv/bin/python -m pytest tests/test_river_size.py -q -p no:warnings      # about two minutes; the replay uses 2 processes (the per-worker cap)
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

from tools import bundle as B                       # noqa: E402
from s9 import river_size as R                      # noqa: E402

RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"
EV8B = S2 / "bots" / "variants" / "ev8b" / "bot.py"
EV8B_FLAGS = {"eq_cal": "veto", "ev_def3": "v2", "ev_hold": "v2", "ev_lvkeys": "on", "ev_reraise": "v13p", "ev_rr4": "min:ind:c", "ev_rr4_sq": "on", "ev_steal": "v3", "guard_can_raise": "on", "stack_from_game": "on"}
BUILD = None


@pytest.fixture(scope="session", autouse=True)
def builds(tmp_path_factory):
    global BUILD
    BUILD = tmp_path_factory.mktemp("river_size_bundles")
    yield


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


def _st(pot=1000, owed=0, stack=9000, bet0=0, min_to=100, street="river"):
    return {"street": street, "pot": pot, "amount_owed": owed, "your_stack": stack, "your_bet_this_street": bet0, "min_raise_to": min_to}


def test_constants_are_named_and_documented():
    assert R.RS_SHOVE_STACK_POT == 1.5 and R.RS_SIZE == 0.9
    assert "river-size-pricing.md" in (S2 / "s9" / "river_size.py").read_text()


def test_sizing_bet_and_clamps():
    assert R.rs_amount(_st()) == 900                                   # 0.9 of the pot
    assert R.rs_amount(_st(stack=1500)) == 1500                        # at most 1.5 pots behind: all in
    assert R.rs_amount(_st(stack=1501)) == 900                         # one chip more: the size
    assert R.rs_amount(_st(pot=40, min_to=100, stack=9000)) == 100     # never below the minimum raise
    assert R.rs_amount(_st(pot=1000, stack=800)) == 800                # stack under the pot: all in
    assert R.rs_amount(_st(pot=1000, stack=9000, bet0=0, min_to=2000)) == 2000
    assert R.rs_amount(_st(owed=500, stack=400)) is None               # cannot raise


def test_sizing_raise_facing_a_bet():
    # pot 1400 with 400 to call: 0.9 of the pot after calling (1800) = 1620, on top of the call: raise to 400 + 1620 = 2020
    assert R.rs_amount(_st(pot=1400, owed=400, stack=9000)) == 2020
    assert R.rs_amount(_st(pot=1400, owed=400, stack=9000, bet0=300)) == 2320      # our earlier chips this street are added
    assert R.rs_amount(_st(pot=1400, owed=400, stack=2000)) == 2000                # 2000 <= 1.5 * 1400: all in


def test_feature_changes_amount_only_and_counts():
    import s9.features as F
    r = F._REGISTRY and dict(F._REGISTRY)["river_size"]
    s = _st()
    assert r(s, None, {"action": "raise", "amount": 500}, "pub") == {"action": "raise", "amount": 900}
    assert r(s, None, {"action": "raise", "amount": 900}, "pub") is None           # already that size: no change, no count
    assert r(s, None, {"action": "check"}, "pub") is None and r(s, None, {"action": "fold"}, "pub") is None and r(s, None, {"action": "call"}, "pub") is None
    assert r(_st(street="turn"), None, {"action": "raise", "amount": 500}, "pub") is None
    assert r(s, None, {"action": "raise", "amount": 500}, "off") is None
    assert r(s, None, {"action": "all_in"}, "pub") == {"action": "raise", "amount": 900}      # a shove of 9000 into 1000 is cut to the size
    assert r(_st(stack=1200), None, {"action": "raise", "amount": 500}, "pub") == {"action": "raise", "amount": 1200}


def test_flag_values_and_bundling():
    with pytest.raises(Exception):
        B.build(live_model=True, flags=dict(EV8B_FLAGS, river_size="maybe"))
    on = _write(BUILD / "on", live_model=True, flags=dict(EV8B_FLAGS, river_size="pub")).read_text()
    off = _write(BUILD / "off", live_model=True, flags=dict(EV8B_FLAGS)).read_text()
    assert "RS_SIZE" in on and "RS_SIZE" not in off


def _replay(args):
    mid, states, bundle = args
    m = _load(bundle, "r_" + mid)
    assert m.decide({"type": "warmup"}) == {"ok": True}
    return mid, [m.decide(copy.deepcopy(s)) for s in states]


def _records(limit=10_000):
    by = {}
    with gzip.open(RECORDS, "rt", encoding="utf-8") as f:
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


def test_flag_off_identity_and_flag_on_changes_only_river_amounts():
    """The ev8b flag set rebuilt from today's sources, with river_size=off and without the flag, answer exactly like the stored ev8b on 10,000+ recorded requests (0 differences);
    with river_size=pub every difference is a river raise whose amount changed, and the debug build counts them."""
    if not RECORDS.exists() or not EV8B.exists():
        pytest.skip("records or ev8b missing")
    off = _write(BUILD / "ev8b_off", live_model=True, flags=dict(EV8B_FLAGS, river_size="off"))
    plain = _write(BUILD / "ev8b_plain", live_model=True, flags=dict(EV8B_FLAGS))
    pub = _write(BUILD / "ev8r", live_model=True, flags=dict(EV8B_FLAGS, river_size="pub"))
    by, mids = _records()
    bundles = [EV8B, off, plain, pub]
    jobs = [(m, by[m], b) for m in mids for b in bundles]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = list(ex.map(_replay, jobs))
    n = d_off = d_plain = d_pub = bad = 0
    for i in range(0, len(res), 4):
        (mid, a), (_, b), (_, c), (_, d) = res[i:i + 4]
        states = by[mid]
        for s, x, y, z, w in zip(states, a, b, c, d):
            n += 1
            d_off += x != y
            d_plain += x != z
            if x != w:
                d_pub += 1
                ok = s.get("street") == "river" and x.get("action") in ("raise", "all_in") and w.get("action") == "raise"
                bad += not ok
    assert n >= 10_000 and d_off == 0 and d_plain == 0
    assert d_pub > 0 and bad == 0, (d_pub, bad)
    print("\nRIVER_SIZE identity: requests %d, differences flag off %d, flag omitted %d, flag pub %d (all river raises %s)" % (n, d_off, d_plain, d_pub, bad == 0))


def test_collector_row_fields_and_after_effects():
    from bench import evcollect as EC
    row = {"kind": "river_bet", "river_idx": 0, "cards": ["As", "Ad"], "board": ["2c", "7d", "9h", "Js", "3s"]}
    h = {"events": [{"type": "action", "street": "river", "bot_id": "hero", "action": "raise"}, {"type": "action", "street": "river", "bot_id": "x", "action": "call"},
                    {"type": "showdown", "revealed": {"hero": ["As", "Ad"], "x": ["Kc", "Kd"]}, "community_cards": ["2c", "7d", "9h", "Js", "3s"]}]}
    r = EC._river_row(dict(row), h, "hero")
    assert r["called"] is True and r["raised"] is False and r["all_fold"] is False and r["eq_called"] == 1.0 and r["hand_class"] == "Pair"
    h2 = {"events": [{"type": "action", "street": "river", "bot_id": "hero", "action": "raise"}, {"type": "action", "street": "river", "bot_id": "x", "action": "fold"}]}
    r2 = EC._river_row(dict(row), h2, "hero")
    assert r2["all_fold"] is True and r2["called"] is False and "eq_called" not in r2
