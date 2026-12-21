"""eq_cal=veto2 (s9/eq_cal2.py): bettor frequency counting and bands, the dispatcher that leaves every other eq_cal value alone, the
bundler, and two corpus checks: a veto2 build whose banded table equals the pooled table answers exactly like the frozen ev6q_veto, and
the real veto2 debug build counts hands and bands on the corpus.

  .venv/bin/python -m pytest tests/test_eq_cal2.py -q -p no:warnings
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
from s9 import eq_cal as E                          # noqa: E402
from s9 import eq_cal2 as E2                        # noqa: E402
from s9 import features as FT                       # noqa: E402
from s9 import eq_cal_tables as ET                  # noqa: E402
from s9 import eq_cal2_tables as ET2                # noqa: E402

RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"
FROZEN_VETO = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev6q_veto" / "bot.py"
EV6_FLAGS = {"ev_hold": "v2", "ev_reraise": "v12", "ev_rr4": "min:ind", "ev_rr4_sq": "on", "ev_steal": "on", "guard_can_raise": "on", "stack_from_game": "on"}
REPORT = {}


@pytest.fixture(scope="module")
def tmp(tmp_path_factory):
    d = tmp_path_factory.mktemp("eq_cal2")
    yield d
    print("\nEQ-CAL2 REPORT", json.dumps(REPORT, indent=1, sort_keys=True, default=str))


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


def _a(street, bot, action, put_in=0, to_call=0):
    return {"street": street, "bot_id": bot, "action": action, "put_in": put_in, "to_call": to_call}


# ------------------------------------------------------------------------------------------------ pieces
def test_bands_and_cold_start():
    assert E2.eqc2_band(None, None) is None
    assert E2.eqc2_band(9, 0.9) is None                  # fewer than 10 actions: pooled (veto)
    assert E2.eqc2_band(10, 0.29) == 0 and E2.eqc2_band(10, 0.30) == 1 and E2.eqc2_band(10, 0.49) == 1 and E2.eqc2_band(10, 0.50) == 2
    assert tuple(ET2.EQC2_CUTS) == (0.30, 0.50) and ET2.EQC2_MIN_N == 10


def test_count_hand_post_flop_only_and_aggression_rule():
    cnt = {}
    E2.eqc2_count_hand([_a("preflop", "x", "raise", 300, 100), _a("flop", "x", "raise", 400, 0), _a("flop", "y", "call", 400, 400),
                        _a("turn", "x", "check"), _a("turn", "y", "all_in", 500, 0), _a("river", "x", "all_in", 200, 300),
                        _a("river", "y", "fold")], cnt)
    assert cnt == {"x": [3, 1], "y": [3, 1]}              # x: raise counted, check and a short all-in call not; y: all-in bet counted


def test_bettor_is_the_last_opponent_to_bet_or_raise_on_the_street():
    acts = [_a("flop", "x", "raise", 400, 0), _a("turn", "x", "raise", 300, 0), _a("turn", "me", "raise", 900, 300),
            _a("turn", "y", "raise", 2000, 900), _a("turn", "x", "call", 1100, 1100)]
    assert E2.eqc2_bettor(acts, "turn", "me") == "y"
    assert E2.eqc2_bettor(acts, "flop", "me") == "x"
    assert E2.eqc2_bettor(acts, "river", "me") is None


def test_tables():
    assert len(ET2.EQC2_FACE) == 3 * E.EQC_NCELL and all(0 <= v <= 1000 for v in ET2.EQC2_FACE)
    assert E2.eqc2_face_table(None) is ET.EQC_FACE
    for b in range(3):
        assert len(E2.eqc2_face_table(b)) == E.EQC_NCELL
    assert sum(ET2.EQC2_FACE[2 * E.EQC_NCELL:]) > sum(ET.EQC_FACE)     # the top band reads a bet as weaker (higher equity) on average


def test_dispatcher_keeps_every_other_value_and_the_flag_check():
    fn = dict(FT._REGISTRY)["eq_cal"]
    assert getattr(fn, "_eqc2", False)
    assert [n for n, _ in FT._REGISTRY].count("eq_cal") == 1
    FT.validate_flag("eq_cal", "veto2")
    for v in ("off", "veto", "veto_calls", "sub"):
        FT.validate_flag("eq_cal", v)
    with pytest.raises(ValueError):
        FT.validate_flag("eq_cal", "veto3")
    calls = []
    orig = fn.__defaults__[0]
    fn.__defaults__ = (lambda *a: calls.append(a[3]),)
    try:
        fn({}, None, {}, "veto")
        fn({}, None, {}, "off")
    finally:
        fn.__defaults__ = (orig,)
    assert calls == ["veto", "off"]


# ------------------------------------------------------------------------------------------------ bundler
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


def test_bundler_includes_eq_cal2_only_for_veto2(tmp):
    text, _ = B.build(live_model=True, tracker=True, flags=dict(EV6_FLAGS, eq_cal="veto"))
    assert " s9/eq_cal2.py --" not in text and " s9/eq_cal2_tables.py --" not in text
    if FROZEN_VETO.exists() and RECORDS.exists():
        assert _frozen_hash_ok(FROZEN_VETO)                             # the frozen file is the one in frozen.sha256
        n, d = _identity_vs_frozen(text, FROZEN_VETO, tmp, "veto_rebuilt")
        assert n >= 10_000 and d == 0                                   # today's source, the veto flags: same replies as the frozen build
    text2 = _build_fresh(dict(EV6_FLAGS, eq_cal="veto2"))
    assert " s9/eq_cal2.py --" in text2 and " s9/eq_cal2_tables.py --" in text2
    with pytest.raises(B.BundleError):
        B.build(live_model=True, tracker=True, flags=dict(EV6_FLAGS, eq_cal="veto"), eqcal2_table=str(S2 / "s9" / "eq_cal2_tables.py"))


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
    m = _load(bundle, "r2_" + mid + "_" + Path(bundle).parent.name)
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


def test_veto2_with_a_neutral_table_answers_like_the_frozen_veto(tmp):
    """Identity: with every band equal to the pooled FACE table veto2 is veto, so 0 differing replies against the frozen ev6q_veto."""
    if not RECORDS.exists() or not FROZEN_VETO.exists():
        pytest.skip("records or frozen ev6q_veto missing")
    neutral = tmp / "eqc2_neutral.py"
    neutral.write_text("EQC2_CUTS = (0.30, 0.50)\nEQC2_MIN_N = 10\nEQC2_FACE = %r\n" % (tuple(ET.EQC_FACE) * 3,))
    b = _write(tmp / "veto2_neutral", live_model=True, tracker=True, flags=dict(EV6_FLAGS, eq_cal="veto2"), eqcal2_table=str(neutral))
    by, mids = _records()
    jobs = [(m, by[m], x) for m in mids for x in (FROZEN_VETO, b)]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = list(ex.map(_replay, jobs))
    n = d = 0
    for i in range(0, len(res), 2):
        (_, a), (_, c) = res[i:i + 2]
        assert len(a) == len(c)
        for x, y in zip(a, c):
            n += 1
            d += x != y
    REPORT["veto2_neutral_vs_frozen_veto"] = {"requests": n, "differing": d}
    assert n >= 10_000 and d == 0


def test_veto2_debug_counts_hands_and_bands_on_the_corpus(tmp):
    if not RECORDS.exists():
        pytest.skip("records missing")
    by, mids = _records()
    b = _write(tmp / "veto2_dbg", live_model=True, tracker=True, debug=True, flags=dict(EV6_FLAGS, eq_cal="veto2"))
    tot = {}
    for mid in mids[:3]:
        m = _load(b, "v2dbg_" + mid)
        m.decide({"type": "warmup"})
        for s in by[mid]:
            r = m.decide(copy.deepcopy(s))
            for k, v in (r.get("_dbg") or {}).items():
                if k.startswith("eqc") or k.startswith("eq_cal"):
                    tot[k] = tot.get(k, 0) + v
    REPORT["veto2_corpus_counters_3_matches"] = {k: v for k, v in tot.items() if not k.startswith("eqc.cell")}
    assert tot.get("eqc2.hands", 0) > 0 and tot.get("eqc.trig", 0) > 0
    assert "eq_cal.error" not in tot and "eqc2.ingest_error" not in tot
    assert tot["eqc.trig"] == sum(v for k, v in tot.items() if k.startswith("eqc.final."))
