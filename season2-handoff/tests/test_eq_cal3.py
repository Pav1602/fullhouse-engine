"""eq_cal=both (s9/eq_cal3.py): the call side's bands, cell index, stack-risk scope and rule; the dispatcher that leaves every other
eq_cal value alone; the bundler; switch-off identity (a both build whose equity tables are zero, so it never calls, answers exactly like the frozen ev8d on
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
from s9 import features as FT                       # noqa: E402

# s9/eq_cal3.py re-binds the process-wide eq_cal dispatcher in s9.features._REGISTRY at import time, and s9/eq_cal2.py does the same;
# the last import wins. Importing eq_cal3 at collection time made it win over eq_cal2 for the whole session and broke test_eq_cal2.py in
# a full run. So import it lazily, when the first test of this module runs (see the autouse fixture below).
E3 = T3 = None

RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"
FROZEN_EV8D = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev8d" / "bot.py"
EV8D_FLAGS = {"eq_cal": "veto_calls", "ev_def3": "v2", "ev_hold": "v2", "ev_lvkeys": "on", "ev_reraise": "v13p", "ev_rr4": "min:ind:c",
              "ev_rr4_sq": "on", "ev_steal": "v3", "guard_can_raise": "on", "stack_from_game": "on"}
REPORT = {}


@pytest.fixture(scope="module", autouse=True)
def _late_import_eq_cal3():
    global E3, T3
    from s9 import eq_cal3 as _E3, eq_cal3_tables as _T3
    E3, T3 = _E3, _T3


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
def _a(street, bot, action, put_in, to_call, pot_before):
    return {"street": street, "bot_id": bot, "action": action, "put_in": put_in, "to_call": to_call, "pot_before": pot_before}


def test_bands_and_classes():
    assert [E3.eqc3_raw_band(x) for x in (0.0, 0.09, 0.1, 0.55, 0.99, 1.0)] == [0, 0, 1, 5, 9, 9]
    assert [E3.eqc3_size_band(x) for x in (0.3, 0.5, 0.51, 1.0, 1.01)] == [0, 0, 1, 1, 2]
    assert [E3.eqc3_zclass(x) for x in (0.2, 1 / 3.0, 0.5, 0.67, 1.0, 3.0)] == [-1, 0, 0, 1, 2, 2]
    assert len(T3.EQC3_EV) == E3.EQC3_NRAW * 3 * 3 * 2 and len(T3.EQC3_EA) == E3.EQC3_NRAW * 3 * 2
    assert len(T3.EQC3_V) == 6 and all(len(r) == 3 and r[0] >= r[1] >= r[2] for r in T3.EQC3_V)


def test_raw_equity_is_deterministic():
    x = E3.eqc3_raw(["Ah", "Kd"], ["2c", "7s", "Jd"])
    assert x == E3.eqc3_raw(["Ah", "Kd"], ["2c", "7s", "Jd"]) and 0.4 < x < 0.8
    assert E3.eqc3_raw(["As", "Ah"], ["Ad", "Ac", "Kd", "2c", "3h"]) > 0.99


def test_scan_spots_and_counts():
    pre = [_a("preflop", "R", "raise", 300, 100, 150), _a("preflop", "C", "call", 200, 200, 450)]
    flop = [_a("flop", "C", "check", 0, 0, 650), _a("flop", "R", "raise", 650, 0, 650), _a("flop", "C", "call", 650, 650, 1300)]
    turn = [_a("turn", "C", "check", 0, 0, 1950), _a("turn", "R", "check", 0, 0, 1950)]
    river = [_a("river", "C", "raise", 300, 0, 1950), _a("river", "R", "fold", 0, 300, 2250)]
    sc = E3.eqc3_scan(pre + flop + turn + river, 150)
    assert [(b, S, bet) for _, b, S, bet, _ in sc] == [("C", 1, False), ("R", 0, True), ("C", 3, False), ("R", 3, False), ("C", 4, True)]
    cnt = {}
    E3.eqc3_count_hand(pre + flop + turn + river, 150, cnt)
    assert cnt["R"][0] == [1, 1, 1, 1] and cnt["C"][4] == [1, 0, 0, 0] and cnt["C"][1] == [1, 0, 0, 0]
    assert E3.eqc3_facing(pre + flop[:2], 150, "flop", "C") == ("R", 0, 1.0)
    assert E3.eqc3_facing(pre + flop[:2] + [_a("flop", "X", "raise", 2000, 650, 1300)], 150, "flop", "C") is None


def test_mixture():
    assert E3.eqc3_mix(0.2, 0.5, 0.3, 0, 0, 2.0) == (0.2, 0.3)                 # no record: f = v, e = e_v
    e, f = E3.eqc3_mix(0.2, 0.5, 0.3, 20, 20, 2.0, "bothq")                    # always bets
    q = (f - 0.3) / 0.7
    assert abs(f - (20 + 0.6) / 22) < 1e-12 and abs(e - (0.2 + (1 - 0.3 / f) * q * 0.3)) < 1e-12
    e2, _ = E3.eqc3_mix(0.2, 0.5, 0.3, 20, 20, 2.0)                            # both (ev9a): the full mixture
    assert abs(e2 - ((0.3 / f) * 0.2 + (1 - 0.3 / f) * 0.5)) < 1e-12 and e2 > e
    for form in ("both", "bothq"):                                              # f -> 1: v e_v + (1 - v) e_a in both forms
        e1, _ = E3.eqc3_mix(0.2, 0.5, 0.3, 10 ** 9, 10 ** 9, 2.0, form)
        assert abs(e1 - (0.3 * 0.2 + 0.7 * 0.5)) < 1e-6
    assert E3.eqc3_mix(0.2, 0.5, 0.3, 1, 20, 2.0)[0] == 0.2                    # bets less than the field: e_v


def test_rule_scope():
    acts = [_a("preflop", "v0", "raise", 300, 100, 150), _a("preflop", "me", "call", 200, 200, 450), _a("flop", "v0", "raise", 650, 0, 650)]
    tabs = ([[300, 200, 100]] * 6, [100] * len(T3.EQC3_EV), [900] * len(T3.EQC3_EA))
    st = dict(_state(pot=1300, owed=650, stack=9700), your_cards=["Ah", "Kd"], community_cards=["2c", "7s", "Jd"])
    fold = {"action": "fold"}
    # e_v = .1 < price .33: no call without a record; an opponent who always bets pushes e towards e_a = .9
    new, info = E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 300, {}, tabs=tabs, c=2.0)
    assert new is None and info["mixed"] and info["S"] == 0 and abs(info["e"] - 0.1) < 1e-12
    cnt = {"v0": [[30, 30, 30, 30]] + [[0, 0, 0, 0]] * 5}
    new, info = E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 300, cnt, tabs=tabs, c=2.0)
    assert new == {"action": "call"} and info["e"] > info["price"]
    # stack-risk: inv0 + owed > a quarter of the hand-start stack
    assert E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 2000, cnt, tabs=tabs, c=2.0) == (None, {"risk": True})
    # not a fold, nothing owed, preflop: untouched
    assert E3.eqc3_decide(st, {"action": "call"}, acts, 150, "me", 10000, 300, cnt, tabs=tabs) == (None, None)
    assert E3.eqc3_decide(dict(st, amount_owed=0), fold, acts, 150, "me", 10000, 300, cnt, tabs=tabs) == (None, None)
    assert E3.eqc3_decide(dict(st, street="preflop"), fold, acts, 150, "me", 10000, 300, cnt, tabs=tabs) == (None, None)


def test_tip_calls_only_where_the_frequency_tips_it():
    acts = [_a("preflop", "v0", "raise", 300, 100, 150), _a("preflop", "me", "call", 200, 200, 450), _a("flop", "v0", "raise", 650, 0, 650)]
    st = dict(_state(pot=1300, owed=650, stack=9700), your_cards=["Ah", "Kd"], community_cards=["2c", "7s", "Jd"])
    fold = {"action": "fold"}
    hot = {"v0": [[30, 30, 30, 30]] + [[0, 0, 0, 0]] * 5}
    low = ([[300, 200, 100]] * 6, [100] * len(T3.EQC3_EV), [900] * len(T3.EQC3_EA))     # e_v .1 < price .33
    high = ([[300, 200, 100]] * 6, [500] * len(T3.EQC3_EV), [900] * len(T3.EQC3_EA))    # e_v .5 >= price
    for form in ("veto_tip", "veto_tipq"):
        assert E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 300, hot, tabs=low, c=2.0, form=form)[0] == {"action": "call"}   # tipped
        assert E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 300, {}, tabs=low, c=2.0, form=form)[0] is None                  # no record
        assert E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 300, hot, tabs=high, c=2.0, form=form)[0] is None                # static: fold stands
    assert E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 300, hot, tabs=high, c=2.0, form="both")[0] == {"action": "call"}
    # the mixture of tip is both's, of tipq bothq's
    _, i1 = E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 300, hot, tabs=low, c=2.0, form="veto_tip")
    _, i2 = E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 300, hot, tabs=low, c=2.0, form="both")
    _, i3 = E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 300, hot, tabs=low, c=2.0, form="veto_tipq")
    _, i4 = E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 300, hot, tabs=low, c=2.0, form="bothq")
    assert i1["e"] == i2["e"] and i3["e"] == i4["e"] and i1["e"] != i3["e"]


def test_rebet_scan_and_price2():
    hand = [_a("preflop", "R", "raise", 300, 100, 150), _a("preflop", "me", "call", 200, 200, 450),
            _a("flop", "me", "check", 0, 0, 650), _a("flop", "R", "raise", 400, 0, 650), _a("flop", "me", "call", 400, 400, 1050),
            _a("turn", "me", "check", 0, 0, 1450), _a("turn", "R", "check", 0, 0, 1450),
            _a("river", "me", "raise", 500, 0, 1450), _a("river", "R", "call", 500, 500, 1950)]
    assert E3.eqc3_rebet_hand(hand) == [("R", False)]                       # called on the flop, checked the turn; river bet by me not a chance
    hand2 = hand[:5] + [_a("turn", "me", "check", 0, 0, 1450), _a("turn", "R", "raise", 900, 0, 1450), _a("turn", "me", "fold", 0, 900, 2350)]
    assert E3.eqc3_rebet_hand(hand2) == [("R", True)]                       # the turn bet was not called: no second chance
    assert E3.eqc3_last_aggressor(hand2, "turn", "me") == "R"
    # price2: b = 0 gives the plain price; b = 1 a pot bet now and a pot bet next street: (P + 3P) / (3P + 2 * 3P) = 4/9
    p2, pr = E3.eqc3_price2(500, 500, 100000, 1000, 0.0)
    assert abs(p2 - pr) < 1e-12 and abs(pr - 500 / 1500.0) < 1e-12
    p2, _ = E3.eqc3_price2(500, 500, 100000, 1000, 1.0)
    assert abs(p2 - (500 + 1500) / (1500 + 3000.0)) < 1e-12
    # no stack left behind the call: the second bet cannot come, price2 = price
    p2, pr = E3.eqc3_price2(500, 500, 500, 1000, 1.0)
    assert abs(p2 - pr) < 1e-12


def test_plan_rule():
    acts = [_a("preflop", "v0", "raise", 300, 100, 150), _a("preflop", "me", "call", 200, 200, 450), _a("flop", "v0", "raise", 650, 0, 650)]
    st = dict(_state(pot=1300, owed=650, stack=9700), your_cards=["Ah", "Kd"], community_cards=["2c", "7s", "Jd"])
    fold = {"action": "fold"}
    tabs = ([[300, 200, 100]] * 6, [380] * len(T3.EQC3_EV), [380] * len(T3.EQC3_EA))     # e = .38; price .333; price2 at b = 1: .444
    call = lambda rb, b0: E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 300, {}, tabs=tabs, c=2.0, form="veto_plan", rb_cnt=rb, rebet0=b0)
    assert call({}, 0.0)[0] == {"action": "call"}                                      # nobody re-bets: plain price
    assert call({"v0": [50, 50]}, 0.5)[0] is None                                       # always bets again: two-bet price beats e
    new, info = call({"v0": [50, 50]}, 0.5)
    assert info["b"] > 0.95 and info["price2"] > info["price"]
    river = dict(st, street="river", community_cards=["2c", "7s", "Jd", "4h", "9s"])
    acts_r = acts[:2] + [_a("river", "v0", "raise", 650, 0, 650)]
    n2, i2 = E3.eqc3_decide(river, fold, acts_r, 150, "me", 10000, 300, {}, tabs=tabs, c=2.0, form="veto_plan", rb_cnt={"v0": [50, 50]}, rebet0=0.5)
    assert n2 == {"action": "call"} and i2["price2"] == i2["price"]                   # the river keeps the plain price
    assert E3.eqc3_decide(st, fold, acts, 150, "me", 10000, 2600, {}, tabs=tabs, c=2.0, form="veto_plan") == (None, {"risk": True})


def test_dispatcher_keeps_every_other_value_and_the_flag_check():
    fn = dict(FT._REGISTRY)["eq_cal"]
    assert getattr(fn, "_eqc3", False) and [n for n, _ in FT._REGISTRY].count("eq_cal") == 1
    for v in ("both", "bothq", "veto_tip", "veto_tipq", "veto_plan", "off", "veto", "veto_calls", "sub"):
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


def _build_fresh(flags, **kw):
    """Build in a fresh interpreter: s9/eq_cal2.py and s9/eq_cal3.py each re-bind the eq_cal flag check on import, so the two
    can only be exercised in separate processes. Returns the bundle text, or raises B.BundleError with the message."""
    import subprocess
    code = ("import sys, json; sys.path.insert(0, %r)\nfrom tools import bundle as B\n"
            "try:\n    t, _ = B.build(live_model=True, tracker=True, flags=%r, **%r); print(json.dumps({'text': t}))\n"
            "except B.BundleError as e:\n    print(json.dumps({'err': str(e)}))\n") % (str(S2), flags, kw)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout
    d = json.loads(out.strip().splitlines()[-1])
    if "err" in d:
        raise B.BundleError(d["err"])
    return d["text"]


def test_bundler(tmp):
    text, _ = B.build(live_model=True, tracker=True, flags=dict(EV8D_FLAGS))
    assert " s9/eq_cal3.py --" not in text
    if FROZEN_EV8D.exists() and RECORDS.exists():
        assert _frozen_hash_ok(FROZEN_EV8D)                            # the frozen file is the one in frozen.sha256
        n, d = _identity_vs_frozen(text, FROZEN_EV8D, tmp, "ev8d_rebuilt")
        assert n >= 10_000 and d == 0                                  # today's source, ev8d's flags: same replies as the frozen ev8d
    text2 = _build_fresh(dict(EV8D_FLAGS, eq_cal="both"))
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


def _frozen_hash_ok(path):
    import hashlib
    rel = "results/experiments/ev3/frozen/%s/bot.py" % Path(path).parent.name
    for line in (S2 / "results/experiments/ev3/frozen/frozen.sha256").read_text().splitlines():
        h, _, name = line.partition("  ")
        if name.strip() == rel:
            return hashlib.sha256(Path(path).read_bytes()).hexdigest() == h
    return False


def _identity_vs_frozen(text, frozen, tmp, tag):
    """Today's source with the build's flags, replayed on the stored corpus: 0 differing replies against the frozen build."""
    b = tmp / tag / "bot.py"
    b.parent.mkdir(exist_ok=True)
    b.write_text(text, encoding="utf-8")
    by, mids = _records()
    jobs = [(m, by[m], x) for m in mids for x in (frozen, b)]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = list(ex.map(_replay, jobs))
    n = d = 0
    for i in range(0, len(res), 2):
        (_, a), (_, c) = res[i:i + 2]
        assert len(a) == len(c)
        for x, y in zip(a, c):
            n += 1
            d += x != y
    return n, d


def test_switch_off_answers_like_the_frozen_ev8d(tmp):
    """Identity: a both build whose equity tables are all zeros never calls, so it must answer exactly like ev8d (veto_calls)."""
    if not RECORDS.exists() or not FROZEN_EV8D.exists():
        pytest.skip("records or frozen ev8d missing")
    off = tmp / "eqc3_zero_tables"
    off.mkdir(exist_ok=True)
    text, _ = B.build(live_model=True, tracker=True, flags=dict(EV8D_FLAGS, eq_cal="both"))
    for name, n in (("EQC3_EV", len(T3.EQC3_EV)), ("EQC3_EA", len(T3.EQC3_EA))):
        start = text.index(name + " = (")
        end = text.index(")\n", start) + 2
        text = text[:start] + name + " = %r\n" % ((0,) * n,) + text[end:]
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
    REPORT["both_corpus_counters_3_matches"] = {k: v for k, v in tot.items() if not k.startswith("eqc.cell") and not k.endswith("_milli")}
    assert tot.get("eqc3.hands", 0) > 0 and tot.get("eqc3.cand", 0) > 0
    assert "eq_cal.error" not in tot and "eqc3.ingest_error" not in tot


def test_rebuilt_both_answers_like_the_frozen_ev9a(tmp):
    """eq_cal3.py gained the bothq form after ev9a was frozen; `both` must still answer exactly as the frozen ev9a."""
    F9 = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev9a" / "bot.py"
    if not RECORDS.exists() or not F9.exists():
        pytest.skip("records or frozen ev9a missing")
    b = _write(tmp / "both_now", live_model=True, tracker=True, flags=dict(EV8D_FLAGS, eq_cal="both"))
    by, mids = _records()
    jobs = [(m, by[m], x) for m in mids for x in (F9, b)]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = list(ex.map(_replay, jobs))
    n = d = 0
    for i in range(0, len(res), 2):
        (_, a), (_, c) = res[i:i + 2]
        for x, y in zip(a, c):
            n += 1
            d += x != y
    REPORT["both_rebuilt_vs_frozen_ev9a"] = {"requests": n, "differing": d}
    assert n >= 10_000 and d == 0


FROZEN_EV8B = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev8b" / "bot.py"


def test_tip_builds_with_no_tipping_answer_like_ev8b(tmp):
    """Switch-off for veto_tip and veto_tipq: with e_a = e_v = 0 nothing is ever tipped, so the build answers exactly like frozen ev8b (eq_cal=veto)."""
    if not RECORDS.exists() or not FROZEN_EV8B.exists():
        pytest.skip("records or frozen ev8b missing")
    by, mids = _records()
    for form in ("veto_tip", "veto_tipq", "veto_plan"):
        text, _ = B.build(live_model=True, tracker=True, flags=dict(EV8D_FLAGS, eq_cal=form))
        for name, n in (("EQC3_EV", len(T3.EQC3_EV)), ("EQC3_EA", len(T3.EQC3_EA))):
            start = text.index(name + " = (")
            end = text.index(")\n", start) + 2
            text = text[:start] + name + " = %r\n" % ((0,) * n,) + text[end:]
        d = tmp / ("zero_" + form)
        d.mkdir(exist_ok=True)
        (d / "bot.py").write_text(text, encoding="utf-8")
        jobs = [(m, by[m], x) for m in mids for x in (FROZEN_EV8B, d / "bot.py")]
        with ProcessPoolExecutor(max_workers=2) as ex:
            res = list(ex.map(_replay, jobs))
        n = dd = 0
        for i in range(0, len(res), 2):
            (_, a), (_, c) = res[i:i + 2]
            for x, y in zip(a, c):
                n += 1
                dd += x != y
        REPORT[form + "_zero_table_vs_frozen_ev8b"] = {"requests": n, "differing": dd}
        assert n >= 10_000 and dd == 0
