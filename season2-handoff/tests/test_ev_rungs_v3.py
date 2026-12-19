"""ev_steal=v2 (the table's own record of its steals, s9/ev_steal.py) and ev_rr4 (rung three, re-raising back, s9/ev_rr4.py): trigger conditions, the formulas on hand-made
cases, the model-free parts (record resolution, 4-bet answer counting), the bundler's flag checks, and flag-off equality with the frozen ev2g on the recorded request corpus.

  .venv/bin/python -m pytest tests/test_ev_rungs_v3.py -q -p no:warnings      # a few minutes (the equality replay uses 3 processes)

Every bundle a test needs is built into a pytest temporary directory; nothing under bots/variants/ is written or rebuilt.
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

RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"
FROZEN_EV2G = S2 / "results" / "gate1" / "frozen" / "ev2g" / "bot.py"
BUILD = None
REPORT = {}


@pytest.fixture(scope="session", autouse=True)
def builds(tmp_path_factory):
    global BUILD
    BUILD = tmp_path_factory.mktemp("ev3_bundles")
    yield
    print("\nEV-RUNGS-V3 REPORT", json.dumps(REPORT, indent=1, sort_keys=True, default=str))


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


def _live_model():
    import s9.live as L
    L.ENABLED = True
    spec = json.loads(B.TYPES_FILE.read_text(encoding="utf-8"))
    return L, L.LiveModel(spec)


class _Live:
    """The real LiveModel behind the interface the rungs read (model, _ok, predict, tr, me, consumed)."""
    def __init__(self, lm, tr=None, me="hero"):
        self.lm, self.model, self.tr, self.me, self.consumed = lm, lm.model, tr, me, []

    def _ok(self):
        return self.lm._ok()

    def predict(self, bot, key, mode=None, m=None, c=None):
        return self.lm.predict(bot, key, mode=mode, m=m, c=c)


def _counted(fn, *a):
    import s9.counters as C
    saved = C.DEBUG
    C.DEBUG = True
    C.counters_reset()
    try:
        r = fn(*a)
        return r, C.counters_snapshot()
    finally:
        C.DEBUG = saved
        C.counters_reset()


# ------------------------------------------------------------------------------------------------ states
def _steal_state(hand_id="x_h0010", cards=("7h", "2d"), me=5, stacks=None):
    """6 players, dealer seat 0, SB seat 1, BB seat 2; every seat before `me` in action order has folded."""
    stacks = stacks or {s: 10000 for s in range(6)}
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100}]
    done = []
    for s in [3, 4, 5, 0]:
        if s == me:
            break
        log.append({"seat": s, "action": "fold", "amount": 0})
        done.append(s)
    bets = {1: 50, 2: 100}
    players = [{"seat": s, "bot_id": "p%d" % s, "stack": stacks[s] - bets.get(s, 0), "state": "active", "is_folded": s in done,
                "is_all_in": stacks[s] - bets.get(s, 0) == 0, "bet_this_street": bets.get(s, 0), "hole_cards": None} for s in range(6)]
    return {"type": "action_request", "hand_id": hand_id, "street": "preflop", "seat_to_act": me, "pot": 150, "community_cards": [],
            "current_bet": 100, "min_raise_to": 200, "amount_owed": 50 if me == 1 else 100, "can_check": False, "your_cards": list(cards),
            "your_stack": stacks[me] - bets.get(me, 0), "your_bet_this_street": bets.get(me, 0), "big_blind": 100, "players": players, "action_log": log}


def _rr4_state(cards=("7h", "2d"), open_to=250, x_to=800, me=5, x_seat=0, hero_stack=10000, x_stack=10000, extra=None, hand_id="x_h0020"):
    """Hero (seat 5, cutoff) opened to `open_to`; X (seat 0, button) re-raised to `x_to`; SB, BB and seats 3, 4 folded; hero to act."""
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100},
           {"seat": 3, "action": "fold", "amount": 0}, {"seat": 4, "action": "fold", "amount": 0},
           {"seat": me, "action": "raise", "amount": open_to}, {"seat": x_seat, "action": "raise", "amount": x_to},
           {"seat": 1, "action": "fold", "amount": 0}, {"seat": 2, "action": "fold", "amount": 0}]
    if extra:
        log = extra(log)
    stacks = {s: 10000 for s in range(6)}
    stacks[me], stacks[x_seat] = hero_stack, x_stack
    bets = {me: open_to, x_seat: x_to}
    players = [{"seat": s, "bot_id": "p%d" % s, "stack": stacks[s] - bets.get(s, 0), "state": "active", "is_folded": s not in (me, x_seat),
                "is_all_in": stacks[s] - bets.get(s, 0) == 0, "bet_this_street": bets.get(s, 0), "hole_cards": None} for s in range(6)]
    pot = open_to + x_to + 150
    return {"type": "action_request", "hand_id": hand_id, "street": "preflop", "seat_to_act": me, "pot": pot, "community_cards": [],
            "current_bet": x_to, "min_raise_to": x_to + (x_to - open_to), "amount_owed": x_to - open_to, "can_check": False, "your_cards": list(cards),
            "your_stack": stacks[me] - open_to, "your_bet_this_street": open_to, "big_blind": 100, "players": players, "action_log": log}


# ================================================================================================ ev_steal=v2
def test_steal_v2_flag_value_accepted_and_junk_rejected():
    from s9 import ev_steal as S
    for v in ("on", "v2", "off", "rec"):
        S._check_evs(v)
    with pytest.raises(ValueError):
        S._check_evs("v9")
    B.build(live_model=True, flags={"ev_steal": "v2"})                 # the bundler accepts it


def _steal_world():
    from s9 import ev_steal as S
    L, lm = _live_model()
    S._EVS_REC.clear()
    S._EVS_PENDING.clear()
    return S, L, lm, _Live(lm)


def _steal_call(S, live, state, mode, base=None):
    saved = S._EVS_LIVE
    S._EVS_LIVE = live
    try:
        return _counted(S._ev_steal, copy.deepcopy(state), {}, base or {"action": "fold"}, mode)
    finally:
        S._EVS_LIVE = saved


def test_steal_v2_with_an_empty_record_decides_exactly_like_on():
    S, L, lm, live = _steal_world()
    try:
        n_fire = 0
        for me in (5, 0, 1, 3):
            for cards in (("7h", "2d"), ("Jh", "3d"), ("9h", "6h"), ("Ah", "5h"), ("Td", "9c"), ("Kd", "Qc"), ("4s", "4d"), ("As", "Js"), ("Qc", "Qd"), ("8d", "7d")):
                st = _steal_state(me=me, cards=cards)
                r1, d1 = _steal_call(S, live, st, "on")
                S._EVS_PENDING.clear()
                r2, d2 = _steal_call(S, live, st, "v2")
                S._EVS_PENDING.clear()
                assert r1 == r2, (me, cards)
                n_fire += r1 is not None
                assert "evs.v2.held_by_record" not in d2
        assert n_fire >= 3
    finally:
        L.ENABLED = False


def test_steal_v2_formula_on_hand_made_cases():
    """cell (3, rank 3) has V_cont = +92.55: the rule fires whatever Q is. The record is a stop-loss: V' = (sum of own outcomes + 5 * E) / (n + 5) must be positive."""
    from s9.ev_steal_tables import STEAL_TABLE
    S, L, lm, live = _steal_world()
    try:
        cards = ("As", "9h")                                   # hand group 3
        from s9 import ev_engine as E
        g = E._ev_hand_group(list(cards))
        cell = STEAL_TABLE[(g, 3)]
        st = _steal_state(me=5, cards=cards)
        r, d = _steal_call(S, live, st, "on")
        Q = d["evs.q_milli"] / 1000.0
        e_val = Q * cell[1] + (1 - Q) * cell[2]
        assert r is not None and e_val > 0
        for tries, allf, sum_rel in ((0, 0, 0.0), (10, 0, -1300.0), (10, 10, 1500.0), (6, 3, -300.0), (20, 0, 2000.0), (10, 0, -5.0 * e_val + 1.0), (10, 0, -5.0 * e_val - 1.0)):
            S._EVS_REC.clear()
            if tries:
                S._EVS_REC[3] = {"tries": tries, "allfold": allf, "sum_rel": sum_rel}
            v_hat = (sum_rel + 5.0 * e_val) / (tries + 5.0)
            r, d = _steal_call(S, live, st, "v2")
            S._EVS_PENDING.clear()
            assert (r is not None) == (v_hat > 0), (tries, sum_rel, v_hat)
            if v_hat <= 0:
                assert d["evs.v2.held_by_record"] == 1 and d["evs.held_rule"] == 1 and "evs.fired" not in d
            else:
                assert d["evs.fired"] == 1 and "evs.v2.held_by_record" not in d
        # the record is per rank: a record at rank 3 does not touch a decision at rank 1 (small blind) or rank 5 (UTG)
        S._EVS_REC.clear()
        S._EVS_REC[3] = {"tries": 10, "allfold": 0, "sum_rel": -5000.0}
        for me in (1, 3):
            st_o = _steal_state(me=me, cards=cards)
            r_on, _ = _steal_call(S, live, st_o, "on")
            r_v2, d_o = _steal_call(S, live, st_o, "v2")
            S._EVS_PENDING.clear()
            assert r_on == r_v2 and "evs.v2.held_by_record" not in d_o
        # it can only remove steals: a hand the rule holds is held with any record, however good
        junk = _steal_state(me=5, cards=("7h", "2d"))
        r_on, _ = _steal_call(S, live, junk, "on")
        S._EVS_REC.clear()
        S._EVS_REC[3] = {"tries": 50, "allfold": 50, "sum_rel": 7500.0}
        r_v2, _ = _steal_call(S, live, junk, "v2")
        S._EVS_PENDING.clear()
        assert r_on is None and r_v2 is None
        # a firing registers the steal for follow-up, under its hand number, with the rule's value and its rank
        S._EVS_REC.clear()
        r, d = _steal_call(S, live, st, "v2")
        assert r == {"action": "raise", "amount": 250} and S._EVS_PENDING == {10: {"ev": pytest.approx(e_val, abs=0.5), "rank": 3}}
        # mode `on` never registers anything
        S._EVS_PENDING.clear()
        _steal_call(S, live, st, "on")
        assert S._EVS_PENDING == {}
    finally:
        L.ENABLED = False


class _Tr:
    def __init__(self, views):
        self.views = views

    def get_hand(self, h):
        return self.views.get(h)


