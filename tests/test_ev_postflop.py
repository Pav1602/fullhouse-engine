"""ev_stab and ev_cbet (s9/ev_postflop.py): the answer keys s9/obs.py records, the keys in the model spec, the geometry, the formula on hand-made cases, the shrink toward the population table, the bundler,
and flag-off equality with the frozen ev3g on the recorded request corpus (P1 of docs/season2/notes/ev-postflop-v1.md).

  .venv/bin/python -m pytest tests/test_ev_postflop.py -q -p no:warnings      # a few minutes (the equality replay uses 3 processes)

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
FROZEN_EV3G = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev3g" / "bot.py"
EV3G_FLAGS = {"ev_reraise": "v12", "ev_steal": "on", "ev_rr4": "min:ind", "guard_can_raise": "on", "stack_from_game": "on"}
BUILD = None
REPORT = {}


@pytest.fixture(scope="session", autouse=True)
def builds(tmp_path_factory):
    global BUILD
    BUILD = tmp_path_factory.mktemp("ev_postflop_bundles")
    yield
    print("\nEV-POSTFLOP REPORT", json.dumps(REPORT, indent=1, sort_keys=True, default=str))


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


# ------------------------------------------------------------------------------------------------ abstract hands for obs.py
def _act(bot, st, act, put, pot, owed, stack=9000):
    return {"bot_id": bot, "street": st, "action": act, "put_in": put, "pot_before": pot, "to_call": owed, "stack_before": stack}


def _hu(actions):
    """A, the button and small blind, raised before the flop (to 250); B (big blind) called. `actions` = the postflop actions (the preflop ones are fixed)."""
    pre = [_act("A", 0, "raise", 200, 150, 50), _act("B", 0, "call", 150, 350, 150)]
    return {"players": ["A", "B"], "preflop_order": ["A", "B"], "sb": "A", "bb": "B", "blinds": {"A": 50, "B": 100}, "bb_amount": 100, "actions": pre + actions}


def _pb(rec):
    from s9.obs import observe_hand
    return [(b, k, o) for b, k, o in observe_hand(rec) if k.startswith("pb_")]


def test_obs_records_the_answer_to_the_first_bet_in_each_spot():
    # c-bet: A (last raiser) bets after B checked: B's answer (fold) is cbet, the bettor acted last
    r = _hu([_act("B", 1, "check", 0, 500, 0), _act("A", 1, "raise", 300, 500, 0), _act("B", 1, "fold", 0, 800, 300)])
    assert _pb(r) == [("B", "pb_cbet|hu", 0)]
    # c-bet with the bettor first (B is the big blind and acts first heads-up after the flop; make A bet first by having B be the button instead): here B raises over A's lead
    r = _hu([_act("A", 1, "raise", 300, 500, 0), _act("B", 1, "raise", 900, 800, 300), _act("A", 1, "fold", 0, 1700, 600)])
    assert _pb(r) == [("B", "pb_cbet|hu", 2)]                       # only the first answer; A's answer to the raise is not a key
    # stab on the turn after a checked-through flop, bettor last, called
    r = _hu([_act("B", 1, "check", 0, 500, 0), _act("A", 1, "check", 0, 500, 0), _act("B", 2, "check", 0, 500, 0), _act("A", 2, "raise", 250, 500, 0), _act("B", 2, "call", 250, 750, 250)])
    assert _pb(r) == [("B", "pb_stab|hu", 1)]
    # stab on the river (turn checked through, flop was bet and called: only the street before counts), bettor first
    r = _hu([_act("B", 1, "check", 0, 500, 0), _act("A", 1, "raise", 300, 500, 0), _act("B", 1, "call", 300, 800, 300),
             _act("B", 2, "check", 0, 1100, 0), _act("A", 2, "check", 0, 1100, 0), _act("A", 3, "raise", 550, 1100, 0), _act("B", 3, "fold", 0, 1650, 550)])
    assert [x for x in _pb(r)] == [("B", "pb_cbet|hu", 1), ("B", "pb_stab|hu", 0)]
    # a bet after a bet on the previous street is no stab; the flop bet by the last raiser is still a c-bet; a turn bet is not a c-bet
    r = _hu([_act("B", 1, "check", 0, 500, 0), _act("A", 1, "raise", 300, 500, 0), _act("B", 1, "call", 300, 800, 300),
             _act("B", 2, "check", 0, 1100, 0), _act("A", 2, "raise", 550, 1100, 0), _act("B", 2, "fold", 0, 1650, 550)])
    assert [k for _, k, _ in _pb(r)] == ["pb_cbet|hu"]
    # no key for a non-aggressor's bet on the flop (it is not a c-bet and the flop has no checked-through street before it)
    r = _hu([_act("B", 1, "raise", 300, 500, 0), _act("A", 1, "fold", 0, 800, 300)])
    assert _pb(r) == []


def test_obs_records_nothing_multiway_and_nothing_for_an_all_in_before_the_street():
    three = {"players": ["A", "B", "C"], "preflop_order": ["C", "A", "B"], "sb": "A", "bb": "B", "blinds": {"A": 50, "B": 100}, "bb_amount": 100,
             "actions": [_act("C", 0, "raise", 250, 150, 100), _act("A", 0, "call", 200, 400, 200), _act("B", 0, "call", 150, 600, 150),
                         _act("A", 1, "check", 0, 750, 0), _act("B", 1, "check", 0, 750, 0), _act("C", 1, "raise", 400, 750, 0), _act("A", 1, "call", 400, 1150, 400), _act("B", 1, "fold", 0, 1550, 400)]}
    assert _pb(three) == []                                                # three alive when the bet is answered
    # a player who answers after the other one has folded is alone against the bettor: that is recorded (the analysis, pf_rows n_alive == 2, counts it too)
    three["actions"][-2:] = [_act("A", 1, "fold", 0, 1150, 400), _act("B", 1, "fold", 0, 1150, 400)]
    assert _pb(three) == [("B", "pb_cbet|hu", 0)]
    # a flop where nobody acted (all in before it) does not make the turn a stab
    r = _hu([_act("B", 2, "check", 0, 700, 0), _act("A", 2, "raise", 300, 700, 0), _act("B", 2, "fold", 0, 1000, 300)])
    assert _pb(r) == []


def test_obs_pb_keys_are_aux_and_do_not_change_other_keys():
    from s9.obs import is_aux, model_key
    assert is_aux("pb_cbet|hu") and is_aux("fbs_s0|hu") and not is_aux("fb_flop_p1|hu")
    assert model_key("pb_stab", True, "r2") == "pb_stab|hu"
    assert model_key("fb_turn_p1", True, "r2") == "fb_late_p1|hu"          # unchanged
    r = _hu([_act("B", 1, "check", 0, 500, 0), _act("A", 1, "raise", 300, 500, 0), _act("B", 1, "fold", 0, 800, 300)])
    from s9.obs import observe_hand
    keys = [k for _, k, _ in observe_hand(r) if not k.startswith("pb_")]
    assert keys.count("fb_flop_p1|hu") == 1 and "cbet_flop|hu" in keys


# ------------------------------------------------------------------------------------------------ spec and model
def test_spec_extension_adds_two_aux_keys_and_leaves_the_rest_alone():
    from s9.pb_keys import PB_KEYS, pb_extend_spec, pb_spot_key
    spec = json.loads(B.TYPES_FILE.read_text(encoding="utf-8"))
    assert not any(k in spec["keys"] for k in PB_KEYS)
    ext = pb_extend_spec(spec)
    assert ext["keys"][:len(spec["keys"])] == spec["keys"] and set(ext["keys"]) - set(spec["keys"]) == set(PB_KEYS) and len(PB_KEYS) == 2
    assert all(k in ext["aux"] and ext["nout"][k] == 3 for k in PB_KEYS)
    assert all(set(PB_KEYS) <= set(t["alpha"]) for t in ext["types"])
    assert len(spec["keys"]) == 58 and "pb_cbet|hu" not in spec["keys"]       # the input is not modified
    assert pb_extend_spec(ext) is ext
    assert pb_spot_key("stab") == "pb_stab|hu" and pb_spot_key("cbet") == "pb_cbet|hu"
    from s9.oppmodel import OppModel
    old, new = OppModel(spec), OppModel(ext)
    for bot_obs in ([("x", "fb_flop_p1|hu", 0)] * 3 + [("x", "cbet_flop|hu", 1)] * 2):
        old.observe(*bot_obs)
        new.observe(*bot_obs)
    for k in ("fb_flop_p1|hu", "cbet_flop|hu", "pf_first_b2"):
        assert list(old.predict("x", k)) == list(new.predict("x", k))            # same numbers with the new keys present
    assert list(old.weights("x")) == list(new.weights("x"))
    new.observe("x", "pb_stab|hu", 0)
    new.observe("x", "pb_stab|hu", 0)
    assert list(old.weights("x")) == list(new.weights("x"))                          # aux keys never reach the type likelihood
    assert float(new.state["x"]["N"][new.kidx["pb_stab|hu"]]) == 2.0


def test_population_table_is_the_fit_rates_of_the_source_script():
    from s9.ev_postflop_tables import PB_POP_Q
    j = json.loads((S2 / "results" / "experiments" / "ev3" / "postflop_popq.json").read_text())["fit"]
    assert set(PB_POP_Q) == set(j) and len(PB_POP_Q) == 6
    for k, (q, n, nb) in PB_POP_Q.items():
        assert abs(q - j[k]["fold"]) < 6e-5 and n == j[k]["n"] and 0.4 < q < 0.8 and n > 400
    assert PB_POP_Q["pb_stab_turn_l"][0] > PB_POP_Q["pb_stab_turn_f"][0] and PB_POP_Q["pb_cbet_l"][0] > PB_POP_Q["pb_cbet_f"][0]


# ------------------------------------------------------------------------------------------------ the rule on hand-made cases
def _players(me_seat=0, opp_seat=1, stacks=(9000, 9000), opp_allin=False, third=False):
    ps = [{"seat": me_seat, "bot_id": "hero", "stack": stacks[0], "state": "active", "is_folded": False, "is_all_in": False, "bet_this_street": 0},
          {"seat": opp_seat, "bot_id": "opp", "stack": stacks[1], "state": "active", "is_folded": False, "is_all_in": opp_allin, "bet_this_street": 0}]
    if third:
        ps.append({"seat": 2, "bot_id": "third", "stack": 9000, "state": "active", "is_folded": False, "is_all_in": False, "bet_this_street": 0})
    return sorted(ps, key=lambda p: p["seat"])


def _a(bot, st, act, put=0, owed=0):
    return {"bot_id": bot, "street": st, "action": act, "put_in": put, "to_call": owed, "pot_before": 0, "stack_before": 9000}


def _case(street="turn", pot=1000, cur=(), pre=("hero",), flop=("check", "check"), turn=("check", "check"), stack=9000, mn=100, hid="m_h0100", **pk):
    """A heads-up hand, hero (seat 0) vs `opp` (seat 1). pre = who raised before the flop (last one counts); flop/turn: the street's actions as a tuple of checks; `cur` = this street's actions so far (opp's check)."""
    acts = [_a("opp", "preflop", "call", 100, 100)] + [_a(b, "preflop", "raise", 300, 100) for b in pre] + [_a("opp", "preflop", "call", 200, 200)]
    for st, ch in (("flop", flop), ("turn", turn)):
        if st != street and ch is not None and ("flop", "turn", "river").index(st) < ("flop", "turn", "river").index(street):
            acts += [_a(["opp", "hero"][i % 2], st, c) for i, c in enumerate(ch)]
    acts += [_a("opp", street, c) for c in cur]
    view = {"hand_num": 100, "actions": acts, "tracker_flags": ["incomplete"]}
    log = [{"seat": 1, "action": "check", "amount": 0}] * len(cur)
    state = {"type": "action_request", "hand_id": hid, "street": street, "seat_to_act": 0, "pot": pot, "current_bet": 0, "min_raise_to": mn, "amount_owed": 0, "can_check": True,
             "your_stack": stack, "your_bet_this_street": 0, "players": _players(**pk), "action_log": log, "your_cards": ["As", "Kd"], "community_cards": []}
    return state, view


class _Tr:
    def __init__(self, view):
        self.view = view

    def get_hand(self, h):
        return dict(self.view, complete=True)


class _StubLive:
    def __init__(self, view, q=0.7, n=0):
        self.view, self.q, self.n, self.calls = view, q, n, []
        self.tr = _Tr(view)

    def _ok(self):
        return True

    def current_hand(self):
        return self.view

    def predict(self, bot, key, mode=None, m=None, c=None):
        self.calls.append((bot, key, mode, m, c))
        return ((self.q, 1 - self.q), self.n)


def _run(flag, state, view, base=None, q=0.7, n=0, eq=0.3, stale_eq=False, param="on"):
    import s9.counters as C
    import s9.ev_postflop as E
    stub = _StubLive(view, q, n)
    saved_live, saved_dbg = E._PB_LIVE, C.DEBUG
    E._PB_LIVE = stub
    E._PB_PEND.clear()
    E._PB_EQ[:] = [state["hand_id"] if not stale_eq else "other", state["street"], len(state["action_log"]), eq]
    C.DEBUG = True
    C.counters_reset()
    try:
        r = E._pb_run(flag, state, base or {"action": "check"}, param)
        return r, C.counters_snapshot(), stub
    finally:
        E._PB_LIVE, C.DEBUG = saved_live, saved_dbg
        E._PB_PEND.clear()
        C.counters_reset()


def test_geometry_cases():
    import s9.ev_postflop as E
    s, v = _case("turn")                                                    # we act first on the turn, flop checked through
    g = E.pb_geometry(s, v)
    assert g["stab_spot"] == "stab_turn" and g["hero_last"] is False and g["cbet"] is False and g["opp"]["bot_id"] == "opp" and g["me"] == "hero"
    s, v = _case("turn", cur=("check",))                                    # the opponent checked first: we act last
    assert E.pb_geometry(s, v)["hero_last"] is True
    s, v = _case("river", cur=("check",), turn=("check", "check"))
    assert E.pb_geometry(s, v)["stab_spot"] == "stab_river"
    s, v = _case("flop", flop=None, cur=("check",), pre=("opp", "hero"))
    g = E.pb_geometry(s, v)
    assert g["cbet"] is True and g["stab_spot"] is None                     # we made the last raise
    s, v = _case("flop", flop=None, pre=("hero", "opp"))
    assert E.pb_geometry(s, v)["cbet"] is False                              # the opponent re-raised last
    s, v = _case("turn", flop=("check", "raise", "call"))
    assert E.pb_geometry(s, v)["stab_spot"] is None                           # the flop was bet: no stab
    s, v = _case("turn", flop=("check",))
    assert E.pb_geometry(s, v)["stab_spot"] is None                           # one action is not a checked-through street
    s, v = _case("turn", third=True)
    assert E.pb_geometry(s, v) is None                                        # three alive
    s, v = _case("turn", opp_allin=True)
    assert E.pb_geometry(s, v) is None
    s, v = _case("turn")
    s["amount_owed"], s["can_check"], s["current_bet"] = 200, False, 200
    assert E.pb_geometry(s, v) is None                                        # a bet to us
    s, v = _case("turn", cur=("check", "check"))
    assert E.pb_geometry(s, v) is None
    s, v = _case("turn")
    v["actions"][-1]["bot_id"] = "hero"
    s["street"] = "preflop"
    assert E.pb_geometry(s, v) is None


def test_formula_hand_made_cases():
    # pot 1000, bet 500: fire iff Q * 1000 - (1 - Q) * 500 > e * 1000, i.e. Q > (e + 0.5) / 1.5
    s, v = _case("turn", cur=("check",))
    r, c, stub = _run("stab", s, v, q=0.60, eq=0.30)
    assert r == {"action": "raise", "amount": 500}
    assert c["pb.stab.fired"] == 1 and c["pb.stab_turn.fired"] == 1 and c["pb.stab.fired.l"] == 1 and c["pb.stab.fired.q_milli"] == 600 and c["pb.stab.fired.n_obs"] == 0 and c["pb.stab.fired.prior"] == 1
    assert stub.calls == [("opp", "pb_stab|hu", "shrink", pytest.approx(0.7026), 2.0)]          # the population rate of the spot and position, the engine's shrink weight
    r, c, _ = _run("stab", s, v, q=0.50, eq=0.30)
    assert r is None and c["pb.stab.held_rule"] == 1 and c["pb.stab.trig"] == 1 and "pb.stab.fired" not in c
    r, c, _ = _run("stab", s, v, q=0.54, eq=0.30)
    assert r is not None                                                     # 0.54 > 0.5333
    r, c, _ = _run("stab", s, v, q=0.53, eq=0.30)
    assert r is None
    r, c, _ = _run("stab", s, v, q=0.60, eq=0.50)                            # a better hand needs a higher Q: 0.6667
    assert r is None
    r, c, _ = _run("stab", s, v, q=0.70, eq=0.50)
    assert r is not None
    r, c, _ = _run("stab", s, v, q=0.6, eq=0.30, n=7)
    assert c["pb.stab.fired.obs"] == 1 and c["pb.stab.fired.n_obs"] == 7
    s2, v2 = _case("turn")                                                   # we act first: the f key
    r, c, stub = _run("stab", s2, v2, q=0.7, eq=0.3)
    assert stub.calls[0][1] == "pb_stab|hu" and stub.calls[0][3] == pytest.approx(0.6259) and c["pb.stab.fired.f"] == 1


def test_cbet_and_stab_are_separate_flags():
    s, v = _case("flop", flop=None, cur=("check",), pre=("opp", "hero"), hid="m_h0030")
    r, c, stub = _run("cbet", s, v, q=0.7, eq=0.3)
    assert r == {"action": "raise", "amount": 500} and stub.calls[0][1] == "pb_cbet|hu" and c["pb.cbet.fired"] == 1 and "pb.cbet.fired.band.h1_50" in c
    r, c, _ = _run("stab", s, v, q=0.7, eq=0.3)
    assert r is None and not any(k.startswith("pb.stab") for k in c)         # the stab rule never looks at the flop
    s, v = _case("turn", cur=("check",))
    r, c, _ = _run("cbet", s, v, q=0.7, eq=0.3)
    assert r is None and not any(k.startswith("pb.cbet") for k in c)
    r, c, _ = _run("cbet", s, v, q=0.7, eq=0.3, param="off")
    assert r is None


def test_holds_and_guards():
    s, v = _case("turn", cur=("check",))
    r, c, _ = _run("stab", s, v, base={"action": "raise", "amount": 400}, q=0.9, eq=0.1)
    assert r is None and c["pb.stab.base.raise"] == 1 and "pb.stab.trig" not in c            # a base bet is left alone
    r, c, _ = _run("stab", s, v, q=0.9, eq=0.1, stale_eq=True)
    assert r is None and c["pb.stab.no_eq"] == 1                                              # no equity from this decision: hold
    s2, v2 = _case("turn", cur=("check",), stack=400)
    r, c, _ = _run("stab", s2, v2, q=0.9, eq=0.1)
    assert r is None and c["pb.stab.held_guard"] == 1                                         # the bet is not smaller than our stack
    s3, v3 = _case("turn", cur=("check",), pot=100, mn=100)                                   # half pot 50 is below the minimum bet: the minimum is bet and priced
    r, c, _ = _run("stab", s3, v3, q=0.9, eq=0.1)
    assert r == {"action": "raise", "amount": 100}
    v4 = dict(v, tracker_flags=["incomplete", "entries_lost"])
    r, c, _ = _run("stab", s, v4, q=0.9, eq=0.1)
    assert r is None and c["pb.view_bad"] == 1
    import s9.ev_postflop as E
    saved = E._PB_LIVE
    E._PB_LIVE = None
    try:
        assert E._pb_run("stab", s, {"action": "check"}, "on") is None                          # no model: no bet
    finally:
        E._PB_LIVE = saved


def test_the_answer_to_our_bet_is_read_back_once():
    import s9.counters as C
    import s9.ev_postflop as E
    s, v = _case("turn", cur=("check",))
    r, c, stub = _run("stab", s, v, q=0.7, eq=0.3)
    assert r is not None
    # re-run keeping the pending entry
    stub = _StubLive(v)
    saved_live, saved_dbg = E._PB_LIVE, C.DEBUG
    E._PB_LIVE, C.DEBUG = stub, True
    E._PB_PEND[:] = [(100, "opp", "hero", "turn", "stab_turn", "stab")]
    try:
        for ans, act in (("fold", _a("opp", "turn", "fold")), ("call", _a("opp", "turn", "call", 500, 500)), ("raise", _a("opp", "turn", "raise", 1500, 500)), ("call", _a("opp", "turn", "all_in", 400, 500))):
            C.counters_reset()
            E._PB_PEND[:] = [(100, "opp", "hero", "turn", "stab_turn", "stab")]
            stub.view = dict(v, actions=v["actions"] + [_a("hero", "turn", "raise", 500), act])
            stub.tr = _Tr(stub.view)
            E._pb_resolve(stub)
            assert C.counters_snapshot() == {"pb.stab.ans." + ans: 1, "pb.stab_turn.ans." + ans: 1}, (ans, C.counters_snapshot())
            assert E._PB_PEND == []
        C.counters_reset()
        E._PB_PEND[:] = [(100, "opp", "hero", "turn", "stab_turn", "stab")]
        stub.view = dict(v, actions=v["actions"] + [_a("hero", "turn", "raise", 500)])          # no answer yet and the hand is not complete: keep waiting
        stub.tr = type("T", (), {"get_hand": lambda self, h: stub.view})()
        E._pb_resolve(stub)
        assert len(E._PB_PEND) == 1 and C.counters_snapshot() == {}
    finally:
        E._PB_LIVE, C.DEBUG = saved_live, saved_dbg
        E._PB_PEND.clear()
        C.counters_reset()


def test_shrink_toward_the_population_with_the_real_model():
    """Through the real live model: nothing observed gives the population rate; four calls pull it down by the engine's weight (C = 2)."""
    import s9.live as L
    from s9.pb_keys import pb_extend_spec
    L.ENABLED = True
    lm = L.LiveModel(pb_extend_spec(json.loads(B.TYPES_FILE.read_text(encoding="utf-8"))))
    (q, _), n = lm.predict("o", "pb_stab|hu", mode="shrink", m=0.7026, c=2.0)
    assert (n, round(q, 4)) == (0, 0.7026)
    for _ in range(4):
        lm.model.observe("o", "pb_stab|hu", 1)
    (q, _), n = lm.predict("o", "pb_stab|hu", mode="shrink", m=0.7026, c=2.0)
    assert n == 4 and abs(q - 0.7026 * 2 / 6) < 1e-9
    lm.model.observe("o", "pb_stab|hu", 0)
    lm.model.observe("o", "pb_cbet|hu", 0)                                              # the other rule's key is separate
    (q2, _), n2 = lm.predict("o", "pb_stab|hu", mode="shrink", m=0.7026, c=2.0)
    assert n2 == 5 and abs(q2 - (1 + 0.7026 * 2) / 7) < 1e-9
    assert lm.predict("o", "pb_not_a_key|hu", mode="shrink", m=0.5, c=2.0) is None


# ------------------------------------------------------------------------------------------------ bundler
def test_bundler_flags_and_contract(tmp_path):
    from bench.contract import contract as C
    for fl in ({"ev_stab": "on"}, {"ev_cbet": "on"}, {"ev_stab": "off", "ev_cbet": "off"}, dict(EV3G_FLAGS, ev_stab="on", ev_cbet="on")):
        text, _ = B.build(live_model=True, flags=fl)
        assert "_ev_stab" in text and "pb_extend_spec" in text and "PB_POP_Q" in text
    text, _ = B.build(live_model=True, flags=EV3G_FLAGS)
    assert "PB_POP_Q" not in text and "pb_extend_spec = " not in text and "_ev_stab" not in text            # absent unless asked for
    for bad in ({"ev_stab": "v2"}, {"ev_cbet": "yes"}):
        with pytest.raises(B.BundleError):
            B.build(live_model=True, flags=bad)
    with pytest.raises(B.BundleError):
        B.build(flags={"ev_stab": "on"})                                                           # needs the live model
    for name, fl in {"ev3s": dict(EV3G_FLAGS, ev_stab="on"), "ev3c": dict(EV3G_FLAGS, ev_cbet="on"), "ev3sc": dict(EV3G_FLAGS, ev_stab="on", ev_cbet="on")}.items():
        f = _write(tmp_path / name, live_model=True, flags=fl)
        r = C.check_bot(f)
        assert r["validator"]["passed"] and r["static"]["ok"] and r["dynamic"]["ok"] and r["dynamic_2027"]["ok"], (name, r["static"]["findings"], r["dynamic"]["findings"])
        d = _write(tmp_path / (name + "_debug"), live_model=True, debug=True, flags=fl)
        assert "pb.stab" in d.read_text() or "pb.%s" in d.read_text()


def test_sparring_bot_never_folds_in_its_spots():
    spec = importlib.util.spec_from_file_location("nfac", str(S2 / "pool" / "virtual" / "meta" / "never_folds_after_check" / "bot.py"))
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)

    def st(street, owed, hid):
        return {"type": "action_request", "hand_id": hid, "street": street, "amount_owed": owed, "current_bet": owed, "pot": 400, "your_stack": 5000, "seat_to_act": 1, "players": [0] * 6,
                "can_check": owed == 0, "min_raise_to": 100, "your_bet_this_street": 0, "your_cards": ["2c", "7d"]}
    assert b.decide(st("flop", 300, "a"))["action"] == "call"                                       # a flop bet: never folds
    b.decide(st("flop", 0, "b")); b._MEM["bet"].clear()
    assert b.decide(st("turn", 300, "b"))["action"] == "call"                                       # the flop was checked through
    b.decide(st("flop", 300, "c"))
    assert b.decide(st("turn", 300, "c"))["action"] == "fold"                                       # the flop was bet: its normal folding
    b.decide(st("flop", 0, "d")); b._MEM["bet"].clear(); b.decide(st("turn", 0, "d")); b._MEM["bet"].clear()
    assert b.decide(st("river", 300, "d"))["action"] == "call"


