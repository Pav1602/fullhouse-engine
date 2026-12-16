"""eq_cal (s9/eq_cal.py): made-hand classes, cells, the rule on hand-made requests, the bundler, the sub re-run hook, and flag-off
equality with the frozen ev6 on the recorded request corpus (Q1 of docs/season2/notes/eq-cal-v1.md).

  .venv/bin/python -m pytest tests/test_eq_cal.py -q -p no:warnings      # a few minutes (the equality replay uses 2 processes)

Every bundle a test needs is built into a pytest temporary directory.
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

RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"
FROZEN_EV6 = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev6" / "bot.py"
EV6_FLAGS = {"ev_hold": "v2", "ev_reraise": "v12", "ev_rr4": "min:ind", "ev_rr4_sq": "on", "ev_steal": "on", "guard_can_raise": "on", "stack_from_game": "on"}
BUILD = None
REPORT = {}


@pytest.fixture(scope="session", autouse=True)
def builds(tmp_path_factory):
    global BUILD
    BUILD = tmp_path_factory.mktemp("eq_cal_bundles")
    yield
    print("\nEQ-CAL REPORT", json.dumps(REPORT, indent=1, sort_keys=True, default=str))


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


# ------------------------------------------------------------------------------------------------ classes and cells
@pytest.mark.parametrize("hole,board,cls", [
    (["2c", "7d"], ["Ks", "Qh", "9c"], 0),            # nothing
    (["Ah", "5h"], ["Kh", "9h", "2c"], 1),            # flush draw
    (["8c", "7d"], ["6s", "5h", "Kc"], 1),            # open-ended straight draw
    (["8c", "7d"], ["6s", "5h", "Kc", "2d", "3s"], 0),   # a draw on the river is nothing
    (["9c", "2d"], ["Ks", "9h", "4c"], 2),            # second pair
    (["5c", "5d"], ["Ks", "9h", "4c"], 2),            # pocket pair under the top card
    (["Kc", "4d"], ["Ks", "9h", "2c"], 3),            # top pair, weak kicker
    (["Kc", "Jd"], ["Ks", "9h", "2c"], 4),            # top pair, good kicker
    (["Ac", "Ad"], ["Ks", "9h", "2c"], 5),            # overpair
    (["Kc", "9d"], ["Ks", "9h", "2c"], 6),            # two pair
    (["Kc", "Jd"], ["Ks", "9h", "9c"], 4),            # top pair on a paired board: the board pair is nobody's
    (["9d", "Jd"], ["Ks", "9h", "9c"], 7),            # trips
    (["2d", "2s"], ["Ks", "9h", "2c"], 7),            # set
    (["Td", "Js"], ["Qs", "9h", "8c"], 8),            # straight
    (["Ad", "2s"], ["3s", "4h", "5c"], 8),            # wheel
    (["Ah", "2h"], ["Kh", "9h", "4h"], 8),            # flush
    (["Kd", "9s"], ["Ks", "9h", "9c"], 9),            # full house
    (["2d", "3s"], ["Ks", "Kh", "Kc", "Kd", "Qs"], 0),   # quads on the board, nothing of ours in it
])
def test_made_hand_class(hole, board, cls):
    assert E.eqc_class(hole, board) == cls


def test_cell_index_is_row_major_and_in_range():
    seen = set()
    for st in E.EQC_STREETS:
        for band in range(E.EQC_NFACE):
            for agg in range(6):
                for m in (False, True):
                    for rr in (False, True):
                        i = E.eqc_cell(st, ["Kc", "Jd"], ["Ks", "9h", "2c", "3d", "4h"][:3 + E.EQC_STREETS.index(st)], band, agg, m, rr)
                        assert 0 <= i < E.EQC_NCELL
                        seen.add(i)
    assert len(seen) == 3 * E.EQC_NFACE * E.EQC_NAGG * 4
    assert E.eqc_band(0.39) == 0 and E.eqc_band(0.4) == 1 and E.eqc_band(1.29) == 2 and E.eqc_band(5) == 3


def test_table_shape_and_size():
    from s9 import eq_cal_tables as T
    assert len(T.EQC_FACE) == len(T.EQC_BET) == E.EQC_NCELL
    assert all(0 <= v <= 1000 for v in T.EQC_FACE + T.EQC_BET)
    assert (S2 / "s9" / "eq_cal_tables.py").stat().st_size < 1_000_000


def test_history_counts_preflop_raises_and_opponent_aggression_after_the_flop():
    acts = [{"street": "preflop", "bot_id": "A", "action": "raise", "put_in": 250, "to_call": 100},
            {"street": "preflop", "bot_id": "me", "action": "raise", "put_in": 800, "to_call": 250},
            {"street": "preflop", "bot_id": "A", "action": "call", "put_in": 550, "to_call": 550},
            {"street": "flop", "bot_id": "me", "action": "raise", "put_in": 600, "to_call": 0},
            {"street": "flop", "bot_id": "A", "action": "all_in", "put_in": 3000, "to_call": 600},
            {"street": "turn", "bot_id": "A", "action": "all_in", "put_in": 100, "to_call": 300}]     # an all-in under the amount owed is a call
    assert E.eqc_history(acts, "me") == (2, 1)


# ------------------------------------------------------------------------------------------------ the rule on hand-made requests
def _state(street="river", pot=2000, owed=1000, my_bet=0, cur=1000, stack=6000, hole=("Kc", "4d"), board=("Ks", "9h", "2c", "7d", "3s"), n_opp=1, opp_stack=5000):
    players = [{"seat": 0, "bot_id": "me", "stack": stack, "bet_this_street": my_bet, "is_folded": False, "is_all_in": False}]
    for i in range(n_opp):
        players.append({"seat": i + 1, "bot_id": "o%d" % i, "stack": opp_stack, "bet_this_street": cur if i == 0 else 0, "is_folded": False, "is_all_in": False})
    return {"street": street, "pot": pot, "amount_owed": owed, "your_bet_this_street": my_bet, "current_bet": cur, "your_stack": stack,
            "your_cards": list(hole), "community_cards": list(board), "seat_to_act": 0, "players": players, "min_raise_to": 2 * cur if cur else 100,
            "hand_id": "t_h0001", "action_log": []}


def _flat(v):
    return tuple([int(v * 1000)] * E.EQC_NCELL)


def test_veto_call_keeps_or_folds_by_the_price():
    st = _state()                                         # price 1000 / 3000 = 0.333; S0 = 8000, inv0 = 2000: 3000 > 2000 = a quarter
    new, info = E.eqc_decide(st, {"action": "call"}, "veto", [], 8000, 2000, face_tab=_flat(0.30), bet_tab=_flat(0.9))
    assert new == {"action": "fold"} and info["kind"] == "call" and abs(info["price"] - 1 / 3) < 1e-9
    new, info = E.eqc_decide(st, {"action": "call"}, "veto", [], 8000, 2000, face_tab=_flat(0.34), bet_tab=_flat(0.9))
    assert new is None and info["final"] == "call"


def test_no_trigger_under_a_quarter_except_heads_up_river_over_half_pot():
    st = _state(pot=1300, owed=300, cur=300)              # 300 / 1000 = 0.3 pot: not over half
    new, info = E.eqc_decide(st, {"action": "call"}, "veto", [], 10000, 0, face_tab=_flat(0.0), bet_tab=_flat(0.0))
    assert info is None
    st = _state(pot=1600, owed=600, cur=600)              # 0.6 pot on the river heads-up: triggers below a quarter
    new, info = E.eqc_decide(st, {"action": "call"}, "veto", [], 10000, 0, face_tab=_flat(0.2), bet_tab=_flat(0.0))
    assert info["kind"] == "rivhu" and new == {"action": "fold"}
    st = _state(street="turn", board=("Ks", "9h", "2c", "7d"), pot=1600, owed=600, cur=600)
    assert E.eqc_decide(st, {"action": "call"}, "veto", [], 10000, 0, face_tab=_flat(0.2), bet_tab=_flat(0.0))[1] is None


def test_veto_raise_falls_back_to_call_or_fold():
    st = _state(street="turn", board=("Ks", "9h", "2c", "7d"))
    base = {"action": "raise", "amount": 3000}
    new, info = E.eqc_decide(st, base, "veto", [], 8000, 2000, face_tab=_flat(0.40), bet_tab=_flat(0.30))
    assert info["kind"] == "raise" and new == {"action": "call"}
    new, _ = E.eqc_decide(st, base, "veto", [], 8000, 2000, face_tab=_flat(0.20), bet_tab=_flat(0.30))
    assert new == {"action": "fold"}
    new, _ = E.eqc_decide(st, base, "veto", [], 8000, 2000, face_tab=_flat(0.20), bet_tab=_flat(0.60))
    assert new is None


def test_veto_own_bet_is_cut_to_a_quarter_or_checked():
    st = _state(street="flop", board=("Ks", "9h", "2c"), pot=1200, owed=0, cur=0, stack=9400)     # S0 10000, inv0 600: quarter leaves 1900 to add
    base = {"action": "raise", "amount": 2400}
    new, info = E.eqc_decide(st, base, "veto", [], 10000, 600, face_tab=_flat(0.5), bet_tab=_flat(0.45))
    assert info["kind"] == "bet" and new == {"action": "raise", "amount": 1900}
    new, _ = E.eqc_decide(st, base, "veto", [], 10000, 600, face_tab=_flat(0.5), bet_tab=_flat(0.55))
    assert new is None
    st = _state(street="flop", board=("Ks", "9h", "2c"), pot=6000, owed=0, cur=0, stack=7000)     # inv0 3000 -> quarter leaves -500: check
    new, _ = E.eqc_decide(st, {"action": "raise", "amount": 3000}, "veto", [], 10000, 3000, face_tab=_flat(0.5), bet_tab=_flat(0.45))
    assert new == {"action": "check"}


def test_veto_calls_changes_calls_only():
    st = _state()
    new, info = E.eqc_decide(st, {"action": "call"}, "veto_calls", [], 8000, 2000, face_tab=_flat(0.30), bet_tab=_flat(0.0))
    assert new == {"action": "fold"}
    st = _state(street="turn", board=("Ks", "9h", "2c", "7d"))
    new, info = E.eqc_decide(st, {"action": "raise", "amount": 3000}, "veto_calls", [], 8000, 2000, face_tab=_flat(0.0), bet_tab=_flat(0.0))
    assert new is None and info["kind"] == "raise" and info["final"] == "raise"
    st = _state(street="flop", board=("Ks", "9h", "2c"), pot=1200, owed=0, cur=0, stack=9400)
    new, info = E.eqc_decide(st, {"action": "raise", "amount": 2400}, "veto_calls", [], 10000, 600, face_tab=_flat(0.5), bet_tab=_flat(0.0))
    assert new is None and info["kind"] == "bet"


def test_sub_passes_the_calibrated_value_to_the_rerun():
    seen = []

    def rerun(state, e):
        seen.append(e)
        return {"action": "fold"}
    st = _state()
    new, info = E.eqc_decide(st, {"action": "call"}, "sub", [], 8000, 2000, face_tab=_flat(0.25), bet_tab=_flat(0.9), rerun=rerun)
    assert seen == [0.25] and new == {"action": "fold"} and info["final"] == "fold"


def test_rerun_hook_changes_only_the_equity():
    from s9 import legacy_base as LB
    from s9.rng import rng_begin_decision
    st = _state(street="turn", board=("Ks", "9h", "2c", "7d"))
    st.update({"can_check": False, "players": [dict(p, state="active") for p in st["players"]]})
    rng_begin_decision(st)
    base = LB.decide_postflop(st, LB.get_position_label(st), LB.CONFIG, LB.get_hand_rng(st))
    own = LB.LAST_EQ[3]
    again = LB.rerun_postflop_with_eq(st, own)
    assert again == base and LB.LAST_EQ[3] == own and LB._EQ_SUB[0] is None
    assert LB.rerun_postflop_with_eq(st, 0.0) == {"action": "fold"}
    assert LB.rerun_postflop_with_eq(st, 0.99).get("action") in ("raise", "call")


# ------------------------------------------------------------------------------------------------ bundler
def test_bundler_needs_live_model_and_a_good_value():
    with pytest.raises(B.BundleError):
        B.build(flags=dict(EV6_FLAGS, eq_cal="veto"))
    with pytest.raises(B.BundleError):
        B.build(live_model=True, flags=dict(EV6_FLAGS, eq_cal="maybe"))
    text, _ = B.build(live_model=True, flags=dict(EV6_FLAGS, eq_cal="veto"))
    assert " s9/eq_cal.py --" in text and " s9/eq_cal_tables.py --" in text
    text, _ = B.build(live_model=True, flags=dict(EV6_FLAGS))
    assert " s9/eq_cal.py --" not in text


# ------------------------------------------------------------------------------------------------ Q1: flag-off equality on the corpus
def _replay(args):
    mid, states, bundle = args
    m = _load(bundle, "r_" + mid + "_" + Path(bundle).parent.name)
    assert m.decide({"type": "warmup"}) == {"ok": True}
    return mid, [m.decide(copy.deepcopy(s)) for s in states]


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


def test_flag_off_answers_exactly_like_the_frozen_ev6():
    """Q1. ev6's flags rebuilt from today's sources, and the same plus eq_cal=off: 0 differing replies against the frozen ev6 on the
    recorded corpus (10,405 requests); each bundle is fed the whole stream of one match in order."""
    if not RECORDS.exists() or not FROZEN_EV6.exists():
        pytest.skip("records or frozen ev6 missing")
    fresh = _write(BUILD / "ev6_fresh", live_model=True, tracker=True, flags=dict(EV6_FLAGS))
    off = _write(BUILD / "ev6_eqc_off", live_model=True, tracker=True, flags=dict(EV6_FLAGS, eq_cal="off"))
    by, mids = _records()
    bundles = [FROZEN_EV6, fresh, off]
    jobs = [(m, by[m], b) for m in mids for b in bundles]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = list(ex.map(_replay, jobs))
    cmp = d_fresh = d_off = 0
    for i in range(0, len(res), 3):
        (_, a), (_, b), (_, c) = res[i:i + 3]
        assert len(a) == len(b) == len(c)
        for x, y, z in zip(a, b, c):
            cmp += 1
            d_fresh += x != y
            d_off += x != z
    REPORT["flag_off_equality"] = {"requests": cmp, "differing_fresh_ev6_flags_vs_frozen": d_fresh, "differing_with_eq_cal_off_vs_frozen": d_off}
    assert cmp >= 10_000 and d_fresh == 0 and d_off == 0


def test_flag_on_fires_on_the_corpus():
    """Counters smoke: the debug veto and sub builds trigger on the corpus and every trigger carries its numbers."""
    if not RECORDS.exists():
        pytest.skip("records missing")
    by, mids = _records()
    for val in ("veto", "sub"):
        d = _write(BUILD / ("eqc_%s_dbg" % val), live_model=True, tracker=True, debug=True, flags=dict(EV6_FLAGS, eq_cal=val))
        tot = {}
        for mid in mids[:3]:
            m = _load(d, "dbg_%s_%s" % (val, mid))
            m.decide({"type": "warmup"})
            for s in by[mid]:
                r = m.decide(copy.deepcopy(s))
                for k, v in (r.get("_dbg") or {}).items():
                    if k.startswith("eqc.") or k.startswith("eq_cal"):
                        tot[k] = tot.get(k, 0) + v
        REPORT["corpus_counters_3_matches_" + val] = {k: v for k, v in tot.items() if not k.startswith("eqc.cell")}
        assert tot.get("eqc.trig", 0) > 0 and "eq_cal.error" not in tot
        assert tot["eqc.trig"] == sum(v for k, v in tot.items() if k.startswith("eqc.final."))