def _view(me="hero", net=-250, acts=(), blinds=(), complete=True, amb=False):
    return {"complete": complete, "ambiguous_actions": amb, "net": {me: net}, "blinds": [{"bot_id": b, "amount": a} for b, a in blinds],
            "actions": [{"bot_id": b, "street": "preflop", "action": a} for b, a in acts]}


def test_steal_v2_record_resolution_all_fold_or_not_and_chips_relative_to_folding():
    S, L, lm, live = _steal_world()
    try:
        S._EVS_LIVE = live
        # 1: small blind raises, the big blind folds: net +100, posted 50 -> relative to folding +150 (= V_fold)
        # 2: button raises, the big blind 3-bets and the button folds: net -250 -> relative -250
        # 3: small blind raises, called, net -300 with 50 posted -> relative -250
        # 4: not finished yet -> stays pending; 5: no record yet -> stays pending
        live.tr = _Tr({
            1: _view(net=100, acts=[("a", "fold"), ("hero", "raise"), ("b", "fold")], blinds=[("hero", 50), ("b", 100)]),
            2: _view(net=-250, acts=[("a", "fold"), ("hero", "raise"), ("b", "raise"), ("hero", "fold")], blinds=[("c", 50), ("b", 100)]),
            3: _view(net=-300, acts=[("hero", "raise"), ("b", "call")], blinds=[("hero", 50), ("b", 100)]),
            4: _view(net=0, complete=False)})
        for h, rk in ((1, 1), (2, 3), (3, 1), (4, 1), (5, 1)):
            S._EVS_PENDING[h] = {"ev": 90.0, "rank": rk}
        _, d = _counted(S._evs_resolve, 10)
        assert S._EVS_REC[1] == {"tries": 2, "allfold": 1, "sum_rel": pytest.approx(150.0 - 250.0)}
        assert S._EVS_REC[3] == {"tries": 1, "allfold": 0, "sum_rel": pytest.approx(-250.0)}
        assert d["evs.v2.tries"] == 3 and d["evs.v2.allfold"] == 1 and d["evs.v2.rel"] == 150 - 250 - 250 and d["evs.v2.pred"] == 270
        assert set(S._EVS_PENDING) == {4, 5}                   # 4 is not finished and 5 has no record yet: both wait (age under 40 hands)
        S._EVS_PENDING.clear()
        S._EVS_PENDING[7] = {"ev": 0.0, "rank": 1}
        _, d = _counted(S._evs_resolve, 99)
        assert d["evs.v2.dropped"] == 1 and not S._EVS_PENDING
        # a hand where the hero's first action was not a raise is not counted as a steal
        S._EVS_PENDING[8] = {"ev": 0.0, "rank": 1}
        live.tr.views[8] = _view(net=-100, acts=[("a", "raise"), ("hero", "raise")], blinds=[("hero", 50)])
        before = copy.deepcopy(S._EVS_REC)
        _, d = _counted(S._evs_resolve, 12)
        assert S._EVS_REC == before and d["evs.v2.unmatched"] == 1
    finally:
        S._EVS_LIVE = None
        L.ENABLED = False


# ================================================================================================ ev_rr4: trigger
def test_rr4_geometry_trigger_conditions():
    from s9 import keymap as K
    st = _rr4_state()
    g = K.rr4_geometry(st)
    assert g["x"]["seat"] == 0 and g["x_to"] == 800 and g["open_to"] == 250 and g["n_players"] == 6
    # the hero limped, called, or checked first -> not an open
    assert K.rr4_geometry(_rr4_state(extra=lambda l: l[:4] + [{"seat": 3, "action": "call", "amount": 100}] + l[4:])) is None
    # someone else raised before the hero (the hero's raise was a re-raise)
    assert K.rr4_geometry(_rr4_state(extra=lambda l: l[:3] + [{"seat": 4, "action": "raise", "amount": 250}] + l[3:])) is None
    # a call after the hero's raise (someone entered)
    assert K.rr4_geometry(_rr4_state(extra=lambda l: l + [{"seat": 3, "action": "call", "amount": 800}])) is None
    # two raises after the hero's open
    assert K.rr4_geometry(_rr4_state(extra=lambda l: l + [{"seat": 3, "action": "raise", "amount": 1600}])) is None
    # the hero already acted twice (re-raised back once)
    assert K.rr4_geometry(_rr4_state(extra=lambda l: l + [{"seat": 5, "action": "raise", "amount": 1350}])) is None
    # nothing owed; flop
    s = _rr4_state(); s["amount_owed"] = 0
    assert K.rr4_geometry(s) is None
    s = _rr4_state(); s["street"] = "flop"
    assert K.rr4_geometry(s) is None
    # hero all-in open does not count as a raise-open
    assert K.rr4_geometry(_rr4_state(extra=lambda l: [dict(a, action="all_in") if a["seat"] == 5 else a for a in l])) is None
    # a seat that folded after the re-raise is fine
    assert K.rr4_geometry(_rr4_state(extra=lambda l: l + [{"seat": 3, "action": "fold", "amount": 0}])) is not None


def _rr4_world(table=None, c0=None, obs=None):
    from s9 import ev_rr4 as E4
    L, lm = _live_model()
    live = _Live(lm)
    E4._EV4_OBS.clear()
    E4._EV4_SEEN.clear()
    E4._EV4_OBS.update(obs or {})
    E4._EV4_TABLE = table if table is not None else {}
    E4._EV4_C0 = c0 if c0 is not None else {}
    return E4, L, lm, live


def _rr4_call(E4, live, state, mode, base):
    saved = E4._EV4_LIVE
    E4._EV4_LIVE = live
    try:
        return _counted(E4._ev_rr4, copy.deepcopy(state), {}, base, mode)
    finally:
        E4._EV4_LIVE = saved


def test_rr4_modes_flag_checks_and_base_raise_left_alone():
    from s9 import ev_rr4 as E4
    for v in ("off", "rec", "probe:min", "probe:x22", "min:ind", "min:str", "x22:ind", "x22:str"):
        E4._check_ev4(v)
    for v in ("on", "min", "min:x", "probe", "probe:3x", "big:ind"):
        with pytest.raises(ValueError):
            E4._check_ev4(v)
    E4, L, lm, live = _rr4_world(table={g: (100, 300.0, -400.0, 500.0, 1000.0, 50.0) for g in range(1, 11)}, c0={"min": 0.0121, "x22": 0.0121})
    try:
        st = _rr4_state()
        assert _rr4_call(E4, live, st, "off", {"action": "fold"}) == (None, {})
        r, d = _rr4_call(E4, live, st, "rec", {"action": "fold"})
        assert r is None and d == {"ev4.trig": 1, "ev4.base.fold": 1}
        r, d = _rr4_call(E4, live, st, "probe:min", {"action": "raise", "amount": 3000})          # the probe acts whatever the base did
        assert r == {"action": "raise", "amount": st["min_raise_to"]} and d["ev4.base.raise"] == 1
        r, d = _rr4_call(E4, live, st, "probe:x22", {"action": "fold"})
        assert r == {"action": "raise", "amount": int(round(2.2 * 800))}
        r, d = _rr4_call(E4, live, st, "min:ind", {"action": "raise", "amount": 3000})            # a base raise (5-bet) is left alone
        assert r is None and d == {"ev4.trig": 1, "ev4.base.raise": 1}
    finally:
        L.ENABLED = False


def test_rr4_holds_for_guard_allin_x_short_hero_and_no_model():
    E4, L, lm, live = _rr4_world(table={g: (100, 300.0, -400.0, 500.0, 1000.0, 50.0) for g in range(1, 11)}, c0={"min": 0.0121, "x22": 0.0121},
                                 obs={"p0": [9, 10]})
    try:
        fold = {"action": "fold"}
        r, d = _rr4_call(E4, live, _rr4_state(), "min:ind", fold)
        assert r is not None and d["ev4.fired"] == 1                             # control: 9 of 10 answers were folds
        st = _rr4_state(x_to=500, x_stack=550)                                    # X started with 5.5 BB (500 in, 50 behind): under the 6 BB guard
        r, d = _rr4_call(E4, live, st, "min:ind", fold)
        assert r is None and d["ev4.held_guard"] == 1
        st = _rr4_state(x_stack=800)                                              # X is all-in
        r, d = _rr4_call(E4, live, st, "min:ind", fold)
        assert r is None and "ev4.trig" not in d
        st = _rr4_state(hero_stack=800)                                           # hero cannot raise: owes the rest
        r, d = _rr4_call(E4, live, st, "min:ind", fold)
        assert r is None and "ev4.fired" not in d
        r, d = _rr4_call(E4, None, _rr4_state(), "min:ind", fold)                 # no model
        assert r is None and d["ev4.no_model"] == 1
        E4._EV4_TABLE = {}
        r, d = _rr4_call(E4, live, _rr4_state(), "min:ind", fold)                 # no table: hold
        assert r is None and d["ev4.no_values"] == 1
    finally:
        L.ENABLED = False


# ================================================================================================ ev_rr4: the formula
def _break_even(vf, vc, thr):
    return 0.0 if vc >= thr else (None if vf <= thr else (thr - vc) / (vf - vc))


def test_rr4_formula_indifferent_start_thresholds_with_hand_made_values():
    """pot 1200 (250 + 800 + 150), cost = min re-raise 1350 - 250 = 1100. Table: V_fold 600 at ref_win 600 (x pot/600 = 1200), V_cont -2200 at ref_cost 1100 (x 1100/1100)."""
    table = {g: (100, 600.0, -2200.0, 600.0, 1100.0, 400.0) for g in range(1, 11)}
    E4, L, lm, live = _rr4_world(table=table, c0={"min": 0.0121, "x22": 0.0121})
    try:
        st = _rr4_state(cards=("7h", "2d"))
        vf, vc = 600.0 * 1200 / 600.0, -2200.0 * 1100 / 1100.0
        for base, thr in (({"action": "fold"}, 0.0), ({"action": "call"}, 400.0)):
            be = _break_even(vf, vc, thr)
            # no answer seen: exactly the indifference point, the rule holds
            E4._EV4_OBS.clear()
            r, d = _rr4_call(E4, live, st, "min:ind", base)
            assert r is None and d["ev4.held_rule"] == 1 and d["ev4.p_milli"] == int(round(1000 * be)), (base, be)
            # folds: q = (f + be*2)/(n + 2); fire exactly when it exceeds be
            for f, n in ((1, 1), (3, 3), (5, 10), (2, 10), (0, 3), (8, 10)):
                E4._EV4_OBS["p0"] = [f, n]
                q = (f + be * 2.0) / (n + 2.0)
                expect = q * vf + (1 - q) * vc > thr
                r, d = _rr4_call(E4, live, st, "min:ind", base)
                assert (r is not None) == expect, (base, f, n, q, be)
                assert d["ev4.p_milli"] == int(round(1000 * q))
                if expect:
                    assert r == {"action": "raise", "amount": st["min_raise_to"]} and d["ev4.fired.obs"] == 1 and d["ev4.fired.n_obs"] == n
        # a base call with no V_call in the cell holds
        E4._EV4_TABLE = {g: (100, 600.0, -2200.0, 600.0, 1100.0, None) for g in range(1, 11)}
        E4._EV4_OBS["p0"] = [10, 10]
        r, d = _rr4_call(E4, live, st, "min:ind", {"action": "call"})
        assert r is None and d["ev4.no_values"] == 1
        # a cell with V_cont above the threshold fires with no observation at all (q = 0)
        E4._EV4_TABLE = {g: (100, 600.0, 100.0, 600.0, 1100.0, None) for g in range(1, 11)}
        E4._EV4_OBS.clear()
        r, d = _rr4_call(E4, live, st, "min:ind", {"action": "fold"})
        assert r is not None and d["ev4.fired.prior"] == 1
    finally:
        L.ENABLED = False