# ------------------------------------------------------------------------------------------------ P1: flags off == frozen ev3g
def _replay(args):
    mid, states, bundle = args
    m = _load(bundle, "r_" + mid)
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


def test_flags_off_answer_exactly_like_the_frozen_ev3g():
    """P1. ev3g's flag set rebuilt from today's sources (new obs, live, bundler), the same plus ev_stab=off,ev_cbet=off, and ev_stab=on,ev_cbet=on in a build that is never asked to fire (see below): the first two must give 0 differing
    replies against results/experiments/ev3/frozen/ev3g/bot.py on the recorded corpus (10,405 requests); each bundle is fed the whole stream of one match in order."""
    if not RECORDS.exists() or not FROZEN_EV3G.exists():
        pytest.skip("records or frozen ev3g missing")
    fresh = _write(BUILD / "ev3g_fresh", live_model=True, flags=dict(EV3G_FLAGS))
    off = _write(BUILD / "ev3g_pb_off", live_model=True, flags=dict(EV3G_FLAGS, ev_stab="off", ev_cbet="off"))
    by, mids = _records()
    bundles = [FROZEN_EV3G, fresh, off]
    jobs = [(m, by[m], b) for m in mids for b in bundles]
    with ProcessPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(_replay, jobs))
    cmp = d_fresh = d_off = 0
    for i in range(0, len(res), 3):
        (_, a), (_, b), (_, c) = res[i:i + 3]
        assert len(a) == len(b) == len(c)
        for x, y, z in zip(a, b, c):
            cmp += 1
            d_fresh += x != y
            d_off += x != z
    REPORT["flag_off_equality"] = {"requests": cmp, "differing_fresh_ev3g_flags_vs_frozen": d_fresh, "differing_with_ev_stab_ev_cbet_off_vs_frozen": d_off}
    assert cmp >= 10_000 and d_fresh == 0 and d_off == 0


