"""eq_cal=both (s9/eq_cal3.py): the call side's bands, cell index, stack-risk scope and rule; the dispatcher that leaves every other
eq_cal value alone; the bundler; switch-off identity (a both build whose call table never calls answers exactly like the frozen ev8d on
the 10,405-request corpus); and a counters smoke on the corpus.

  .venv/bin/python -m pytest tests/test_eq_cal3.py -q -p no:warnings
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
from s9 import eq_cal3 as E3                        # noqa: E402
from s9 import features as FT                       # noqa: E402
from s9 import eq_cal3_tables as T3                 # noqa: E402

RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"
FROZEN_EV8D = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev8d" / "bot.py"
EV8D_FLAGS = {"eq_cal": "veto_calls", "ev_def3": "v2", "ev_hold": "v2", "ev_lvkeys": "on", "ev_reraise": "v13p", "ev_rr4": "min:ind:c",
              "ev_rr4_sq": "on", "ev_steal": "v3", "guard_can_raise": "on", "stack_from_game": "on"}
REPORT = {}


@pytest.fixture(scope="module")
def tmp(tmp_path_factory):
    d = tmp_path_factory.mktemp("eq_cal3")
    yield d
    print("\nEQ-CAL3 REPORT", json.dumps(REPORT, indent=1, sort_keys=True, default=str))


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _write(d, **kw):
    text, _ = B.build(**kw)
    d.mkdir(parents=True, exist_ok=True)
    (d / "bot.py").write_text(text, encoding="utf-8")
    return d / "bot.py"


def _state(street="flop", pot=1000, owed=300, stack=9000, n_opp=1):
    players = [{"seat": 0, "bot_id": "me", "stack": stack, "is_folded": False, "state": "active"}]
    for i in range(n_opp):
        players.append({"seat": i + 1, "bot_id": "v%d" % i, "stack": 9000, "is_folded": False, "state": "active"})
    return {"street": street, "amount_owed": owed, "your_stack": stack, "pot": pot, "players": players, "seat_to_act": 0}


# ------------------------------------------------------------------------------------------------ pieces
def test_bands_and_index():
    assert [E3.eqc3_own_band(x) for x in (None, 0.05, 0.1, 0.35, 0.49, 0.5, 0.9)] == [6, 0, 1, 3, 4, 5, 5]
    assert [E3.eqc3_size_band(x) for x in (0.3, 0.5, 0.51, 1.0, 1.01)] == [0, 0, 1, 1, 2]
    assert E3.eqc3_fb_band(9, 0.9) == 5 and E3.eqc3_fb_band(10, 0.2) == 0 and E3.eqc3_fb_band(10, 0.5) == 4
    assert tuple(T3.EQC3_DIMS) == (7, 3, 3, 6, 2) and len(T3.EQC3_TAB) == 7 * 3 * 3 * 6 * 2
    assert E3.eqc3_index(0, 0, 0, 0, False) == 0 and E3.eqc3_index(6, 2, 2, 5, True) == len(T3.EQC3_TAB) - 1
    assert all(0 <= v <= 1000 for v in T3.EQC3_TAB)


def test_rule_calls_only_folds_in_scope():
    acts = []
    fold = {"action": "fold"}
    # price = 300 / 1300 = .23; equity band low but the table value decides: force via the index's value
    st = _state()
    new, info = E3.eqc3_decide(st, fold, acts, "me", 10000, 1000, {}, 0.35)
    assert info and not info["risk"] and abs(info["price"] - 300 / 1300.0) < 1e-9
    assert (new == {"action": "call"}) == (info["cal"] >= info["price"])
    # stack-risk: inv0 + owed > a quarter of the hand-start stack -> nothing, flagged
    new, info = E3.eqc3_decide(_state(owed=1000, pot=3000), fold, acts, "me", 10000, 2000, {}, 0.35)
    assert new is None and info == {"risk": True}
    # not a fold, nothing owed, preflop: untouched
    assert E3.eqc3_decide(st, {"action": "call"}, acts, "me", 10000, 1000, {}, 0.35) == (None, None)
    assert E3.eqc3_decide(_state(owed=0), fold, acts, "me", 10000, 1000, {}, 0.35) == (None, None)
    assert E3.eqc3_decide(_state(street="preflop"), fold, acts, "me", 10000, 1000, {}, 0.35) == (None, None)


def test_rule_reads_the_bettor_and_multiway():
    acts = [{"street": "flop", "bot_id": "v0", "action": "raise", "put_in": 300, "to_call": 0}]
    cnt = {"v0": [20, 12]}
    _, a = E3.eqc3_decide(_state(), {"action": "fold"}, acts, "me", 10000, 1000, cnt, 0.35)
    _, b = E3.eqc3_decide(_state(), {"action": "fold"}, acts, "me", 10000, 1000, {}, 0.35)
    _, c = E3.eqc3_decide(_state(n_opp=2), {"action": "fold"}, acts, "me", 10000, 1000, {}, 0.35)
    assert a["fb"] == 4 and b["fb"] == 5 and c["idx"] == b["idx"] + 1


def test_dispatcher_keeps_every_other_value_and_the_flag_check():
    fn = dict(FT._REGISTRY)["eq_cal"]
    assert getattr(fn, "_eqc3", False) and [n for n, _ in FT._REGISTRY].count("eq_cal") == 1
    for v in ("both", "off", "veto", "veto_calls", "sub"):
        FT.validate_flag("eq_cal", v)
    with pytest.raises(ValueError):
        FT.validate_flag("eq_cal", "all")
    calls = []
    orig = fn.__defaults__[0]
    fn.__defaults__ = (lambda *a: calls.append(a[3]),)
    try:
        fn({}, None, {}, "veto")
        fn({}, None, {}, "veto_calls")
    finally:
        fn.__defaults__ = (orig,)
    assert calls == ["veto", "veto_calls"]


def test_bundler(tmp):
    text, _ = B.build(live_model=True, tracker=True, flags=dict(EV8D_FLAGS))
    assert " s9/eq_cal3.py --" not in text
    if FROZEN_EV8D.exists():
        assert text == FROZEN_EV8D.read_text(encoding="utf-8")         # ev8d is reproduced byte for byte
    text2, _ = B.build(live_model=True, tracker=True, flags=dict(EV8D_FLAGS, eq_cal="both"))
    assert " s9/eq_cal3.py --" in text2 and " s9/eq_cal3_tables.py --" in text2


# ------------------------------------------------------------------------------------------------ corpus
def _records():
    by = {}
    with gzip.open(RECORDS, "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            by.setdefault(d["m"], []).append(d["state"])
    mids, n = [], 0
    for m in sorted(by):
        if n >= 10_000:
            break
        mids.append(m)
        n += len(by[m])
    return by, mids


def _replay(args):
    mid, states, bundle = args
    m = _load(bundle, "r3_" + mid + "_" + Path(bundle).parent.name)
    assert m.decide({"type": "warmup"}) == {"ok": True}
    return mid, [m.decide(copy.deepcopy(s)) for s in states]


def test_switch_off_answers_like_the_frozen_ev8d(tmp):
    """Identity: a both build whose call table is all zeros never calls, so it must answer exactly like ev8d (veto_calls)."""
    if not RECORDS.exists() or not FROZEN_EV8D.exists():
        pytest.skip("records or frozen ev8d missing")
    off = tmp / "eqc3_zero_tables"
    off.mkdir(exist_ok=True)
    text, _ = B.build(live_model=True, tracker=True, flags=dict(EV8D_FLAGS, eq_cal="both"))
    start = text.index("EQC3_TAB = (")
    end = text.index(")\n", start) + 2
    text = text[:start] + "EQC3_TAB = %r\n" % ((0,) * len(T3.EQC3_TAB),) + text[end:]
    b = off / "bot.py"
    b.write_text(text, encoding="utf-8")
    by, mids = _records()
    jobs = [(m, by[m], x) for m in mids for x in (FROZEN_EV8D, b)]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = list(ex.map(_replay, jobs))
    n = d = 0
    for i in range(0, len(res), 2):
        (_, a), (_, c) = res[i:i + 2]
        assert len(a) == len(c)
        for x, y in zip(a, c):
            n += 1
            d += x != y
    REPORT["both_zero_table_vs_frozen_ev8d"] = {"requests": n, "differing": d}
    assert n >= 10_000 and d == 0


def test_both_debug_fires_on_the_corpus(tmp):
    if not RECORDS.exists():
        pytest.skip("records missing")
    by, mids = _records()
    b = _write(tmp / "both_dbg", live_model=True, tracker=True, debug=True, flags=dict(EV8D_FLAGS, eq_cal="both"))
    tot = {}
    for mid in mids[:3]:
        m = _load(b, "b3dbg_" + mid)
        m.decide({"type": "warmup"})
        for s in by[mid]:
            r = m.decide(copy.deepcopy(s))
            for k, v in (r.get("_dbg") or {}).items():
                if k.startswith("eqc") or k.startswith("eq_cal"):
                    tot[k] = tot.get(k, 0) + v
    REPORT["both_corpus_counters_3_matches"] = {k: v for k, v in tot.items() if not k.startswith("eqc.cell") and k != "eqc3.cell"}
    assert tot.get("eqc3.hands", 0) > 0 and tot.get("eqc3.cand", 0) > 0
    assert "eq_cal.error" not in tot and "eqc3.ingest_error" not in tot