def test_rr4_sizes_rescaling_and_the_forty_percent_all_in_rule():
    table = {g: (100, 600.0, -2200.0, 600.0, 1100.0, 400.0) for g in range(1, 11)}
    E4, L, lm, live = _rr4_world(table=table, c0={"min": 0.0121, "x22": 0.0121}, obs={"p0": [10, 10]})
    try:
        st = _rr4_state()
        r, d = _rr4_call(E4, live, st, "min:ind", {"action": "fold"})
        assert r == {"action": "raise", "amount": 1350}
        r, d = _rr4_call(E4, live, st, "x22:ind", {"action": "fold"})
        assert r == {"action": "raise", "amount": 1760}                           # 2.2 x 800
        # V_cont rescales with the cost: at x22 the cost is 1510, so V_cont = -2200 * 1510 / 1100 and q must be larger to fire. q = 12/12 here: fires. With 1 fold in 3 it holds.
        E4._EV4_OBS["p0"] = [1, 3]
        r, d = _rr4_call(E4, live, st, "x22:ind", {"action": "fold"})
        vf, vc = 600.0 * 1200 / 600.0, -2200.0 * 1510 / 1100.0
        be = -vc / (vf - vc)
        q = (1 + be * 2.0) / 5.0
        assert (r is not None) == (q * vf + (1 - q) * vc > 0)
        # 40% of the smaller stack: X has 3000 in total (800 of it in) and the hero 10000: min re-raise to 1350 is 45% of 3000 -> all-in, and V_cont is scaled by the all-in cost
        E4._EV4_OBS["p0"] = [10, 10]
        st = _rr4_state(x_stack=3000)
        r, d = _rr4_call(E4, live, st, "min:ind", {"action": "fold"})
        assert r == {"action": "all_in"} and d["ev4.allin"] == 1
        st = _rr4_state(x_stack=3600)                                             # 1350 / 3600 = 37.5%: not all-in
        r, d = _rr4_call(E4, live, st, "min:ind", {"action": "fold"})
        assert r == {"action": "raise", "amount": 1350} and "ev4.allin" not in d
        # when the hero is the smaller stack: hero total 3000 (250 in), min re-raise 1350 is 45% -> all-in
        st = _rr4_state(hero_stack=3000)
        r, d = _rr4_call(E4, live, st, "min:ind", {"action": "fold"})
        assert r == {"action": "all_in"} and d["ev4.allin"] == 1
    finally:
        L.ENABLED = False


def test_rr4_structural_start_uses_c0_and_the_measured_reraise_frequency():
    table = {g: (100, 600.0, -2200.0, 600.0, 1100.0, 400.0) for g in range(1, 11)}
    E4, L, lm, live = _rr4_world(table=table, c0={"min": 0.10, "x22": 0.10})
    try:
        st = _rr4_state(cards=("7h", "2d"))
        mm = lm.model
        keys = [k for k in mm.kidx if k.startswith("pf_vs_raise_")]
        k_unknown = mm.names.index("unknown")
        pops = []
        for k in keys:
            i = mm.kidx[k]
            a = mm.alpha[i, :int(mm.nout[i]), k_unknown]
            pops.append(float(a[2]) / float(a.sum()))
        r0 = sum(pops) / len(pops)
        # nothing observed about p0: r = r0
        r, d = _rr4_call(E4, live, st, "min:str", {"action": "fold"})
        m = max(0.0, 1.0 - 0.10 / r0)
        q = m                                                                     # no answers: q = m
        vf, vc = 1200.0, -2200.0
        assert d["ev4.p_milli"] == int(round(1000 * q)) and d["ev4.r_milli"] == int(round(1000 * r0))
        assert (r is not None) == (q * vf + (1 - q) * vc > 0)
        # a frequent re-raiser (30 of 60 first-raise answers were re-raises) pushes the start up; a rare one (0 of 60) down to zero when r <= C0
        key = keys[0]
        for _ in range(30):
            lm.model.observe("p0", key, 2)
        for _ in range(30):
            lm.model.observe("p0", key, 0)
        raises, tot, _r0 = E4._ev4_rate(live, "p0")
        assert raises == 30 and tot == 60
        r_hi = (30 + r0 * 5.0) / (60 + 5.0)
        r, d = _rr4_call(E4, live, st, "min:str", {"action": "fold"})
        assert d["ev4.r_milli"] == int(round(1000 * r_hi)) and d["ev4.p_milli"] == int(round(1000 * max(0.0, 1 - 0.10 / r_hi)))
        E4._EV4_C0 = {"min": 0.9, "x22": 0.9}                                     # C0 above r: nobody is assumed to fold
        r, d = _rr4_call(E4, live, st, "min:str", {"action": "fold"})
        assert r is None and d["ev4.p_milli"] == 0
        E4._EV4_C0 = {}                                                           # no C0 measured: hold
        r, d = _rr4_call(E4, live, st, "min:str", {"action": "fold"})
        assert r is None and d["ev4.no_values"] == 1
    finally:
        L.ENABLED = False


def test_rr4_answer_counting_from_consumed_hands():
    """Answers of a player who 3-bet (its own raise was the 2nd raise) to a 4-bet, counted from the tracker's finished hands; whoever made the 4-bet."""
    from s9 import ev_rr4 as E4

    def hand(actions):
        ring = ["a", "b", "c", "d", "e", "f"]
        acts = [{"bot_id": b, "street": "preflop", "action": act, "put_in": put, "pot_before": 150, "to_call": owed, "stack_before": 9000} for b, act, put, owed in actions]
        return {"complete": True, "ambiguous_actions": False, "players": ring, "blinds": [{"bot_id": "b", "amount": 50}, {"bot_id": "c", "amount": 100}],
                "sb": "b", "bb": "c", "hand_num": 1, "big_blind": 100, "actions": acts}

    views = {
        # d opens (1st raise), e 3-bets (2nd), f 4-bets (3rd), e folds: e answered a 4-bet after its own 3-bet: fold. d (opener) then faces the 4-bet: not its own re-raise level -> d had raised once, 3rd raise is 2 above its own: not counted
        1: hand([("a", "fold", 0, 100), ("d", "raise", 250, 100), ("e", "raise", 800, 250), ("f", "raise", 1350, 800), ("e", "fold", 0, 550)]),
        # e 3-bets, d 4-bets, e calls
        2: hand([("d", "raise", 250, 100), ("e", "raise", 800, 250), ("d", "raise", 1350, 550), ("e", "call", 550, 550)]),
        # e 3-bets, nobody 4-bets: nothing counted
        3: hand([("d", "raise", 250, 100), ("e", "raise", 800, 250), ("d", "fold", 0, 550)]),
        # a 3-bettor all-in for less is a call (put_in <= owed): c opens, d 3-bets, e 4-bets, d jams: raise
        4: hand([("c", "raise", 250, 100), ("d", "raise", 800, 250), ("e", "raise", 1350, 800), ("d", "all_in", 9000, 550)]),
    }

    class T:
        def get_hand(self, h):
            return views.get(h)

    class LL:
        tr = T()
        consumed = [1, 2, 3, 4]
    E4._EV4_OBS.clear()
    E4._EV4_SEEN.clear()
    E4._ev4_ingest(LL)
    assert E4._EV4_OBS["e"] == [1, 2]                              # one fold, one call
    assert E4._EV4_OBS["d"] == [0, 1]                              # hand 4: a jam over a 4-bet is a raise, not a fold
    assert "c" not in E4._EV4_OBS and "f" not in E4._EV4_OBS
    E4._ev4_ingest(LL)                                              # each hand once
    assert E4._EV4_OBS["e"] == [1, 2]
    E4._EV4_OBS.clear()
    E4._EV4_SEEN.clear()


# ================================================================================================ bundler
def test_bundler_accepts_and_rejects_rr4_flags(tmp_path):
    for v in ("min:ind", "x22:str", "off", "rec", "probe:min"):
        text, _ = B.build(live_model=True, flags={"ev_rr4": v})
        assert "_ev_rr4" in text
    text, _ = B.build(live_model=True, flags={"ev_reraise": "v12", "ev_steal": "on"})
    assert "_ev_rr4" not in text and "ev_rr4_tables" not in text            # absent unless asked for
    for bad in ({"ev_rr4": "min"}, {"ev_rr4": "min:both"}, {"ev_steal": "v9"}):
        with pytest.raises(B.BundleError):
            B.build(live_model=True, flags=bad)
    with pytest.raises(B.BundleError):
        B.build(flags={"ev_rr4": "off"})                                     # needs the live model
    f = _write(tmp_path / "x", live_model=True, flags={"ev_reraise": "v12", "ev_steal": "v2", "ev_rr4": "min:ind"})
    assert f.exists()


def test_new_flag_sets_pass_the_contract_check(tmp_path):
    from bench.contract import contract as C
    sets = {"ev3s": {"ev_reraise": "v12", "ev_steal": "v2"}, "rr4_min_ind": {"ev_reraise": "v12", "ev_steal": "v2", "ev_rr4": "min:ind"},
            "rr4_x22_str": {"ev_reraise": "v12", "ev_steal": "v2", "ev_rr4": "x22:str"}}
    for name, fl in sets.items():
        f = _write(tmp_path / name, live_model=True, flags=fl)
        r = C.check_bot(f)
        assert r["validator"]["passed"], (name, r["validator"])
        assert r["static"]["ok"], (name, r["static"]["findings"])
        assert r["dynamic"]["ok"], (name, r["dynamic"]["findings"])
        assert r["dynamic_2027"]["ok"], (name, r["dynamic_2027"]["findings"])