def test_flags_on_fire_on_the_corpus_and_record_answers_keys():
    """Counters smoke on the recorded corpus (these requests are base-played hands, so our bets never occur in them: answers read back are `none`, the keys are recorded)."""
    if not RECORDS.exists():
        pytest.skip("records missing")
    d = _write(BUILD / "ev3sc_dbg", live_model=True, debug=True, flags=dict(EV3G_FLAGS, ev_stab="on", ev_cbet="on"))
    by, mids = _records()
    tot = {}
    for mid in mids[:2]:
        m = _load(d, "dbg_" + mid)
        m.decide({"type": "warmup"})
        for s in by[mid]:
            r = m.decide(copy.deepcopy(s))
            for k, v in (r.get("_dbg") or {}).items():
                if k.startswith(("pb.", "live.obs.pb")):
                    tot[k] = tot.get(k, 0) + v
    REPORT["corpus_counters_2_matches"] = {k: v for k, v in tot.items() if k.count(".") <= 2 and not k.startswith("pb.stab_")}
    assert tot.get("live.obs.pb", 0) > 0 and tot.get("pb.stab.fired", 0) > 0 and tot.get("pb.cbet.fired", 0) > 0
    assert tot["pb.stab.fired"] == tot["pb.stab_turn.fired"] + tot["pb.stab_river.fired"]