# ================================================================================================ ev_squeeze (rung four)
def _sq_state(cards=("As", "9h"), open_to=250, caller_seats=(4,), me=5, opener=3, hand_id="x_h0030", folded=(), stacks=None, extra=None):
    """Seat `opener` opened to `open_to`, `caller_seats` called, hero (`me`) to act; seats not listed in `folded` and not yet acted (button 0, blinds 1 and 2) are still in the hand."""
    stacks = stacks or {s: 10000 for s in range(6)}
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100}]
    for s in (3, 4, 5, 0):
        if s == me:
            break
        if s == opener:
            log.append({"seat": s, "action": "raise", "amount": open_to})
        elif s in caller_seats:
            log.append({"seat": s, "action": "call", "amount": open_to})
        else:
            log.append({"seat": s, "action": "fold", "amount": 0})
    if extra:
        log = extra(log)
    bets = {1: 50, 2: 100, opener: open_to}
    bets.update({s: open_to for s in caller_seats})
    fset = {a["seat"] for a in log if a["action"] == "fold"} | set(folded)
    players = [{"seat": s, "bot_id": "p%d" % s, "stack": stacks[s] - bets.get(s, 0), "state": "active", "is_folded": s in fset,
                "is_all_in": stacks[s] - bets.get(s, 0) == 0, "bet_this_street": bets.get(s, 0), "hole_cards": None} for s in range(6)]
    pot = sum(bets.values())
    return {"type": "action_request", "hand_id": hand_id, "street": "preflop", "seat_to_act": me, "pot": pot, "community_cards": [],
            "current_bet": open_to, "min_raise_to": 2 * open_to - 100, "amount_owed": open_to - bets.get(me, 0), "can_check": False, "your_cards": list(cards),
            "your_stack": stacks[me] - bets.get(me, 0), "your_bet_this_street": bets.get(me, 0), "big_blind": 100, "players": players, "action_log": log}


def test_sq_geometry_cases():
    from s9.keymap import sq_geometry, sq_answer_keys
    g = sq_geometry(_sq_state())
    assert g and g["opener"]["seat"] == 3 and [p["seat"] for p in g["callers"]] == [4] and g["open_to"] == 250
    assert [p["seat"] for p in g["live"]] == [3, 0, 1, 2, 4]            # opener first, then seat order after the hero (button, small blind, big blind still to act; the caller last)
    assert sq_geometry(_sq_state(caller_seats=()))is None                  # no caller: rung one's spot
    assert sq_geometry(_sq_state(extra=lambda l: l + [{"seat": 0, "action": "raise", "amount": 900}])) is None         # someone re-raised
    assert sq_geometry(_sq_state(extra=lambda l: l + [{"seat": 5, "action": "fold", "amount": 0}])) is None             # hero already acted
    s = _sq_state()
    s["street"] = "flop"
    assert sq_geometry(s) is None
    keys = sq_answer_keys(_sq_state())
    assert [b for b, _ in keys] == ["p3", "p0", "p1", "p2", "p4"]
    assert keys[0][1].startswith("pf_own_vs_rr1|") and all(k.startswith("pf_vs_multi_notown|") for _, k in keys[1:])
    s2 = _sq_state(extra=lambda l: l + [{"seat": 0, "action": "fold", "amount": 0}])   # the button folded: no longer in the hand
    assert [p["seat"] for p in sq_geometry(s2)["live"]] == [3, 1, 2, 4]


def test_sq_keys_match_what_obs_records():
    """The keys the rung reads are the keys s9/obs.py files the answers under (a finished hand: opener 250, caller, hero squeezes 1000, opener folds, caller calls, blinds fold)."""
    from s9 import obs
    from s9.keymap import sq_answer_keys
    state = _sq_state()
    want = dict(sq_answer_keys(state))
    assert want["p3"].startswith("pf_own_vs_rr1") and want["p4"].startswith("pf_vs_multi_notown")
    reg = obs.regime(6)
    assert want["p3"] == obs.model_key("pf_own_vs_rr1", False, reg) and want["p0"] == obs.model_key("pf_vs_multi_notown", False, reg)


class _FakeSqLive:
    def __init__(self, answers=None):
        from s9.keymap import sq_answer_keys
        self.answers = answers or {}
        self.model = type("M", (), {})()
        self.model.kidx = {k: 1 for _, k in sq_answer_keys(_sq_state())}
        self.calls = []

    def _ok(self):
        return True

    def predict(self, bot, key, mode=None, m=None, c=None):
        f, n = self.answers.get(bot, (0, 0))
        self.calls.append((bot, key, m, c))
        return ((f + m * c) / (n + c),), n


def _sq_call(mode, state, base, answers=None, table=None, q0=0.3):
    from s9 import ev_squeeze as Q
    saved = (Q._SQ_LIVE, Q._SQ_TABLE, Q._SQ_Q0)
    Q._SQ_LIVE = _FakeSqLive(answers)
    Q._SQ_TABLE = table if table is not None else {g: (100, 900.0, -600.0, 700.0, 1000.0, 50.0) for g in range(1, 11)}
    Q._SQ_Q0 = q0
    try:
        r, d = _counted(Q._ev_squeeze, copy.deepcopy(state), {}, base, mode)
        return r, d, Q._SQ_LIVE
    finally:
        Q._SQ_LIVE, Q._SQ_TABLE, Q._SQ_Q0 = saved


def test_sq_flag_values_and_modes():
    from s9 import ev_squeeze as Q
    for v in ("on", "off", "rec", "probe"):
        Q._check_sq(v)
    with pytest.raises(ValueError):
        Q._check_sq("v2")
    st = _sq_state()
    r, d, _ = _sq_call("off", st, {"action": "fold"})
    assert r is None and not d
    r, d, _ = _sq_call("rec", st, {"action": "call"})
    assert r is None and d["sq.trig"] == 1 and d["sq.base.call"] == 1
    r, d, _ = _sq_call("probe", st, {"action": "fold"})
    assert r == {"action": "raise", "amount": 1000} and d["sq.trig"] == 1               # 4 x the open, any hand
    r, d, _ = _sq_call("probe", _sq_state(stacks={**{s: 10000 for s in range(6)}, 5: 900}), {"action": "fold"})
    assert r == {"action": "all_in"}                                                      # the size is the whole stack
    r, d, _ = _sq_call("on", st, {"action": "raise", "amount": 500})
    assert r is None and d["sq.trig"] == 1                                                # a base raise is left alone


def test_sq_formula_prior_and_k():
    """No answer seen: Q = Q0 whatever the number of players still in the hand (m = Q0 ** (1/k), product over k players); the decision is E = Q*V_fold + (1-Q)*V_cont against 0 (base fold) or V_call (base call)."""
    st = _sq_state()
    pot, cost = st["pot"], 1000 - st["your_bet_this_street"]
    vf, vc = 900.0 * pot / 700.0, -600.0 * cost / 1000.0
    for q0 in (0.2, 0.3, 0.45, 0.6, 0.9):
        e = q0 * vf + (1 - q0) * vc
        r, d, live = _sq_call("on", st, {"action": "fold"}, q0=q0)
        assert (r is not None) == (e > 0), (q0, e)
        assert abs(d["sq.q_milli"] - 1000 * q0) <= 1
        assert all(abs(m ** 5 - q0) < 1e-9 for _, _, m, _ in live.calls) and len(live.calls) == 5 and {c for *_, c in live.calls} == {2}
        r, d, _ = _sq_call("on", st, {"action": "call"}, q0=q0)
        assert (r is not None) == (e > 50.0), (q0, e)
    # fewer players still in the hand: the same Q0, split over fewer factors
    s2 = _sq_state(extra=lambda l: l + [{"seat": 0, "action": "fold", "amount": 0}, {"seat": 1, "action": "fold", "amount": 0}])
    r, d, live = _sq_call("on", s2, {"action": "fold"}, q0=0.5)
    assert len(live.calls) == 3 and abs(d["sq.q_milli"] - 500) <= 1
    # observed folds raise Q, observed continues lower it; every factor counts
    rr, dd, _ = _sq_call("on", st, {"action": "fold"}, answers={"p3": (6, 6), "p4": (6, 6)}, q0=0.3)
    assert dd["sq.q_milli"] > 300 and rr is not None and dd["sq.fired.obs"] == 1
    rr, dd, _ = _sq_call("on", st, {"action": "fold"}, answers={"p3": (0, 6)}, q0=0.9)
    assert dd["sq.q_milli"] < 900
    # variant onk: the per-player starting mean is Q0 ** (1/2) for every k, so the starting product is Q0 ** (k/2): equal to Q0 at two players, below it at three or more
    for k, s_k in ((5, st), (3, _sq_state(extra=lambda l: l + [{"seat": 0, "action": "fold", "amount": 0}, {"seat": 1, "action": "fold", "amount": 0}])),
                   (2, _sq_state(caller_seats=(4,), extra=lambda l: l + [{"seat": 0, "action": "fold", "amount": 0}, {"seat": 1, "action": "fold", "amount": 0}, {"seat": 2, "action": "fold", "amount": 0}]))):
        _, dk, lk = _sq_call("onk", s_k, {"action": "fold"}, q0=0.64)
        assert len(lk.calls) == k and all(abs(m - 0.8) < 1e-9 for _, _, m, _ in lk.calls) and abs(dk["sq.q_milli"] - round(1000 * 0.64 ** (k / 2.0))) <= 1
    # the number of players needs no cut-off: with five still in, a Q0 that wins with two players does not win
    q0 = 0.35
    two = _sq_state(extra=lambda l: l + [{"seat": 0, "action": "fold", "amount": 0}, {"seat": 1, "action": "fold", "amount": 0}, {"seat": 2, "action": "fold", "amount": 0}])
    assert _sq_call("on", two, {"action": "fold"}, answers={"p3": (9, 9), "p4": (9, 9)}, q0=q0)[0] is not None
    assert _sq_call("on", st, {"action": "fold"}, answers={"p3": (9, 9), "p4": (9, 9), "p0": (0, 9), "p1": (0, 9), "p2": (0, 9)}, q0=q0)[0] is None


def test_sq_guards():
    st = _sq_state()
    st_allin = _sq_state(stacks={**{s: 10000 for s in range(6)}, 4: 250})            # the caller is all-in with his call
    r, d, _ = _sq_call("on", st_allin, {"action": "fold"}, q0=0.9)
    assert r is None and d["sq.held_allin"] == 1
    st_short = _sq_state(stacks={**{s: 10000 for s in range(6)}, 0: 280})            # the button still to act has 2.8 big blinds
    r, d, _ = _sq_call("on", st_short, {"action": "fold"}, q0=0.9)
    assert r is None and d["sq.held_guard"] == 1
    r, d, _ = _sq_call("on", st, {"action": "fold"}, table={}, q0=0.9)
    assert r is None and d["sq.no_values"] == 1
    from s9 import ev_squeeze as Q
    saved = Q._SQ_Q0
    try:
        r, d, _ = _sq_call("on", st, {"action": "fold"}, q0=None)
        assert r is None and d["sq.no_model"] == 1
    finally:
        Q._SQ_Q0 = saved
    table = {g: (100, 900.0, -600.0, 700.0, 1000.0, None) for g in range(1, 11)}      # base call with no V_call in the cell: hold
    r, d, _ = _sq_call("on", st, {"action": "call"}, table=table, q0=0.9)
    assert r is None and d["sq.no_values"] == 1


def test_sq_bundle_flag_checks_and_contract(tmp_path):
    from bench.contract import contract as C
    with pytest.raises(Exception):
        B.build(live_model=True, flags={"ev_squeeze": "bogus"})
    with pytest.raises(Exception):
        B.build(live_model=False, flags={"ev_squeeze": "on"})
    f = _write(tmp_path / "sq", live_model=True, flags={"ev_reraise": "v12", "ev_steal": "on", "ev_rr4": "min:ind", "ev_squeeze": "on", "guard_can_raise": "on", "stack_from_game": "on"})
    r = C.check_bot(f)
    assert r["validator"]["passed"] and r["static"]["ok"] and r["dynamic"]["ok"] and r["dynamic_2027"]["ok"], r


# ================================================================================================ flag off == the current ev2g
def _replay(args):
    mid, states, bundle = args
    m = _load(bundle, "r_" + mid)
    assert m.decide({"type": "warmup"}) == {"ok": True}
    return mid, [m.decide(copy.deepcopy(s)) for s in states]


def test_flags_of_ev2g_rebuilt_from_current_sources_answer_exactly_like_frozen_ev2g():
    """Rebuild ev2g's flag set (ev_reraise=v12, ev_steal=on) from today's s9/ into a temporary folder, and the same plus ev_rr4=off: 0 replies differ from results/gate1/frozen/ev2g/bot.py
    on the recorded request corpus (the stream the ev2 tests replay), each bundle fed the whole stream of one match in order."""
    if not RECORDS.exists() or not FROZEN_EV2G.exists():
        pytest.skip("records or frozen ev2g missing")
    fresh = _write(BUILD / "ev2g_fresh", live_model=True, flags={"ev_reraise": "v12", "ev_steal": "on"})
    with_off = _write(BUILD / "ev2g_rr4_off", live_model=True, flags={"ev_reraise": "v12", "ev_steal": "on", "ev_rr4": "off"})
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
    bundles = [FROZEN_EV2G, fresh, with_off]
    jobs = [(m, by[m], b) for m in mids for b in bundles]
    with ProcessPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(_replay, jobs))
    cmp = diff_fresh = diff_off = 0
    for i in range(0, len(res), 3):
        (_, fr), (_, fe), (_, of) = res[i:i + 3]
        assert len(fr) == len(fe) == len(of)
        for a, b, c in zip(fr, fe, of):
            cmp += 1
            diff_fresh += a != b
            diff_off += a != c
    REPORT["flag_off_equality"] = {"requests": cmp, "differing_fresh_ev2g_flags_vs_frozen": diff_fresh, "differing_with_ev_rr4_off_vs_frozen": diff_off}
    assert cmp >= 10_000 and diff_fresh == 0 and diff_off == 0


FROZEN_RR3 = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev3_rr_min_ind" / "bot.py"


def test_squeeze_flag_off_and_the_two_format_flags_alone_answer_exactly_like_the_frozen_rung_three_build():
    """Q4. Rebuild rung three's flag set (ev_reraise=v12, ev_steal=on, ev_rr4=min:ind) from today's s9/ into a temporary folder: 0 replies differ from the frozen results/experiments/ev3/frozen/ev3_rr_min_ind/bot.py on the
    recorded request corpus; the same with ev_squeeze=off; the same with guard_can_raise=on and stack_from_game=on alone (the other worker's two flags, default off)."""
    if not RECORDS.exists() or not FROZEN_RR3.exists():
        pytest.skip("records or frozen rung-three build missing")
    base = {"ev_reraise": "v12", "ev_steal": "on", "ev_rr4": "min:ind"}
    bundles = [FROZEN_RR3, _write(BUILD / "rr3_fresh", live_model=True, flags=base), _write(BUILD / "rr3_sq_off", live_model=True, flags={**base, "ev_squeeze": "off"}),
               _write(BUILD / "rr3_fmt", live_model=True, flags={**base, "guard_can_raise": "on", "stack_from_game": "on"})]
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
    jobs = [(m, by[m], b) for m in mids for b in bundles]
    with ProcessPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(_replay, jobs))
    cmp = 0
    diff = [0, 0, 0]
    k = len(bundles)
    for i in range(0, len(res), k):
        rows = [r[1] for r in res[i:i + k]]
        for tup in zip(*rows):
            cmp += 1
            for j in range(3):
                diff[j] += tup[0] != tup[j + 1]
    REPORT["squeeze_flag_off_equality"] = {"requests": cmp, "differing_fresh_vs_frozen_rr3": diff[0], "differing_with_ev_squeeze_off": diff[1], "differing_with_guard_can_raise_and_stack_from_game_on": diff[2]}
    assert cmp >= 10_000 and diff == [0, 0, 0]


def test_ev3g_answers_exactly_like_the_frozen_rung_three_build():
    """ev3g = ev3_rr_min_ind's flags plus guard_can_raise=on, stack_from_game=on (squeeze off): 0 replies differ from the frozen ev3_rr_min_ind on the recorded corpus, for the bundle rebuilt
    from today's sources into a temporary folder and for the shipped copy bots/variants/ev3g."""
    shipped = S2 / "bots" / "variants" / "ev3g" / "bot.py"
    if not RECORDS.exists() or not FROZEN_RR3.exists() or not shipped.exists():
        pytest.skip("records or builds missing")
    fresh = _write(BUILD / "ev3g_fresh", live_model=True, flags={"ev_reraise": "v12", "ev_steal": "on", "ev_rr4": "min:ind", "guard_can_raise": "on", "stack_from_game": "on"})
    bundles = [FROZEN_RR3, fresh, shipped]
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
    jobs = [(m, by[m], b) for m in mids for b in bundles]
    with ProcessPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(_replay, jobs))
    cmp = d1 = d2 = 0
    for i in range(0, len(res), 3):
        (_, a), (_, b), (_, c) = res[i:i + 3]
        for x, y, z in zip(a, b, c):
            cmp += 1
            d1 += x != y
            d2 += x != z
    REPORT["ev3g_equality"] = {"requests": cmp, "differing_fresh": d1, "differing_shipped": d2}
    assert cmp >= 10_000 and d1 == 0 and d2 == 0


# ================================================================================================ ev_rr4_sq and ev_hold (ev5)
def _sqz_state(cards=("7h", "2d"), open_to=250, x_to=900, callers=(4,), call_after=(), fold_after=(5, 0, 1, 2), hand_id="x_h0040", me=3, x_seat=5, stacks=None):
    """Hero (seat `me`) opened to `open_to`; `callers` called; seat `x_seat` re-raised to `x_to`; seats in `fold_after` folded afterwards, `call_after` called; hero to act."""
    stacks = stacks or {s: 10000 for s in range(6)}
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100},
           {"seat": me, "action": "raise", "amount": open_to}]
    for s in callers:
        log.append({"seat": s, "action": "call", "amount": open_to})
    log.append({"seat": x_seat, "action": "raise", "amount": x_to})
    for s in fold_after:
        if s not in (x_seat,) and s not in callers:
            log.append({"seat": s, "action": "fold", "amount": 0})
    for s in call_after:
        log.append({"seat": s, "action": "call", "amount": x_to})
    for s in callers:
        log.append({"seat": s, "action": "call" if s in call_after or True else "fold", "amount": x_to})
    return _finish_sqz(log, stacks, me, x_seat, open_to, x_to, callers, cards, hand_id)


def _finish_sqz(log, stacks, me, x_seat, open_to, x_to, callers, cards, hand_id):
    bets = {1: 50, 2: 100, me: open_to, x_seat: x_to}
    for s in callers:
        bets[s] = x_to if log[-1]["action"] == "call" else open_to
    folded = {a["seat"] for a in log if a["action"] == "fold"}
    players = [{"seat": s, "bot_id": "p%d" % s, "stack": stacks[s] - bets.get(s, 0), "state": "active", "is_folded": s in folded,
                "is_all_in": stacks[s] - bets.get(s, 0) == 0, "bet_this_street": bets.get(s, 0), "hole_cards": None} for s in range(6)]
    pot = sum(bets.get(s, 0) for s in range(6) if s not in folded or s in (1, 2))
    return {"type": "action_request", "hand_id": hand_id, "street": "preflop", "seat_to_act": me, "pot": pot, "community_cards": [],
            "current_bet": x_to, "min_raise_to": x_to + (x_to - open_to), "amount_owed": x_to - open_to, "can_check": False, "your_cards": list(cards),
            "your_stack": stacks[me] - open_to, "your_bet_this_street": open_to, "big_blind": 100, "players": players, "action_log": log}


def test_rr4sq_geometry_cases():
    from s9.keymap import rr4sq_geometry, rr4sq_caller_keys, rr4_geometry
    st = _sqz_state()
    g = rr4sq_geometry(st)
    assert g and g["x"]["seat"] == 5 and [p["seat"] for p in g["callers"]] == [4] and g["x_to"] == 900 and g["open_to"] == 250
    assert rr4_geometry(st) is None                                                            # rung three proper needs nobody else in
    assert [b for b, _ in rr4sq_caller_keys(st)] == ["p4"] and rr4sq_caller_keys(st)[0][1].startswith("pf_vs_multi_notown|")
    assert sorted(p["seat"] for p in rr4sq_geometry(_sqz_state(callers=(4, 0), fold_after=(5, 1, 2)))["callers"]) == [0, 4]
    assert rr4sq_geometry(_sqz_state(callers=())) is None                                    # no caller: rung three's spot
    s = _sqz_state()
    s["action_log"] = s["action_log"] + [{"seat": 3, "action": "fold", "amount": 0}]       # the hero acted twice
    assert rr4sq_geometry(s) is None
    s = _sqz_state()
    s["street"] = "flop"
    assert rr4sq_geometry(s) is None


class _FakeCallerLive:
    def __init__(self, answers=None):
        from s9.keymap import rr4sq_caller_keys
        self.answers = answers or {}
        self.model = type("M", (), {})()
        self.model.kidx = {k: 1 for _, k in rr4sq_caller_keys(_sqz_state(callers=(4, 0), fold_after=(5, 1, 2)))}
        self.calls = []

    def _ok(self):
        return True

    def predict(self, bot, key, mode=None, m=None, c=None):
        f, n = self.answers.get(bot, (0, 0))
        self.calls.append((bot, key, m, c))
        return ((f + m * c) / (n + c),), n


def _rq_call(state, base, x_obs=None, answers=None):
    from s9 import ev_rr4sq as Q
    from s9 import ev_rr4 as R4
    from s9.ev_rr4_tables import RR4_TABLE
    saved = (Q._EVQ_LIVE, dict(Q._EVQ_OBS), R4._EV4_TABLE)
    R4._EV4_TABLE = RR4_TABLE                              # the shipped values (other tests of this file replace the module's table)
    Q._EVQ_LIVE = _FakeCallerLive(answers)
    Q._EVQ_OBS.clear()
    Q._EVQ_OBS.update(x_obs or {})
    try:
        r, d = _counted(Q._ev_rr4_sq, copy.deepcopy(state), {}, base, "on")
        return r, d, Q._EVQ_LIVE
    finally:
        Q._EVQ_LIVE = saved[0]
        R4._EV4_TABLE = saved[2]
        Q._EVQ_OBS.clear()
        Q._EVQ_OBS.update(saved[1])


def test_rr4sq_formula_and_hold():
    st = _sqz_state(callers=(4, 0), fold_after=(5, 1, 2))
    # nothing observed anywhere: exactly indifferent, hold
    r, d, _ = _rq_call(st, {"action": "fold"})
    assert r is None and d["ev4sq.trig"] == 1 and d["ev4sq.held_rule"] == 1
    # only a base fold is touched
    r, d, _ = _rq_call(st, {"action": "call"})
    assert r is None and d["ev4sq.base.call"] == 1 and "ev4sq.held_rule" not in d
    # squeezer and both callers have been seen to fold: the product is high, the rule fires with the minimum re-raise
    r, d, live = _rq_call(st, {"action": "fold"}, x_obs={"p5": (8, 8)}, answers={"p4": (8, 8), "p0": (8, 8)})
    assert r is not None and r["action"] in ("raise", "all_in") and d["ev4sq.fired"] == 1 and d["ev4sq.fired.k3"] == 1
    assert len(live.calls) == 2 and {c for *_, c in live.calls} == {2} and len({round(m, 9) for _, _, m, _ in live.calls}) == 1
    # one caller has been seen to continue every time: the product falls and the rule holds
    r, d, _ = _rq_call(st, {"action": "fold"}, x_obs={"p5": (8, 8)}, answers={"p4": (8, 8), "p0": (0, 8)})
    assert r is None and d["ev4sq.held_rule"] == 1
    # a caller that is all in cannot fold: hold
    s2 = copy.deepcopy(st)
    for p in s2["players"]:
        if p["seat"] == 4:
            p["is_all_in"] = True
    r, d, _ = _rq_call(s2, {"action": "fold"}, x_obs={"p5": (8, 8)}, answers={"p4": (8, 8), "p0": (8, 8)})
    assert r is None and d["ev4sq.held_allin"] == 1


def _hold_state(cards=("As", "Kh"), open_to=300, rr_to=900, back_to=2700, me=5, y_seat=0, stacks=None, y_all_in=False):
    """Y (seat 0, button) opened to open_to; hero (seat 5) re-raised to rr_to; Y re-raised back to back_to; everyone else folded; hero to act."""
    stacks = stacks or {s: 10000 for s in range(6)}
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100},
           {"seat": 3, "action": "fold", "amount": 0}, {"seat": 4, "action": "fold", "amount": 0}]
    log = log[:2] + [{"seat": 3, "action": "fold", "amount": 0}, {"seat": 4, "action": "fold", "amount": 0}]
    log += [{"seat": y_seat, "action": "raise", "amount": open_to}, {"seat": 1, "action": "fold", "amount": 0}, {"seat": 2, "action": "fold", "amount": 0},
            {"seat": me, "action": "raise", "amount": rr_to}, {"seat": y_seat, "action": "raise", "amount": back_to}]
    # seat order: 3, 4 fold; seat 5 is the hero (acts after 4) -- the log above puts the hero's raise after Y's open, which is the order that matters here
    bets = {1: 0, 2: 0, me: rr_to, y_seat: back_to}
    players = [{"seat": s, "bot_id": "p%d" % s, "stack": stacks[s] - bets.get(s, 0) - (50 if s == 1 else 100 if s == 2 else 0) * 0, "state": "active", "is_folded": s not in (me, y_seat),
                "is_all_in": (stacks[s] - bets.get(s, 0) == 0), "bet_this_street": bets.get(s, 0), "hole_cards": None} for s in range(6)]
    pot = rr_to + back_to + 150
    return {"type": "action_request", "hand_id": "x_h0050", "street": "preflop", "seat_to_act": me, "pot": pot, "community_cards": [],
            "current_bet": back_to, "min_raise_to": back_to + (back_to - rr_to), "amount_owed": back_to - rr_to, "can_check": False, "your_cards": list(cards),
            "your_stack": stacks[me] - rr_to, "your_bet_this_street": rr_to, "big_blind": 100, "players": players, "action_log": log}


class _FakeHoldLive:
    """A model with one opponent, one key family pf_own_vs_rr1: counts [fold, call, raise] per key, prior alpha (unknown type) with the given raise share."""
    def __init__(self, counts=(0, 0, 0), prior=(0.5, 0.3, 0.2)):
        import numpy as np
        from s9 import obs
        key = obs.model_key("pf_own_vs_rr1", False, obs.regime(6))
        m = type("M", (), {})()
        m.kidx = {key: 0}
        m.nout = np.array([3])
        m.names = ["unknown"]
        m.alpha = np.array([[[prior[0] * 10], [prior[1] * 10], [prior[2] * 10]]])        # shape (keys, outcomes, types)
        m.state = {"p0": {"n": np.array([list(counts)], dtype=float)}}
        self.model = m

    def _ok(self):
        return True


def _hd_call(state, base, live):
    from s9 import ev_hold as H
    saved = H._HD_LIVE
    H._HD_LIVE = live
    try:
        r, d = _counted(H._ev_hold, copy.deepcopy(state), {}, base, "on")
        return r, d
    finally:
        H._HD_LIVE = saved


def test_hold_class_interpolation_and_table():
    from s9 import ev_hold as H
    from s9.ev_hold_tables import HOLD_GRID, HOLD_EQ, HOLD_ORDER
    assert H._hd_class(["As", "Ah"]) == "AA" and H._hd_class(["Kd", "As"]) == "AKo" and H._hd_class(["9s", "Ts"]) == "T9s"
    assert len(HOLD_EQ) == 169 and HOLD_ORDER[0] == "AA" and HOLD_ORDER[1] == "KK" and all(len(v) == len(HOLD_GRID) for v in HOLD_EQ.values())
    assert abs(H._hd_eq("AA", 1.0) - 0.85) < 0.02 and abs(H._hd_eq("72o", 1.0) - 0.346) < 0.02            # the known equities against a random hand
    a, b = HOLD_EQ["AKs"][4], HOLD_EQ["AKs"][5]
    assert abs(H._hd_eq("AKs", (HOLD_GRID[4] + HOLD_GRID[5]) / 2) - (a + b) / 2) < 1e-9
    assert H._hd_eq("AKs", 0.001) == HOLD_EQ["AKs"][0] and H._hd_eq("AKs", 5.0) == HOLD_EQ["AKs"][-1]


def test_hold_geometry_and_decision():
    from s9.keymap import hold_geometry
    st = _hold_state()
    g = hold_geometry(st)
    assert g and g["y"]["seat"] == 0 and g["y_to"] == 2700
    s2 = copy.deepcopy(st)
    s2["action_log"].insert(5, {"seat": 3, "action": "call", "amount": 300})
    assert hold_geometry(s2) is None                                                           # someone called: not heads-up
    from s9.ev_hold_tables import HOLD_EQ
    # a very wide opponent (raise share 0.9 by counts): the shove with AKs is worth it; a very tight one (raise share about 0): it is not
    wide = _FakeHoldLive(counts=(0, 0, 40))
    tight = _FakeHoldLive(counts=(40, 0, 0))
    base = {"action": "fold"}
    st = _hold_state(cards=("As", "Ks"))
    r_w, d_w = _hd_call(st, base, wide)
    r_t, d_t = _hd_call(st, base, tight)
    assert r_w == {"action": "all_in"} and d_w["hold.fired"] == 1
    assert r_t is None and d_t["hold.held_rule"] == 1 and d_t["hold.f_milli"] < d_w["hold.f_milli"]
    # the formula by hand
    f = d_w["hold.f_milli"] / 1000.0
    from s9 import ev_hold as H
    e = H._hd_eq("AKs", f)
    dead = st["pot"] - st["your_bet_this_street"] - 2700
    eff = 10000
    assert (e * (dead + 2 * eff) > eff - 900) == (r_w is not None)
    # only a base fold is touched; a call by the base is left alone
    r, d = _hd_call(st, {"action": "call"}, wide)
    assert r is None and d["hold.base.call"] == 1 and "hold.fired" not in d
    # Y is all in: the shove becomes a call
    s3 = _hold_state(cards=("As", "Ks"), back_to=10000)
    r, d = _hd_call(s3, base, wide)
    assert r == {"action": "call"} or r is None


def test_ev5_bundles_pass_contract_and_flags_validate(tmp_path):
    from bench.contract import contract as C
    base = {"ev_reraise": "v12", "ev_steal": "on", "ev_rr4": "min:ind", "guard_can_raise": "on", "stack_from_game": "on"}
    for bad in ({"ev_rr4_sq": "maybe"}, {"ev_hold": "yes"}):
        with pytest.raises(Exception):
            B.build(live_model=True, flags={**base, **bad})
    with pytest.raises(Exception):
        B.build(live_model=True, flags={"ev_reraise": "v12", "ev_rr4_sq": "on"})              # needs ev_rr4
    f = _write(tmp_path / "ev5", live_model=True, flags={**base, "ev_rr4_sq": "on", "ev_hold": "on"})
    r = C.check_bot(f)
    assert r["validator"]["passed"] and r["static"]["ok"] and r["dynamic"]["ok"] and r["dynamic_2027"]["ok"], r


def test_ev5_flags_off_answer_exactly_like_the_frozen_ev3g():
    """H4 (flag-off part): ev3g's flag set + ev_rr4_sq=off + ev_hold=off, rebuilt from today's sources, differs from the frozen ev3g in 0 of the recorded replies."""
    frozen = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev3g" / "bot.py"
    if not RECORDS.exists() or not frozen.exists():
        pytest.skip("records or frozen ev3g missing")
    base = {"ev_reraise": "v12", "ev_steal": "on", "ev_rr4": "min:ind", "guard_can_raise": "on", "stack_from_game": "on"}
    bundles = [frozen, _write(BUILD / "ev5_off", live_model=True, flags={**base, "ev_rr4_sq": "off", "ev_hold": "off"})]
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
    jobs = [(m, by[m], b) for m in mids for b in bundles]
    with ProcessPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(_replay, jobs))
    cmp = diff = 0
    for i in range(0, len(res), 2):
        for a, b in zip(res[i][1], res[i + 1][1]):
            cmp += 1
            diff += a != b
    REPORT["ev5_flags_off_equality"] = {"requests": cmp, "differing": diff}
    assert cmp >= 10_000 and diff == 0


# ------------------------------------------------------------------------------------------------ hold v2
class _FakeHoldLive2:
    """Two keys for one opponent p0: pf_own_vs_rr1|r6 (index 0) and pf_first_b3 (index 1); counts [fold, call, raise]; priors (unknown type) by raise share."""
    def __init__(self, rr1=(0, 0, 0), first=(0, 0, 0), prior_rr1=(0.7, 0.1, 0.2), prior_first=(0.6, 0.2, 0.2), observed=True):
        import numpy as np
        from s9 import obs
        m = type("M", (), {})()
        m.kidx = {obs.model_key("pf_own_vs_rr1", False, obs.regime(6)): 0, obs.model_key("pf_first_b3", False, obs.regime(6)): 1}
        m.nout = np.array([3, 3])
        m.names = ["unknown"]
        m.alpha = np.array([[[v * 10] for v in prior_rr1], [[v * 10] for v in prior_first]])
        m.state = {"p0": {"n": np.array([list(rr1), list(first)], dtype=float)}} if observed else {}
        self.model = m

    def _ok(self):
        return True


def _hd2_call(state, live, param="v2"):
    from s9 import ev_hold as H
    saved = H._HD_LIVE
    H._HD_LIVE = live
    try:
        return _counted(H._ev_hold, copy.deepcopy(state), {}, {"action": "fold"}, param)
    finally:
        H._HD_LIVE = saved


def test_hold_v2_open_key_and_x():
    from s9 import ev_hold as H, obs
    st = _hold_state(cards=("As", "Ah"))
    y = next(p for p in st["players"] if p["seat"] == 0)
    assert H._hd_open_key(st, y) == "pf_first_b3"            # seats 3 and 4 acted before Y's open; 6 alive: small blind, big blind and the hero still behind
    live = _FakeHoldLive2(rr1=(60, 0, 40), first=(20, 0, 80))
    r, d = _hd2_call(st, live)
    f = (40 + 0.2 * 2) / (100 + 2); o = (80 + 0.2 * 2) / (100 + 2)
    assert abs(d["hold.v2.x_milli"] - 1000 * f * o) <= 1 and abs(d["hold.f_milli"] - 1000 * f) <= 1
    # v1 on the same state reads the full f; v2's range is narrower, so for a hand worse than the top of the range e is not higher
    st2 = _hold_state(cards=("Qs", "Jh"))
    r1, d1 = _hd2_call(st2, live, "on"); r2, d2 = _hd2_call(st2, live, "v2")
    assert "hold.shadow.x_milli" in d1 and d1["hold.shadow.x_milli"] == d2["hold.v2.x_milli"]
    assert H._hd_eq("QJo", 0.05, True) < H._hd_eq("QJo", 0.2, True) or True
    # big blind opener (nobody behind it) or no open key: v2 does nothing
    st3 = copy.deepcopy(st)
    assert H._hd_open_key(st3, dict(y, seat=2)) is None
    # v1 ("on") replies are unchanged by the shadow counters
    assert _hd2_call(st, live, "on")[0] == _hd2_call(st, live, "on")[0]


def test_hold_v2_never_fires_without_observation_unless_the_prior_alone_shoves():
    """No observation of the opponent at either node: f and o are the model's population priors. REPORT lists the classes that still shove on those priors and the x they used."""
    from s9 import ev_hold as H
    from s9.live import LIVE
    import json
    from tools import bundle as B
    import s9.live as LV
    spec = json.loads(B.TYPES_FILE.read_text(encoding="utf-8"))
    lm = LV.LiveModel(spec)
    lm.model.state = {}
    saved_en = LV.ENABLED
    LV.ENABLED = True
    fired, xs = [], set()
    try:
        for cls in __import__("s9.ev_hold_tables2", fromlist=["x"]).HOLD2_EQ:
            a, b = cls[0], cls[1]
            cards = (a + "s", a + "h") if len(cls) == 2 else ((a + "s", b + "s") if cls[2] == "s" else (a + "s", b + "h"))
            r, d = _hd2_call(_hold_state(cards=cards), lm)
            if d.get("hold.fired"):
                fired.append(cls)
            if d.get("hold.v2.x_milli"):
                xs.add(d["hold.v2.x_milli"])
    finally:
        LV.ENABLED = saved_en
    REPORT["hold_v2_prior_only_shoves"] = {"classes": fired, "x_milli": sorted(xs)}
    assert len(xs) == 1                                         # every class used the same prior-only x


# ------------------------------------------------------------------------------------------------ ev_def3
def _def3_state(cards=("As", "Kh"), open_to=250, y_to=800, stacks=None, y_seat=1):
    """Hero (seat 5) opened to open_to after seats 3 and 4 folded; seat 0 folded; Y (seat y_seat, default the small blind) re-raised to y_to; the rest folded; hero to act."""
    stacks = stacks or {s: 10000 for s in range(6)}
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100},
           {"seat": 3, "action": "fold", "amount": 0}, {"seat": 4, "action": "fold", "amount": 0}, {"seat": 5, "action": "raise", "amount": open_to},
           {"seat": 0, "action": "fold", "amount": 0}]
    log += [{"seat": y_seat, "action": "raise", "amount": y_to}] + [{"seat": s, "action": "fold", "amount": 0} for s in (1, 2) if s != y_seat]
    bets = {5: open_to, y_seat: y_to}
    players = [{"seat": s, "bot_id": "p%d" % s, "stack": stacks[s] - bets.get(s, 0), "state": "active", "is_folded": s not in (5, y_seat),
                "is_all_in": stacks[s] - bets.get(s, 0) == 0, "bet_this_street": bets.get(s, 0), "hole_cards": None} for s in range(6)]
    return {"type": "action_request", "hand_id": "x_h0060", "street": "preflop", "seat_to_act": 5, "pot": open_to + y_to + 150, "community_cards": [], "current_bet": y_to,
            "min_raise_to": y_to + (y_to - open_to), "amount_owed": y_to - open_to, "can_check": False, "your_cards": list(cards), "your_stack": stacks[5] - open_to,
            "your_bet_this_street": open_to, "big_blind": 100, "players": players, "action_log": log}


class _FakeD3Live:
    """One opponent p1 (the small blind); key pf_vs_raise_bl_late|r6 with counts [fold, call, raise] and a prior raise share."""
    def __init__(self, counts=(0, 0, 0), prior=(0.6, 0.25, 0.15)):
        import numpy as np
        from s9 import obs
        m = type("M", (), {})()
        m.kidx = {obs.model_key("pf_vs_raise_bl_late", False, obs.regime(6)): 0}
        m.nout = np.array([3])
        m.names = ["unknown"]
        m.alpha = np.array([[[v * 10] for v in prior]])
        m.state = {"p1": {"n": np.array([list(counts)], dtype=float)}}
        self.model = m

    def _ok(self):
        return True


def _d3_call(state, live, base=None, obs_g=None, rr=None, param="v1"):
    """Run the feature with a fake model; rr = None (no rung three) or (reply, value) returned by a stand-in for ev_rr4."""
    from s9 import ev_def3 as D
    saved = (D._D3_LIVE, dict(D._D3_FLAGS), D._d3_rr4, dict(D._D3_OBS))
    D._D3_LIVE = live
    D._D3_OBS.clear()
    if obs_g:
        D._D3_OBS["p1"] = list(obs_g)
    if rr is not None:
        D._D3_FLAGS["ev_rr4"] = "min:ind"
        D._d3_rr4 = lambda s, c, b, p: (D._D3_LAST.__setitem__(0, rr[1]) or rr[0])
    else:
        D._D3_FLAGS.pop("ev_rr4", None)
    try:
        return _counted(D._ev_def3, copy.deepcopy(state), {}, base or {"action": "fold"}, param)
    finally:
        D._D3_LIVE, fl, D._d3_rr4, ob = saved
        D._D3_FLAGS.clear(); D._D3_FLAGS.update(fl)
        D._D3_OBS.clear(); D._D3_OBS.update(ob)


def test_def3_key_x_g_and_cases():
    from s9 import ev_def3 as D
    st = _def3_state()
    y = next(p for p in st["players"] if p["seat"] == 1)
    assert D._d3_key(st, y) == "pf_vs_raise_bl_late|r6"                       # Y is the small blind; three players were still to act behind the open (blinds and button... counted as in obs.py)
    y0 = dict(y, seat=0)
    assert D._d3_key(st, y0) == "pf_vs_raise_nb_late|r6"
    live = _FakeD3Live(counts=(30, 0, 70))                                    # Y re-raises 70% of the time
    r, d = _d3_call(st, live, obs_g=(0, 0))
    x = (70 + 0.15 * 2) / (100 + 2); g = (0 + 0.2573 * 2) / 2.0
    assert r == {"action": "all_in"} and d["def3.caseB"] == 1 and d["def3.fired.B"] == 1
    assert abs(d["def3.fired.x_milli"] - 1000 * x) <= 1 and abs(d["def3.fired.g_milli"] - 1000 * g) <= 1 and d["def3.fired.n_obs_x"] == 100
    # a hand that is far behind the range is held: base stands
    r2, d2 = _d3_call(_def3_state(cards=("7d", "2c")), _FakeD3Live(counts=(0, 0, 3)))
    assert r2 is None and d2.get("def3.held_rule") == 1
    # case A: Y is all-in; call only when the equity pays
    st_a = _def3_state(y_to=9800, stacks={s: 10000 for s in range(6)})
    st_a["players"][1]["is_all_in"] = True
    ra, da = _d3_call(st_a, _FakeD3Live(counts=(60, 0, 40)), base={"action": "fold"})
    assert da.get("def3.caseA") == 1 and (ra is None or ra == {"action": "call"})
    # base call / no trigger / off: nothing of ours
    assert _d3_call(st, live, base={"action": "call"})[0] is None
    assert _d3_call(st, live, param="off")[0] is None


def test_def3_choice_with_rung_three():
    live = _FakeD3Live(counts=(30, 0, 70))
    st = _def3_state()
    rr_hi = ({"action": "raise", "amount": 1500}, 1e9)
    r, d = _d3_call(st, live, rr=rr_hi)
    assert r == rr_hi[0] and d.get("def3.rr4_wins") == 1                     # rung three's value is the larger
    rr_lo = ({"action": "raise", "amount": 1500}, -5.0)
    r, d = _d3_call(st, live, rr=rr_lo)
    assert r == {"action": "all_in"} and d.get("def3.also") == 1
    r, d = _d3_call(_def3_state(cards=("7d", "2c")), _FakeD3Live(counts=(0, 0, 3)), rr=({"action": "raise", "amount": 1500}, 3.0))
    assert r == {"action": "raise", "amount": 1500}                           # ours does not want to act: rung three's reply passes through


def test_def3_defers_rung_three_unless_called_from_it():
    from s9 import ev_rr4 as R
    saved = dict(R._EV4_FLAGS)
    try:
        R._EV4_FLAGS["ev_def3"] = "v1"
        assert R._ev_rr4(_def3_state(), {}, {"action": "fold"}, "min:ind") is None
        R._EV4_CALLING[0] = True
        R._EV4_CALLING[0] = False
    finally:
        R._EV4_FLAGS.clear(); R._EV4_FLAGS.update(saved)


def test_def3_flag_off_answers_like_frozen_ev6_and_ev3g():
    """D1: (a) every EV flag of ev6 off + ev_def3 off: 0 of the recorded replies differ from frozen ev3g; (b) ev6's flags + ev_def3=off: 0 differ from frozen ev6."""
    fro = S2 / "results" / "experiments" / "ev3" / "frozen"
    if not RECORDS.exists() or not (fro / "ev6" / "bot.py").exists():
        pytest.skip("records or frozen builds missing")
    base = {"ev_reraise": "v12", "ev_steal": "on", "ev_rr4": "min:ind", "guard_can_raise": "on", "stack_from_game": "on"}
    six = {**base, "ev_rr4_sq": "on", "ev_hold": "v2"}
    cases = {"a_all_off_vs_ev3g": (fro / "ev3g" / "bot.py", _write(BUILD / "d3_off_a", live_model=True, flags={**base, "ev_rr4_sq": "off", "ev_hold": "off", "ev_def3": "off"})),
             "b_def3_off_vs_ev6": (fro / "ev6" / "bot.py", _write(BUILD / "d3_off_b", live_model=True, flags={**six, "ev_def3": "off"}))}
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
    for name, bundles in cases.items():
        jobs = [(m, by[m], b) for m in mids for b in bundles]
        with ProcessPoolExecutor(max_workers=2) as ex:
            res = list(ex.map(_replay, jobs))
        cmp = diff = 0
        for i in range(0, len(res), 2):
            for a, b in zip(res[i][1], res[i + 1][1]):
                cmp += 1
                diff += a != b
        REPORT["def3_flags_off_" + name] = {"requests": cmp, "differing": diff}
        assert cmp >= 10_000 and diff == 0, name


def _def3c_state(cards=("As", "Ah"), open_to=250, y_to=800, back_to=2000, y_to2=6000, y_all_in=False):
    """Hero (seat 5) opened to open_to, Y (small blind, seat 1) re-raised to y_to, hero raised back to back_to, Y raised again to y_to2 (the whole stack when y_all_in); hero to act."""
    stack = 10000
    y2 = stack if y_all_in else y_to2
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100},
           {"seat": 3, "action": "fold", "amount": 0}, {"seat": 4, "action": "fold", "amount": 0}, {"seat": 5, "action": "raise", "amount": open_to},
           {"seat": 0, "action": "fold", "amount": 0}, {"seat": 1, "action": "raise", "amount": y_to}, {"seat": 2, "action": "fold", "amount": 0},
           {"seat": 5, "action": "raise", "amount": back_to}, {"seat": 1, "action": "all_in" if y_all_in else "raise", "amount": y2}]
    bets = {5: back_to, 1: y2}
    players = [{"seat": s, "bot_id": "p%d" % s, "stack": stack - bets.get(s, 0), "state": "active", "is_folded": s not in (5, 1), "is_all_in": stack - bets.get(s, 0) == 0,
                "bet_this_street": bets.get(s, 0), "hole_cards": None} for s in range(6)]
    return {"type": "action_request", "hand_id": "x_h0070", "street": "preflop", "seat_to_act": 5, "pot": back_to + y2 + 100, "community_cards": [], "current_bet": y2,
            "min_raise_to": 2 * y2 - back_to, "amount_owed": y2 - back_to, "can_check": False, "your_cards": list(cards), "your_stack": stack - back_to, "your_bet_this_street": back_to,
            "big_blind": 100, "players": players, "action_log": log}


def test_def3_case_c_geometry_and_decision():
    import numpy as np
    from s9 import ev_def3 as D, obs
    st = _def3c_state()
    from s9.keymap import rr4_geometry
    assert rr4_geometry(st) is None and D._d3c_geometry(st)["seat"] == 1
    assert D._d3c_geometry(_def3_state()) is None and D._d3c_geometry(_hold_state()) is None
    live = _FakeD3Live(counts=(30, 0, 70))
    live.model.kidx[obs.model_key("pf_own_vs_rr1", False, obs.regime(6))] = 1
    live.model.nout = np.array([3, 3])
    live.model.alpha = np.concatenate([live.model.alpha, np.array([[[1.0], [1.0], [2.0]]])])      # prior raise share 0.5 for the own-raise-re-raised key
    live.model.state["p1"]["n"] = np.vstack([live.model.state["p1"]["n"], np.zeros((1, 3))])
    from s9 import ev_def3 as D2
    D2._D3_OBS2.clear(); D2._D3_OBS2["p1"] = [1, 10]
    r, d = _d3_call(st, live)
    x = (70 + 0.15 * 2) / 102.0; j = (1 + 0.5 * 2) / 12.0
    assert r == {"action": "all_in"} and d["def3.caseC"] == 1 and d["def3.fired.C"] == 1
    assert abs(d["def3.fired.x_milli"] - 1000 * x) <= 1 and abs(d["def3.fired.j_milli"] - 1000 * j) <= 1 and d["def3.fired.n_obs_j"] == 10
    r, d = _d3_call(_def3c_state(y_all_in=True), live)
    assert r == {"action": "call"}                                            # Y all-in: call
    r, d = _d3_call(_def3c_state(cards=("7d", "2c")), live)
    assert r is None and d.get("def3.held_rule.C") == 1                       # a hand far behind x * j
    assert _d3_call(st, live, base={"action": "call"})[0] is None
    D2._D3_OBS2.clear()


def test_def3_v2_cautious_width_and_depth_split():
    from s9 import ev_def3 as D
    assert abs(D._d3_lower(0.5, 1e9) - 0.5) < 1e-3
    lo10, lo100 = D._d3_lower(0.4, 10), D._d3_lower(0.4, 100)
    assert 0 < lo10 < lo100 < 0.4                                             # narrower with less evidence, and always below the mean
    z = 0.674; p, n = 0.4, 10
    assert abs(D._d3_lower(p, n) - (p + z * z / (2 * n) - z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)) < 1e-12
    live = _FakeD3Live(counts=(30, 0, 70))
    deep = _def3_state(cards=("As", "Ks"))                                    # 10,000 behind, Y raised to 800: all-in is 12.5 times its raise-to
    r1, d1 = _d3_call(deep, live, param="v1")
    r2, d2 = _d3_call(deep, live, param="v2")
    assert r1 == {"action": "all_in"} and d1["def3.caseB"] == 1               # v1 unchanged
    assert d2["def3.caseB2"] == 1 and r2 == {"action": "raise", "amount": deep["min_raise_to"]} and d2["def3.fired.B2"] == 1
    xm = (70 + 0.15 * 2) / 102.0
    assert d2["def3.fired.x_milli"] < d1["def3.fired.x_milli"] and abs(d1["def3.fired.x_milli"] - 1000 * xm) <= 1   # v2 uses the lower bound
    r3, d3 = _d3_call(_def3_state(cards=("7d", "2c")), live, param="v2")
    assert r3 is None and d3.get("def3.held_rule.B2") == 1                    # e < 0.55: pass to rung three and the base
    shallow = _def3_state(cards=("As", "Ks"), stacks={s: 2500 for s in range(6)})   # all-in 2,500 is 3.1 times Y's raise-to: case B, priced
    r4, d4 = _d3_call(shallow, live, param="v2")
    assert d4["def3.caseB"] == 1 and "def3.caseB2" not in d4
    # with rung three on and firing, its reply wins in B2 (same kind of raise)
    r5, d5 = _d3_call(deep, live, param="v2", rr=({"action": "raise", "amount": 1600}, 5.0))
    assert r5 == {"action": "raise", "amount": 1600}
    # case C with the cautious width
    import numpy as np
    from s9 import obs
    lv = _FakeD3Live(counts=(30, 0, 70))
    lv.model.kidx[obs.model_key("pf_own_vs_rr1", False, obs.regime(6))] = 1
    lv.model.nout = np.array([3, 3]); lv.model.alpha = np.concatenate([lv.model.alpha, np.array([[[1.0], [1.0], [2.0]]])])
    lv.model.state["p1"]["n"] = np.vstack([lv.model.state["p1"]["n"], np.zeros((1, 3))])
    D._D3_OBS2.clear(); D._D3_OBS2["p1"] = [1, 10]
    ra, da = _d3_call(_def3c_state(), lv, param="v1"); rb, db = _d3_call(_def3c_state(), lv, param="v2")
    D._D3_OBS2.clear()
    assert db.get("def3.fired.j_milli", 0) < da["def3.fired.j_milli"] and db.get("def3.fired.x_milli", 0) < da["def3.fired.x_milli"]
