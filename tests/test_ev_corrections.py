"""The formula corrections of docs/season2/notes/ev-formula-audit.md (section Corrections): ev_reraise=v13 / v13p, ev_lvkeys, ev_steal=v3, ev_rr4=<size>:<start>:c, ev_rr4_sq=v2,
the lv_ keys s9/obs.py records for them (levels, blind seats, squeeze opportunities, callers), the bundler's flag checks, and bar C1: with every new flag value off the replies equal the
frozen ev3g on the recorded request corpus.

  .venv/bin/python -m pytest tests/test_ev_corrections.py -q -p no:warnings      # a few minutes; one process (EV_CORR_WORKERS=<n> lets the equality replay use n, never above the machine cap)

Every bundle a test needs is built into a pytest temporary directory; nothing under bots/variants/ or results/experiments/ev3/frozen/ is written.
"""
import copy
import gzip
import importlib.util
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))

from tools import bundle as B                       # noqa: E402

RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"
FROZEN_EV3G = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev3g" / "bot.py"
FROZEN_EV5A = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev5a" / "bot.py"
EV3G_FLAGS = {"ev_reraise": "v12", "ev_steal": "on", "ev_rr4": "min:ind", "guard_can_raise": "on", "stack_from_game": "on"}
EV4_FLAGS = dict(EV3G_FLAGS, ev_reraise="v13", ev_steal="v3", ev_rr4="min:ind:c", ev_lvkeys="on")
BUILD = None
REPORT = {}


@pytest.fixture(scope="session", autouse=True)
def builds(tmp_path_factory):
    global BUILD
    BUILD = tmp_path_factory.mktemp("ev_corr_bundles")
    yield
    print("\nEV-CORRECTIONS REPORT", json.dumps(REPORT, indent=1, sort_keys=True, default=str))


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


def _spec(lv=False, sq=False):
    spec = json.loads(B.TYPES_FILE.read_text(encoding="utf-8"))
    if lv:
        from s9.lv_keys import lv_extend_spec
        spec = lv_extend_spec(spec)
    if sq:
        from s9.sq_keys import sq_extend_spec
        spec = sq_extend_spec(spec)
    return spec


class _Live:
    """The real LiveModel behind the interface the rules read (model, _ok, predict, tr, me, consumed)."""
    def __init__(self, lv=False, me="hero", sq=False):
        import s9.live as L
        L.ENABLED = True
        self.lm = L.LiveModel(_spec(lv, sq))
        self.model, self.tr, self.me, self.consumed = self.lm.model, None, me, []

    def _ok(self):
        return self.lm._ok()

    def predict(self, bot, key, mode=None, m=None, c=None):
        return self.lm.predict(bot, key, mode=mode, m=m, c=c)

    def see(self, bot, key, folds=0, calls=0, raises=0):
        for o, n in ((0, folds), (1, calls), (2, raises)):
            for _ in range(n):
                self.model.observe(bot, key, o)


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


def _cards(group):
    """Two cards whose hand group (Chen decile) is `group`."""
    from s9.ev_engine import _ev_hand_group
    rk = "AKQJT98765432"
    for a in rk:
        for b in rk:
            for c in ([a + "h", b + "d"], [a + "h", b + "h"]):
                if c[0] != c[1] and _ev_hand_group(c) == group:
                    return c
    raise AssertionError(group)


# ------------------------------------------------------------------------------------------------ states (6 players, dealer seat 0, SB seat 1, BB seat 2; action order 3, 4, 5, 0, 1, 2)
def _players(stacks, bets, folded):
    return [{"seat": s, "bot_id": "p%d" % s, "stack": stacks[s] - bets.get(s, 0), "state": "active", "is_folded": s in folded, "is_all_in": stacks[s] - bets.get(s, 0) == 0,
             "bet_this_street": bets.get(s, 0), "hole_cards": None} for s in range(6)]


def _lone_state(me=2, opener=4, open_to=250, cards=("7h", "2d"), stacks=None, hand_id="c_h0100"):
    """Seat `opener` raised to `open_to`, every other seat before the hero folded; the hero (seat `me`) is to act."""
    stacks = stacks or {s: 10000 for s in range(6)}
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100}]
    folded = set()
    for s in [3, 4, 5, 0, 1, 2]:
        if s == me:
            break
        if s == opener:
            log.append({"seat": s, "action": "raise", "amount": open_to})
        else:
            log.append({"seat": s, "action": "fold", "amount": 0})
            folded.add(s)
    bets = {1: 50, 2: 100, opener: open_to}
    bets = {s: b for s, b in bets.items() if s not in folded or s in (1, 2)}
    mine = bets.get(me, 0)
    return {"type": "action_request", "hand_id": hand_id, "street": "preflop", "seat_to_act": me, "pot": 150 + open_to, "community_cards": [], "current_bet": open_to,
            "min_raise_to": 2 * open_to - 100, "amount_owed": open_to - mine, "can_check": False, "your_cards": list(cards), "your_stack": stacks[me] - mine, "your_bet_this_street": mine,
            "big_blind": 100, "players": _players(stacks, bets, folded), "action_log": log}


def _steal_state(me=5, cards=("7h", "2d"), hand_id="c_h0010"):
    """Every seat before `me` folded; the hero is first in."""
    stacks = {s: 10000 for s in range(6)}
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100}]
    done = []
    for s in [3, 4, 5, 0]:
        if s == me:
            break
        log.append({"seat": s, "action": "fold", "amount": 0})
        done.append(s)
    bets = {1: 50, 2: 100}
    return {"type": "action_request", "hand_id": hand_id, "street": "preflop", "seat_to_act": me, "pot": 150, "community_cards": [], "current_bet": 100, "min_raise_to": 200,
            "amount_owed": 50 if me == 1 else 100, "can_check": False, "your_cards": list(cards), "your_stack": stacks[me] - bets.get(me, 0), "your_bet_this_street": bets.get(me, 0),
            "big_blind": 100, "players": _players(stacks, bets, set(done)), "action_log": log}


def _rr4_state(cards=("7h", "2d"), open_to=250, x_to=800, hero_stack=10000, x_stack=10000, hand_id="c_h0020"):
    """Hero (seat 5) opened to `open_to`; X (seat 0) re-raised to `x_to`; everybody else folded; hero to act."""
    me, x_seat = 5, 0
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100}, {"seat": 3, "action": "fold", "amount": 0},
           {"seat": 4, "action": "fold", "amount": 0}, {"seat": me, "action": "raise", "amount": open_to}, {"seat": x_seat, "action": "raise", "amount": x_to},
           {"seat": 1, "action": "fold", "amount": 0}, {"seat": 2, "action": "fold", "amount": 0}]
    stacks = {s: 10000 for s in range(6)}
    stacks[me], stacks[x_seat] = hero_stack, x_stack
    return {"type": "action_request", "hand_id": hand_id, "street": "preflop", "seat_to_act": me, "pot": open_to + x_to + 150, "community_cards": [], "current_bet": x_to,
            "min_raise_to": x_to + (x_to - open_to), "amount_owed": x_to - open_to, "can_check": False, "your_cards": list(cards), "your_stack": stacks[me] - open_to,
            "your_bet_this_street": open_to, "big_blind": 100, "players": _players(stacks, {me: open_to, x_seat: x_to}, {1, 2, 3, 4}), "action_log": log}


def _sqz_state(cards=("7h", "2d"), open_to=250, x_to=900, me=3, caller=4, x_seat=5, hand_id="c_h0040"):
    """Hero (seat 3) opened; seat 4 called; seat 5 re-raised (the squeeze); the button and the blinds folded; hero to act, the caller still to answer behind."""
    stacks = {s: 10000 for s in range(6)}
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100}, {"seat": me, "action": "raise", "amount": open_to},
           {"seat": caller, "action": "call", "amount": open_to}, {"seat": x_seat, "action": "raise", "amount": x_to}, {"seat": 0, "action": "fold", "amount": 0},
           {"seat": 1, "action": "fold", "amount": 0}, {"seat": 2, "action": "fold", "amount": 0}]
    bets = {me: open_to, caller: open_to, x_seat: x_to}
    return {"type": "action_request", "hand_id": hand_id, "street": "preflop", "seat_to_act": me, "pot": 150 + 2 * open_to + x_to, "community_cards": [], "current_bet": x_to,
            "min_raise_to": x_to + (x_to - open_to), "amount_owed": x_to - open_to, "can_check": False, "your_cards": list(cards), "your_stack": stacks[me] - open_to,
            "your_bet_this_street": open_to, "big_blind": 100, "players": _players(stacks, bets, {0, 1, 2}), "action_log": log}


# ================================================================================================ the lv_ keys (findings 6 and 8)
def _a(bot, act, put, pot, owed, stack=10000):
    return {"bot_id": bot, "street": 0, "action": act, "put_in": put, "pot_before": pot, "to_call": owed, "stack_before": stack}


def _hand(actions):
    order = ["u", "h", "c", "b", "s", "g"]                    # preflop order: under the gun, hijack, cutoff, button, small blind, big blind
    return {"players": order, "preflop_order": order, "sb": "s", "bb": "g", "blinds": {"s": 50, "g": 100}, "bb_amount": 100, "actions": actions}


def test_obs_files_answers_by_raise_level_and_by_blind_seat_and_leaves_the_old_keys_alone():
    from s9.obs import observe_hand, is_aux, model_key, FOLD, CALL, RAISE
    assert is_aux("lv_own1_vs_rr|r6") and is_aux("lv_vs_raise_sb_late|r4") and not is_aux("pf_own_vs_rr1|r6")
    assert model_key("lv_own1_vs_rr", False, "r4") == "lv_own1_vs_rr|r4" and model_key("lv_vs_raise_bb_early", True, "r6") == "lv_vs_raise_bb_early|r6"
    assert model_key("pf_own_vs_rr1", False, "r6") == "pf_own_vs_rr1|r6" and model_key("pf_own_vs_rr2", False, "r6") == "pf_own_vs_rr1|r6"          # unchanged
    lv = lambda h: [(b, k, o) for b, k, o in observe_hand(h) if k.startswith(("lv_own", "lv_vs_raise_"))]          # the squeeze keys (lv_sqopp, lv_caller_vs_rr) have their own test below
    rest = lambda h: [(b, k, o) for b, k, o in observe_hand(h) if not k.startswith("lv_")]
    # an open re-raised: the opener's answer is level 1
    h1 = _hand([_a("u", "fold", 0, 150, 100), _a("h", "fold", 0, 150, 100), _a("c", "raise", 250, 150, 100), _a("b", "raise", 800, 400, 250), _a("s", "fold", 0, 1200, 750),
                _a("g", "fold", 0, 1200, 700), _a("c", "fold", 0, 1200, 550)])
    assert lv(h1) == [("c", "lv_own1_vs_rr|r6", FOLD)]
    assert ("c", "pf_own_vs_rr1|r6", FOLD) in rest(h1) and ("b", "pf_vs_raise_nb_late|r6", RAISE) in rest(h1) and ("s", "pf_vs_multi_notown|r6", FOLD) in rest(h1)
    # the opener re-raises back and the re-raiser folds: level 1 answered with a raise, level 2 with a fold; both sit in the one old key
    h2 = _hand([_a("u", "fold", 0, 150, 100), _a("h", "fold", 0, 150, 100), _a("c", "raise", 250, 150, 100), _a("b", "raise", 800, 400, 250), _a("s", "fold", 0, 1200, 750),
                _a("g", "fold", 0, 1200, 700), _a("c", "raise", 1750, 1200, 550), _a("b", "fold", 0, 2950, 1200)])
    assert lv(h2) == [("c", "lv_own1_vs_rr|r6", RAISE), ("b", "lv_own2_vs_rr|r6", FOLD)]
    assert [x for x in rest(h2) if x[1] == "pf_own_vs_rr1|r6"] == [("c", "pf_own_vs_rr1|r6", RAISE), ("b", "pf_own_vs_rr1|r6", FOLD)]
    # one more raise: the opener's second raise is the third of the street, its answer to the next one is level 3
    h3 = _hand(h2["actions"][:-1] + [_a("b", "raise", 4000, 2950, 1200), _a("c", "call", 2250, 6150, 2250)])
    assert lv(h3)[-1] == ("c", "lv_own3_vs_rr|r6", CALL)
    # a late open: the small blind's call and the big blind's fold go to separate keys
    h4 = _hand([_a("u", "fold", 0, 150, 100), _a("h", "fold", 0, 150, 100), _a("c", "fold", 0, 150, 100), _a("b", "raise", 250, 150, 100), _a("s", "call", 200, 400, 200), _a("g", "fold", 0, 600, 150)])
    assert lv(h4) == [("s", "lv_vs_raise_sb_late|r6", CALL), ("g", "lv_vs_raise_bb_late|r6", FOLD)]
    assert [x for x in rest(h4) if x[1].startswith("pf_vs_raise_bl")] == [("s", "pf_vs_raise_bl_late|r6", CALL), ("g", "pf_vs_raise_bl_late|r6", FOLD)]
    # an early open
    h5 = _hand([_a("u", "raise", 250, 150, 100), _a("h", "fold", 0, 400, 250), _a("c", "fold", 0, 400, 250), _a("b", "fold", 0, 400, 250), _a("s", "fold", 0, 400, 200), _a("g", "raise", 800, 400, 150),
                _a("u", "fold", 0, 1100, 550)])
    assert lv(h5) == [("s", "lv_vs_raise_sb_early|r6", FOLD), ("g", "lv_vs_raise_bb_early|r6", RAISE), ("u", "lv_own1_vs_rr|r6", FOLD)]
    # every lv_ observation repeats an old-key observation of the same player and outcome, made just before it
    for h in (h1, h2, h3, h4, h5):
        full = observe_hand(h)
        for i, (b, k, o) in enumerate(full):
            if k.startswith(("lv_own", "lv_vs_raise_")):
                pb, pk, po = full[i - 1]
                assert (pb, po) == (b, o) and pk.startswith("pf_own_vs_rr1|" if k.startswith("lv_own") else "pf_vs_raise_bl_")


def test_stored_house_hands_give_the_same_old_observations_and_one_lv_twin_per_parent():
    """On stored reference-table hands: for every pf_vs_raise_bl_* observation exactly one lv_vs_raise_<sb|bb>_* twin, and for every pf_own_vs_rr1 at most one lv_own<k>_vs_rr."""
    f = S2 / "results" / "oppmodel" / "ref.jsonl"
    if not f.exists():
        pytest.skip("stored hands missing")
    from s9.obs import observe_hand
    n = bl = own = 0
    with open(f) as fh:
        for i, line in enumerate(fh):
            if i >= 6:
                break
            for h in json.loads(line)["hands"]:
                obs = observe_hand(h)
                n += 1
                p_bl = [(b, k.split("_")[-1], o) for b, k, o in obs if k.startswith("pf_vs_raise_bl_")]
                t_bl = [(b, k.split("_")[-1], o) for b, k, o in obs if k.startswith("lv_vs_raise_")]
                assert p_bl == t_bl
                p_own = [(b, o) for b, k, o in obs if k.startswith("pf_own_vs_rr1|")]
                t_own = [(b, o) for b, k, o in obs if k.startswith("lv_own")]
                assert len(t_own) <= len(p_own) and all(x in p_own for x in t_own)
                bl += len(t_bl)
                own += len(t_own)
    REPORT["lv_twins_on_stored_hands"] = {"hands": n, "blind_seat_observations": bl, "level_observations": own}
    assert n > 1000 and bl > 100 and own > 10


def test_spec_extension_adds_the_lv_keys_as_aux_with_the_population_prior():
    from s9.lv_keys import LV_KEYS, LV_TOTAL, lv_extend_spec
    from s9.lv_pop import LV_POP
    spec = _spec()
    n0 = len(spec["keys"])
    ext = lv_extend_spec(spec)
    assert ext["keys"][:n0] == spec["keys"] and set(ext["keys"]) - set(spec["keys"]) == set(LV_KEYS) and len(spec["keys"]) == n0 and not any(k.startswith("lv_") for k in spec["keys"])
    assert all(k in ext["aux"] and ext["nout"][k] == 3 for k in LV_KEYS) and lv_extend_spec(ext) is ext
    for t in ext["types"]:
        for k in LV_KEYS:
            assert t["alpha"][k] == [LV_TOTAL * x for x in LV_POP[k]] and abs(sum(t["alpha"][k]) - LV_TOTAL) < 0.01
    assert {k.split("|")[0] for k in LV_KEYS} == {"lv_own1_vs_rr", "lv_own2_vs_rr", "lv_own3_vs_rr", "lv_vs_raise_sb_late", "lv_vs_raise_bb_late", "lv_vs_raise_sb_early", "lv_vs_raise_bb_early"}
    # the real field: an opener folds more to a re-raise than the pooled key says, and the small blind folds more than the big blind
    pop = spec["pop"]
    assert LV_POP["lv_own1_vs_rr|r6"][0] > pop["pf_own_vs_rr1|r6"]["mean"][0] > LV_POP["lv_own2_vs_rr|r6"][0]
    assert LV_POP["lv_vs_raise_sb_late|r6"][0] > pop["pf_vs_raise_bl_late|r6"]["mean"][0] > LV_POP["lv_vs_raise_bb_late|r6"][0]
    # aux keys do not move the type posterior or any other prediction
    a, b = _Live(lv=False), _Live(lv=True)
    for live in (a, b):
        live.see("p4", "pf_own_vs_rr1|r6", folds=3, calls=2)
        live.see("p4", "lv_own1_vs_rr|r6", folds=3, calls=2)
        live.see("p4", "lv_vs_raise_bb_late|r6", calls=4)
    for k in ("pf_own_vs_rr1|r6", "pf_vs_raise_bl_late|r6", "pf_first_b3"):
        assert a.predict("p4", k) == b.predict("p4", k)
    got = b.predict("p4", "lv_own1_vs_rr|r6", mode="shrink", m=0.5, c=2.0)
    assert a.predict("p4", "lv_own1_vs_rr|r6") is None and a.predict("p4", "lv_own1_vs_rr|r6", mode="shrink", m=0.5, c=2.0) is None and got[0][0] == 4.0 / 7.0 and got[1] == 5


def test_keymap_names_the_keys_obs_records():
    from s9 import keymap as K
    st = _lone_state(me=2, opener=4)
    assert K.reraise_vs_opener(st) == [("p4", "pf_own_vs_rr1|r6")] and K.answer_keys(st, "reraise_vs_opener_lv") == [("p4", "lv_own1_vs_rr|r6")]
    assert K.answer_keys(_steal_state(), "reraise_vs_opener_lv") == []
    s = _steal_state(me=5)                                                                           # cutoff: button, small blind, big blind behind
    assert K.steal_answer_keys_split(s) == [("p0", "pf_vs_raise_nb_late|r6", "pf_vs_raise_nb_late|r6"), ("p1", "lv_vs_raise_sb_late|r6", "pf_vs_raise_bl_late|r6"),
                                            ("p2", "lv_vs_raise_bb_late|r6", "pf_vs_raise_bl_late|r6")]
    assert [(b, pk) for b, k, pk in K.steal_answer_keys_split(s)] == K.steal_answer_keys(s)
    e = K.steal_answer_keys_split(_steal_state(me=3))                                                # under the gun: five behind, early
    assert [k for _, k, _ in e][-2:] == ["lv_vs_raise_sb_early|r6", "lv_vs_raise_bb_early|r6"] and e[0][1] == "pf_vs_raise_nb_early|r6"
    assert K.steal_answer_keys_split(_lone_state()) == []


# ================================================================================================ ev_reraise=v13 (finding 1), v13p (finding 2), ev_lvkeys (finding 8)
def _rr_call(live, state, mode, base=None, lvkeys=None):
    from s9 import ev_engine as E
    saved = E._EV_LIVE
    E._EV_LIVE = live
    if lvkeys is not None:
        E._EV_FLAGS["ev_lvkeys"] = lvkeys
    try:
        return _counted(E._ev_reraise, copy.deepcopy(state), {}, base or {"action": "fold"}, mode)
    finally:
        E._EV_LIVE = saved
        E._EV_FLAGS.pop("ev_lvkeys", None)


def test_v13_tables_and_values():
    from s9 import ev_engine as E
    from s9.ev_tables13 import EV13_L, EV13_K, EV13_VCALL
    from s9.ev_tables12 import EV_TABLE12, M_PRIOR12
    assert set(EV13_K) == set(EV_TABLE12) == set(EV13_VCALL) and set(EV13_L) == {"button", "cutoff", "earlier", "small_blind", "big_blind"}
    assert abs(EV13_L["big_blind"] - 1.0) < 0.001 and EV13_L["big_blind"] > EV13_L["small_blind"] > EV13_L["button"] > EV13_L["cutoff"] > EV13_L["earlier"] > 0.5
    assert all(-1.3 < k < 0 for k in EV13_K.values()) and all(EV13_VCALL[c] == EV_TABLE12[c][5] for c in EV13_K)
    assert abs(M_PRIOR12 - 0.647) < 1e-9
    # the formula, by hand: big blind, pot 400 with our 100 in it, minimum re-raise to 400
    g = 7
    vf, vc, vcall = E._ev13_values(g, "big_blind", 300, 300, 100)
    assert vf == EV13_L["big_blind"] * 300 and vc == EV13_K[(g, "big_blind")] * 300 - 100 and vcall == EV13_VCALL[(g, "big_blind")]
    assert E._ev13_values(g, "big_blind", 0, 300, 100) is None and E._ev13_values(g, "nowhere", 300, 300, 0) is None
    # break-even fold rate of a base fold at house sizes: every position's bar is lower than v1.2's
    lower = 0
    for pos, blind in (("big_blind", 100), ("small_blind", 50), ("button", 0), ("cutoff", 0)):
        for g in range(1, 11):
            w, c = 400 - blind, 400 - blind
            vf, vc, _ = E._ev13_values(g, pos, w, c, blind)
            be13 = (-blind - vc) / (vf - vc)
            of, oc, _ = E._ev_values(g, pos, w, c, EV_TABLE12)
            be12 = -oc / (of - oc)
            lower += be13 < be12
    REPORT["v13_bar_lower_than_v12_cells_of_40"] = lower
    assert lower >= 36


def test_v13_fires_between_the_two_bars_and_compares_a_fold_with_minus_the_blind():
    from s9 import ev_engine as E
    from s9.ev_tables12 import EV_TABLE12, M_PRIOR12
    st = _lone_state(me=2, opener=4, cards=_cards(7))                    # big blind: W = 300, cost = 300, blind 100
    vf, vc, _ = E._ev13_values(7, "big_blind", 300, 300, 100)
    be13 = (-100 - vc) / (vf - vc)
    of, oc, _ = E._ev_values(7, "big_blind", 300, 300, EV_TABLE12)
    be12 = -oc / (of - oc)
    assert be13 + 0.08 < be12
    # an opener whose record puts q between the two bars
    pick = None
    for n in range(4, 40):
        for f in range(n + 1):
            q = (f + M_PRIOR12 * 2.0) / (n + 2.0)
            if be13 + 0.02 < q < be12 - 0.02:
                pick = (f, n, q)
                break
        if pick:
            break
    f, n, q = pick
    key = "pf_own_vs_rr1|r6"
    for mode, fires in (("v12", False), ("v13", True), ("v13p", True)):
        live = _Live()
        live.see("p4", key, folds=f, calls=n - f)
        r, d = _rr_call(live, st, mode)
        assert (r is not None) == fires, (mode, r, d)
        assert d["ev.p_milli"] == int(round(1000 * q))
        if fires:
            assert r == {"action": "raise", "amount": 400} and d["ev.v13"] == 1 and d["ev.v13.newfire"] == 1 and d["ev.fired.fold.obs"] == 1
        else:
            assert d["ev.held_rule.fold.obs"] == 1 and "ev.v13" not in d
    # the fold baseline alone: a value between -blind and 0 fires under v13 (it beats losing the blind) and would not beat 0
    live = _Live()
    lo = None
    for n in range(4, 60):
        for f in range(n + 1):
            q = (f + M_PRIOR12 * 2.0) / (n + 2.0)
            if -95 < q * vf + (1 - q) * vc < -5:
                lo = (f, n)
    assert lo is not None
    live.see("p4", key, folds=lo[0], calls=lo[1] - lo[0])
    r, d = _rr_call(live, st, "v13")
    assert r is not None and d["ev.fired"] == 1
    # a base raise is left alone, off is inert, and with no model the rule holds
    assert _rr_call(live, st, "v13", base={"action": "raise", "amount": 400})[0] is None and _rr_call(live, st, "off")[0] is None
    r, d = _rr_call(None, st, "v13")
    assert r is None and d["ev.no_model"] == 1
    # a base call is compared with V_call exactly as before
    from s9.ev_tables13 import EV13_VCALL
    live = _Live()
    live.see("p4", key, folds=30)
    r, d = _rr_call(live, st, "v13", base={"action": "call"})
    q = (30 + M_PRIOR12 * 2.0) / 32.0
    vcall = EV13_VCALL[(7, "big_blind")]
    assert (r is not None) == (vcall is not None and q * vf + (1 - q) * vc > vcall) and d["ev.base.call"] == 1


def _pool(live, bot, key):
    from s9 import ev_engine as E
    from s9.ev_tables12 import M_PRIOR12
    saved = E._EV_LIVE
    E._EV_LIVE = live
    try:
        return E._ev_pool_mean(bot, key, M_PRIOR12)
    finally:
        E._EV_LIVE = saved


def test_v13p_pools_the_prior_over_the_other_players_only():
    from s9 import ev_engine as E
    from s9.ev_tables12 import M_PRIOR12
    key = "pf_own_vs_rr1|r6"
    g = next(g for g in range(10, 0, -1) if (0 - E._ev13_values(g, "earlier", 400, 400, 0)[1]) / (E._ev13_values(g, "earlier", 400, 400, 0)[0] - E._ev13_values(g, "earlier", 400, 400, 0)[1]) > M_PRIOR12 + 0.02)
    st = _lone_state(me=4, opener=3, cards=_cards(g))                    # hijack against an under-the-gun open: "earlier", the highest bars
    # nothing on record anywhere: v13p is v13 (the prior alone does not clear this bar)
    for mode in ("v13", "v13p"):
        r, d = _rr_call(_Live(), st, mode)
        assert r is None and d["ev.p_milli"] == int(round(1000 * M_PRIOR12)) and d["ev.held_rule.fold.prior"] == 1
    # the table's other players fold to re-raises: the prior moves up and v13p fires; v13 does not see them
    live = _Live()
    live.see("p5", key, folds=6)
    live.see("p0", "pf_own_vs_rr1|r4", folds=6)                           # another regime of the same base counts too
    m = (12 + M_PRIOR12 * 2.0) / 14.0
    r, d = _rr_call(live, st, "v13p")
    assert r is not None and d["ev.pool"] == 1 and d["ev.pool.obs"] == 1 and d["ev.pool.n"] == 12 and d["ev.pool.m_milli"] == int(round(1000 * m)) and d["ev.p_milli"] == int(round(1000 * m))
    assert d["ev.fired.fold.prior"] == 1                                                              # the opener itself still has no answer on record
    assert _rr_call(live, st, "v13")[0] is None
    assert _pool(live, "p3", key) == (m, 12)
    # the hero's own answers and the opener's are not part of the pool
    live = _Live()
    live.see("hero", key, folds=20)
    live.see("p3", key, calls=3)
    r, d = _rr_call(live, st, "v13p")
    assert d["ev.pool.n"] == 0 and "ev.pool.obs" not in d and d["ev.pool.m_milli"] == int(round(1000 * M_PRIOR12))
    assert d["ev.p_milli"] == int(round(1000 * (M_PRIOR12 * 2.0) / 5.0)) and r is None
    # others who never fold pull the prior down: a spot v13 fires on the prior alone is held
    sb = _lone_state(me=2, opener=4, cards=_cards(1))
    assert _rr_call(_Live(), sb, "v13")[0] is not None
    live = _Live()
    live.see("p5", key, calls=12)
    r, d = _rr_call(live, sb, "v13p")
    assert r is None and d["ev.pool.m_milli"] == int(round(1000 * M_PRIOR12 * 2.0 / 14.0))
    assert _pool(live, "p4", key)[1] == 12 and _pool(live, "p5", key)[1] == 0 and _pool(None, "p4", key) is None


def test_lvkeys_reads_the_openers_answers_to_a_reraise_of_its_open_only():
    from s9.ev_tables12 import M_PRIOR12
    st = _lone_state(me=2, opener=4, cards=_cards(7))
    # the opener folded ten re-raises-back after its own re-raises (level 2) and called four re-raises of its opens (level 1); obs files each under the old key and under its level
    def world(lv):
        live = _Live(lv=lv)
        live.see("p4", "pf_own_vs_rr1|r6", folds=10, calls=4)
        live.see("p4", "lv_own2_vs_rr|r6", folds=10)
        live.see("p4", "lv_own1_vs_rr|r6", calls=4)
        return live
    r, d = _rr_call(world(True), st, "v13")                                                           # switch absent: the pooled key
    assert r is not None and d["ev.p_milli"] == int(round(1000 * (10 + M_PRIOR12 * 2.0) / 16.0)) and "ev.lv" not in d
    r, d = _rr_call(world(True), st, "v13", lvkeys="off")
    assert r is not None and "ev.lv" not in d
    r, d = _rr_call(world(True), st, "v13", lvkeys="on")                                              # the level key: four calls, no fold
    assert r is None and d["ev.lv"] == 1 and d["ev.p_milli"] == int(round(1000 * (M_PRIOR12 * 2.0) / 6.0)) and d["ev.held_rule.fold.obs"] == 1
    r, d = _rr_call(world(False), st, "v13", lvkeys="on")                                             # a model without the level keys: the pooled key
    assert r is not None and "ev.lv" not in d
    r, d = _rr_call(world(True), st, "v12", lvkeys="on")                                              # v12 never reads it
    assert "ev.lv" not in d and d["ev.p_milli"] == int(round(1000 * (10 + M_PRIOR12 * 2.0) / 16.0))
    # v13p pools on the key it reads
    live = world(True)
    live.see("p5", "lv_own1_vs_rr|r6", folds=8)
    live.see("p5", "pf_own_vs_rr1|r6", folds=8, calls=8)
    r, d = _rr_call(live, st, "v13p", lvkeys="on")
    assert d["ev.pool.n"] == 8 and d["ev.pool.m_milli"] == int(round(1000 * (8 + M_PRIOR12 * 2.0) / 10.0))


# ================================================================================================ ev_steal=v3 (findings 3 and 6)
def _steal_call(live, state, mode, base=None):
    from s9 import ev_steal as S
    saved = S._EVS_LIVE
    S._EVS_LIVE = live
    S._EVS_POP.clear()
    try:
        return _counted(S._ev_steal, copy.deepcopy(state), {}, base or {"action": "fold"}, mode)
    finally:
        S._EVS_LIVE = saved
        S._EVS_POP.clear()


def test_steal_v3_table_has_no_cell_that_fires_at_any_q():
    from s9.ev_steal_tables import STEAL_TABLE
    from s9.ev_steal_tables3 import STEAL_TABLE3
    assert set(STEAL_TABLE3) == set(STEAL_TABLE) and all(STEAL_TABLE3[k][:2] == STEAL_TABLE[k][:2] for k in STEAL_TABLE)
    pos1 = sorted(k for k, t in STEAL_TABLE.items() if t[2] >= 0)
    assert pos1 == [(1, 1), (2, 1), (2, 5), (3, 3), (6, 5)] and not [k for k, t in STEAL_TABLE3.items() if t[2] >= 0]
    be = {k: -t[2] / (t[1] - t[2]) for k, t in STEAL_TABLE3.items()}
    REPORT["steal_v3_break_even_range"] = [round(min(be.values()), 3), round(max(be.values()), 3)]
    assert 0.05 < min(be.values()) and max(be.values()) < 0.65


def test_steal_v3_stops_where_nobody_folds_and_on_does_not():
    s = _steal_state(me=5, cards=_cards(3))                               # cutoff, hand group 3: cell (3, 3), V_cont +92.55 in the old table
    def world(lv):
        live = _Live(lv=lv)
        for bot, keys in (("p0", ["pf_vs_raise_nb_late|r6"]), ("p1", ["pf_vs_raise_bl_late|r6", "lv_vs_raise_sb_late|r6"]), ("p2", ["pf_vs_raise_bl_late|r6", "lv_vs_raise_bb_late|r6"])):
            for k in keys:
                live.see(bot, k, calls=12)
        return live
    r, d = _steal_call(world(True), s, "on")
    assert r == {"action": "raise", "amount": 250} and d["evs.fired"] == 1 and d["evs.q_milli"] < 30
    r, d = _steal_call(world(True), s, "v3")
    assert r is None and d["evs.held_rule"] == 1 and d["evs.v3"] == 1 and d["evs.v3.newhold"] == 1 and d["evs.v3.split"] == 2 and d["evs.q_milli"] < 30
    # players who fold: both fire, and v3 fires where its own value is positive
    def folders(lv):
        live = _Live(lv=lv)
        for bot, keys in (("p0", ["pf_vs_raise_nb_late|r6"]), ("p1", ["pf_vs_raise_bl_late|r6", "lv_vs_raise_sb_late|r6"]), ("p2", ["pf_vs_raise_bl_late|r6", "lv_vs_raise_bb_late|r6"])):
            for k in keys:
                live.see(bot, k, folds=40)
        return live
    r, d = _steal_call(folders(True), s, "v3")
    assert r == {"action": "raise", "amount": 250} and d["evs.fired"] == 1 and "evs.v3.newhold" not in d and "evs.v3.newfire" not in d
    # off, rec and a base raise are untouched by the new value
    assert _steal_call(folders(True), s, "off")[0] is None and _steal_call(folders(True), s, "rec")[0] is None
    assert _steal_call(folders(True), s, "v3", base={"action": "raise", "amount": 300})[0] is None


def test_steal_v3_reads_each_blind_from_its_own_seat_and_falls_back_without_the_keys():
    from s9 import ev_steal as S
    from s9.lv_pop import LV_POP
    s = _steal_state(me=0, cards=_cards(6))                               # button: small blind p1 and big blind p2 behind
    def world(lv):
        # p1 folds its small blind and defends its big blind; p2 the same. The shared key holds both seats' answers.
        live = _Live(lv=lv)
        for bot in ("p1", "p2"):
            live.see(bot, "pf_vs_raise_bl_late|r6", folds=10, calls=10)
            live.see(bot, "lv_vs_raise_sb_late|r6", folds=10)
            live.see(bot, "lv_vs_raise_bb_late|r6", calls=10)
        return live
    live = world(True)
    p_bl = S._evs_pop_fold(live.model, "pf_vs_raise_bl_late|r6")
    S._EVS_POP.clear()
    q_shared = (10 + p_bl * 5.0) / 25.0
    q_sb = (10 + LV_POP["lv_vs_raise_sb_late|r6"][0] * 5.0) / 15.0
    q_bb = (0 + LV_POP["lv_vs_raise_bb_late|r6"][0] * 5.0) / 15.0
    r, d = _steal_call(live, s, "on")
    assert d["evs.q_milli"] == int(round(1000 * q_shared * q_shared))
    r3, d3 = _steal_call(world(True), s, "v3")
    assert d3["evs.q_milli"] == int(round(1000 * q_sb * q_bb)) and d3["evs.v3.split"] == 2
    assert q_sb > 0.9 and q_bb < 0.3 and abs(q_shared - 0.55) < 0.01
    # a model that does not hold the split keys: the shared key, as `on`
    r4, d4 = _steal_call(world(False), s, "v3")
    assert d4["evs.q_milli"] == d["evs.q_milli"] and d4.get("evs.v3.split", 0) == 0 and d4["evs.v3"] == 1
    # with nothing on record the blinds start at their own population means
    r5, d5 = _steal_call(_Live(lv=True), s, "v3")
    assert d5["evs.q_milli"] == int(round(1000 * LV_POP["lv_vs_raise_sb_late|r6"][0] * LV_POP["lv_vs_raise_bb_late|r6"][0]))


# ================================================================================================ ev_rr4=<size>:<start>:c (findings 5 and 7)
def _rr4_call(live, state, mode, base=None, obs=None):
    from s9 import ev_rr4 as R
    from s9.ev_rr4_tables import RR4_TABLE, C0
    saved = (R._EV4_LIVE, R._EV4_TABLE, R._EV4_C0, dict(R._EV4_OBS), set(R._EV4_SEEN))
    R._EV4_LIVE, R._EV4_TABLE, R._EV4_C0 = live, RR4_TABLE, C0          # the shipped values (other test files replace the module's table)
    R._EV4_OBS.clear()
    R._EV4_OBS.update(obs or {})
    try:
        return _counted(R._ev_rr4, copy.deepcopy(state), {}, base or {"action": "fold"}, mode)
    finally:
        R._EV4_LIVE, R._EV4_TABLE, R._EV4_C0 = saved[0], saved[1], saved[2]
        R._EV4_OBS.clear()
        R._EV4_OBS.update(saved[3])
        R._EV4_SEEN.clear()
        R._EV4_SEEN.update(saved[4])


def test_rr4c_tables_and_values():
    from s9 import ev_rr4 as R
    from s9.ev_rr4_tables import RR4_TABLE
    from s9.ev_rr4_tables2 import RR4C_L, RR4C_K, RR4C_VCALL, RR4C_P0, RR4C_W, RR4C_EQ
    assert RR4C_L == 1.0 and set(RR4C_K) == set(RR4_TABLE) == set(RR4C_EQ) == set(RR4C_VCALL) and all(RR4C_VCALL[g] == RR4_TABLE[g][5] for g in RR4C_K)
    assert all(-1.0 < k < -0.4 for k in RR4C_K.values()) and 0.2 < RR4C_P0 < 0.3
    old = {g: RR4_TABLE[g][2] / RR4_TABLE[g][4] for g in RR4_TABLE}
    assert all(RR4C_K[g] > old[g] for g in range(1, 11)) and sum(old[g] < -1.0 for g in range(3, 11)) == 8          # the old table lost more than a chip per chip added in deciles 3 to 10
    assert list(RR4C_W) == sorted(RR4C_W) and RR4C_W[-1] == 1.0
    for g, row in RR4C_EQ.items():
        assert len(row) == len(RR4C_W) and list(row) == sorted(row) and 0.1 < row[0] < row[-1] < 0.7
    assert RR4C_EQ[1][-1] > RR4C_EQ[5][-1] > RR4C_EQ[10][-1]
    assert R._ev4c_values(5, 1000, 900) == (1000.0, RR4C_K[5] * 900, RR4C_VCALL[5])
    vf, vc, _ = R._ev4c_values(5, 1199, 2457, 0.3, 1907)
    assert vf == 1199.0 and abs(vc - (0.3 * (1199 + 1907 + 2457) - 2457)) < 1e-9
    assert R._ev4c_values(5, 0, 900) is None and R._ev4c_values(11, 1000, 900) is None


def test_rr4c_bar_is_lower_and_the_old_values_hold_where_it_fires():
    from s9.ev_rr4_tables import RR4_TABLE
    from s9.ev_rr4_tables2 import RR4C_K
    st = _rr4_state(cards=_cards(6))                                        # pot 1200, minimum re-raise to 1350: cost 1100; 10,000 stacks, so not all-in
    t = RR4_TABLE[6]
    of, oc = t[1] * 1200 / t[3], t[2] * 1100 / t[4]
    be_old, be_new = -oc / (of - oc), -RR4C_K[6] * 1100 / (1200 - RR4C_K[6] * 1100)
    REPORT["rr4c_break_even_decile_6_old_new"] = [round(be_old, 3), round(be_new, 3)]
    assert be_new + 0.08 < be_old
    f = n = None
    for nn in range(4, 30):
        for ff in range(nn + 1):
            if be_new + 0.03 < ff / nn < be_old - 0.03:
                f, n = ff, nn
                break
        if f is not None:
            break
    live = _Live()
    r, d = _rr4_call(live, st, "min:ind", obs={"p0": [f, n]})
    assert r is None and d["ev4.held_rule.fold"] == 1 and "ev4.c" not in d
    r, d = _rr4_call(live, st, "min:ind:c", obs={"p0": [f, n]})
    assert r == {"action": "raise", "amount": 1350} and d["ev4.fired.obs"] == 1 and d["ev4.c"] == 1 and d["ev4.c.newfire"] == 1 and "ev4.c.allin" not in d
    # the indifferent start is kept: with no answer on record both hold, with the record against it both hold
    for mode in ("min:ind", "min:ind:c"):
        r, d = _rr4_call(live, st, mode)
        assert r is None and d["ev4.held_rule"] == 1
        r, d = _rr4_call(live, st, mode, obs={"p0": [0, 6]})
        assert r is None
    # rec, probe and off do not depend on the suffix; a base raise is left alone
    assert _rr4_call(live, st, "rec")[0] is None and _rr4_call(live, st, "off")[0] is None and _rr4_call(live, st, "probe:min")[0] == {"action": "raise", "amount": 1350}
    assert _rr4_call(live, st, "min:ind:c", base={"action": "raise", "amount": 1350}, obs={"p0": [9, 10]})[0] is None
    # the structural start accepts the suffix too
    r, d = _rr4_call(live, st, "min:str:c", obs={"p0": [9, 10]})
    assert d["ev4.c"] == 1 and r is not None


def test_rr4c_all_in_risks_the_shorter_stack_and_values_the_call_as_a_showdown():
    from s9 import ev_rr4 as R
    from s9.ev_rr4_tables import RR4_TABLE
    from s9.ev_rr4_tables2 import RR4C_EQ, RR4C_W, RR4C_P0
    st = _rr4_state(cards=_cards(6), hero_stack=14054, x_stack=2707)      # the audit's example: the minimum re-raise (1350) is over 40% of X's 2707, so the reply is all-in
    live = _Live()
    obs = {"p0": [6, 10]}
    # the old values: our whole stack at the per-chip loss of a minimum raise: bar near 0.93
    t = RR4_TABLE[6]
    of, oc = t[1] * 1200 / t[3], t[2] * (14054 - 250) / t[4]
    assert 0.9 < -oc / (of - oc) < 0.96
    r, d = _rr4_call(live, st, "min:ind", obs=obs)
    assert r is None and d["ev4.allin"] == 1 and d["ev4.held_rule"] == 1
    # the corrected values: cost = X's 2707 - our 250, X calls 1907 more, equity by the table
    saved = R._EV4_LIVE
    R._EV4_LIVE = live
    R._EV4_OBS.clear()
    R._EV4_OBS.update(obs)
    try:
        e = R._ev4c_equity(live, "p0", 6)
        raises, tot, r0 = R._ev4_rate(live, "p0")
    finally:
        R._EV4_LIVE = saved
        R._EV4_OBS.clear()
    w = r0 * (1.0 - (6 + RR4C_P0 * 2.0) / 12.0)
    assert tot == 0 and RR4C_W[0] < w < RR4C_W[-1]
    i = next(i for i in range(1, len(RR4C_W)) if w <= RR4C_W[i])
    assert abs(e - (RR4C_EQ[6][i - 1] + (w - RR4C_W[i - 1]) / (RR4C_W[i] - RR4C_W[i - 1]) * (RR4C_EQ[6][i] - RR4C_EQ[6][i - 1]))) < 1e-12
    vc = e * (1200 + 1907 + 2457) - 2457
    be = -vc / (1200 - vc)
    REPORT["rr4c_all_in_example"] = {"equity": round(e, 3), "calling_width": round(w, 4), "break_even_old": round(-oc / (of - oc), 3), "break_even_new": round(be, 3)}
    assert 0.3 < be < 0.6
    r, d = _rr4_call(live, st, "min:ind:c", obs=obs)
    q = (6 + be * 2.0) / 12.0
    assert (r == {"action": "all_in"}) == (q > be) and r == {"action": "all_in"}
    assert d["ev4.c.allin"] == 1 and d["ev4.c.capped"] == 1 and d["ev4.c.e_milli"] == int(round(1000 * e)) and d["ev4.c.newfire"] == 1 and d["ev4.fired"] == 1
    assert d["ev4.p_milli"] == int(round(1000 * q))
    # we are the shorter stack: nothing is capped, the showdown value still applies
    st2 = _rr4_state(cards=_cards(6), hero_stack=2707, x_stack=14054)
    r, d = _rr4_call(live, st2, "min:ind:c", obs=obs)
    assert d["ev4.c.allin"] == 1 and "ev4.c.capped" not in d and r == {"action": "all_in"}
    # a tighter caller (it folds nearly always, so it calls with less) means less equity
    R._EV4_LIVE = live
    try:
        R._EV4_OBS.update({"p0": [30, 30]})
        e_tight = R._ev4c_equity(live, "p0", 6)
        R._EV4_OBS.update({"p0": [0, 30]})
        e_wide = R._ev4c_equity(live, "p0", 6)
    finally:
        R._EV4_LIVE = saved
        R._EV4_OBS.clear()
    assert e_tight < e < e_wide


# ================================================================================================ ev_rr4_sq=v2 (findings 10 and 11, design of 16 Dec): the squeeze keys
def test_obs_files_squeeze_opportunities_and_callers_answers_and_leaves_the_old_keys_alone():
    from s9.obs import observe_hand, is_aux, FOLD, CALL, RAISE
    assert is_aux("lv_sqopp|r6") and is_aux("lv_caller_vs_rr|r4")
    new = lambda h: [(b, k, o) for b, k, o in observe_hand(h) if k.startswith(("lv_sqopp", "lv_caller_vs_rr"))]
    # cutoff opens, button calls, the small blind squeezes; the big blind (two raises now) has no squeeze opportunity; the opener folds; the caller answers one raise over its call
    h1 = _hand([_a("u", "fold", 0, 150, 100), _a("h", "fold", 0, 150, 100), _a("c", "raise", 250, 150, 100), _a("b", "call", 250, 400, 250), _a("s", "raise", 1050, 650, 200),
                _a("g", "fold", 0, 1700, 1000), _a("c", "fold", 0, 1700, 850), _a("b", "fold", 0, 1700, 850)])
    assert new(h1) == [("s", "lv_sqopp|r6", RAISE), ("b", "lv_caller_vs_rr|r6", FOLD)]
    full = observe_hand(h1)
    assert ("s", "pf_vs_raise_bl_late|r6", RAISE) in full and ("b", "pf_vs_multi_notown|r6", FOLD) in full and ("g", "pf_vs_multi_notown|r6", FOLD) in full and ("c", "pf_own_vs_rr1|r6", FOLD) in full
    # the opener re-raises back: the caller answers two raises over its call (still the callers' key), the squeezer answers at level 2
    h2 = _hand(h1["actions"][:6] + [_a("c", "raise", 1850, 1700, 850), _a("b", "fold", 0, 3550, 1850), _a("s", "call", 1050, 3550, 1050)])
    assert new(h2) == [("s", "lv_sqopp|r6", RAISE), ("b", "lv_caller_vs_rr|r6", FOLD)]
    assert ("s", "lv_own2_vs_rr|r6", CALL) in observe_hand(h2)
    # everybody after the caller has the opportunity, whatever it does with it; a raise with no caller is not one
    h3 = _hand([_a("u", "fold", 0, 150, 100), _a("h", "raise", 250, 150, 100), _a("c", "call", 250, 400, 250), _a("b", "fold", 0, 650, 250), _a("s", "call", 200, 650, 200), _a("g", "fold", 0, 850, 150)])
    assert new(h3) == [("b", "lv_sqopp|r6", FOLD), ("s", "lv_sqopp|r6", CALL), ("g", "lv_sqopp|r6", FOLD)]
    h4 = _hand([_a("u", "fold", 0, 150, 100), _a("h", "fold", 0, 150, 100), _a("c", "raise", 250, 150, 100), _a("b", "raise", 800, 400, 250), _a("s", "fold", 0, 1200, 750),
                _a("g", "fold", 0, 1200, 700), _a("c", "fold", 0, 1200, 550)])
    assert new(h4) == []
    # a limper who meets a raise and a caller has chips in beyond a blind: its re-raise is not a squeeze; a cold call of a re-raise is not the callers' key
    h5 = _hand([_a("u", "call", 100, 150, 100), _a("h", "fold", 0, 250, 100), _a("c", "raise", 450, 250, 100), _a("b", "call", 450, 700, 450), _a("s", "fold", 0, 1150, 400),
                _a("g", "fold", 0, 1150, 350), _a("u", "raise", 1500, 1150, 350), _a("c", "fold", 0, 2550, 1050), _a("b", "fold", 0, 2550, 1050)])
    assert new(h5) == [("s", "lv_sqopp|r6", FOLD), ("g", "lv_sqopp|r6", FOLD), ("b", "lv_caller_vs_rr|r6", FOLD)]
    h6 = _hand([_a("u", "fold", 0, 150, 100), _a("h", "fold", 0, 150, 100), _a("c", "raise", 250, 150, 100), _a("b", "raise", 800, 400, 250), _a("s", "call", 750, 1200, 750),
                _a("g", "fold", 0, 2000, 700), _a("c", "raise", 2000, 2000, 550), _a("b", "fold", 0, 3750, 1200), _a("s", "fold", 0, 3750, 1200)])
    assert new(h6) == []
    # every new observation repeats an old-key observation of the same player and outcome
    for h in (h1, h2, h3, h5):
        full = observe_hand(h)
        for i, (b, k, o) in enumerate(full):
            if k.startswith("lv_sqopp"):
                assert any(x[0] == b and x[2] == o and x[1].startswith("pf_vs_raise_") for x in full[:i])
            if k.startswith("lv_caller_vs_rr"):
                assert full[i - 1] == (b, "pf_vs_multi_notown|r6", o)


def test_sq_spec_extension_and_population_figures():
    from s9.sq_keys import SQ_KEYS, SQ_TOTAL, sq_extend_spec
    from s9.sq_pop import SQ_POP, SQ_X0, SQ_C0, SQ_CALLER_FOLD0
    base = _spec()
    ext = sq_extend_spec(base)
    assert set(SQ_KEYS) == {"lv_sqopp|r4", "lv_sqopp|r6", "lv_caller_vs_rr|r4", "lv_caller_vs_rr|r6"} and not set(SQ_KEYS) & set(base["keys"])
    assert ext["keys"] == base["keys"] + list(SQ_KEYS) and all(k in ext["aux"] for k in SQ_KEYS) and sq_extend_spec(ext) is ext
    for t in ext["types"]:
        for k in SQ_KEYS:
            assert abs(sum(t["alpha"][k]) - SQ_TOTAL) < 0.01 and t["alpha"][k] == [SQ_TOTAL * x for x in SQ_POP[k]]
    assert [t["alpha"][k] for t in ext["types"] for k in base["keys"]] == [t["alpha"][k] for t in base["types"] for k in base["keys"]]
    assert 0.03 < SQ_X0 < 0.07 and 0.0 < SQ_C0 < SQ_X0 and 0.5 < SQ_CALLER_FOLD0 < 0.95
    assert abs(SQ_C0 - SQ_X0 * 0.4) < 2e-4                                             # 8 continues of 20 answers on the real fit matches
    REPORT["sq_population"] = {"x0": SQ_X0, "c0": SQ_C0, "caller_fold0": SQ_CALLER_FOLD0, "start_at_population_share": round(1 - SQ_C0 / SQ_X0, 3), "start_with_rung_three_c0": round(1 - 0.0121 / SQ_X0, 3)}
    # the new keys move no other prediction; a model without them ignores the observations
    a, b = _Live(), _Live(sq=True)
    for live in (a, b):
        live.see("p5", "lv_sqopp|r6", raises=5)
        live.see("p5", "pf_vs_raise_nb_late|r6", raises=5)
        live.see("p4", "lv_caller_vs_rr|r6", folds=3)
    for k in ("pf_vs_raise_nb_late|r6", "pf_vs_multi_notown|r6", "pf_own_vs_rr1|r6", "pf_first_b3"):
        assert a.predict("p5", k) == b.predict("p5", k) and a.predict("p4", k) == b.predict("p4", k)
    assert "lv_sqopp|r6" not in a.model.kidx and float(b.model.state["p5"]["n"][b.model.kidx["lv_sqopp|r6"], 2]) == 5.0
    got = b.predict("p4", "lv_caller_vs_rr|r6", mode="shrink", m=0.5, c=2.0)
    assert a.predict("p4", "lv_caller_vs_rr|r6", mode="shrink", m=0.5, c=2.0) is None and got[0][0] == 4.0 / 5.0 and got[1] == 3


def _rq_values(st):
    from s9 import ev_rr4 as R4
    from s9.ev_rr4_tables import RR4_TABLE
    from s9.ev_engine import _ev_hand_group
    saved = R4._EV4_TABLE
    R4._EV4_TABLE = RR4_TABLE
    try:
        vf, vc, _ = R4._ev4_values(_ev_hand_group(st["your_cards"]), st["pot"], st["min_raise_to"] - st["your_bet_this_street"])
    finally:
        R4._EV4_TABLE = saved
    return vf, vc, -vc / (vf - vc)


def _rq_call(live, state, mode, x_obs=None):
    from s9 import ev_rr4sq as Q
    from s9 import ev_rr4 as R4
    from s9.ev_rr4_tables import RR4_TABLE
    saved = (Q._EVQ_LIVE, dict(Q._EVQ_OBS), R4._EV4_TABLE)
    R4._EV4_TABLE = RR4_TABLE
    Q._EVQ_LIVE = live
    Q._EVQ_OBS.clear()
    Q._EVQ_OBS.update(x_obs or {})
    try:
        return _counted(Q._ev_rr4_sq, copy.deepcopy(state), {}, {"action": "fold"}, mode)
    finally:
        Q._EVQ_LIVE = saved[0]
        R4._EV4_TABLE = saved[2]
        Q._EVQ_OBS.clear()
        Q._EVQ_OBS.update(saved[1])


def test_rr4sq_v2_starts_the_squeezer_from_its_own_squeeze_share():
    from s9.sq_pop import SQ_X0, SQ_C0, SQ_CALLER_FOLD0
    from s9.ev_rr4 import R_PRIOR_C
    st = _sqz_state()
    vf, vc, qstar = _rq_values(st)
    assert vc < 0 < vf and 0.3 < qstar < 0.7
    m0 = 1.0 - SQ_C0 / SQ_X0
    # nothing on record: the squeezer starts at the population's fold share, the caller at the callers' population share; no indifference point in either
    r, d = _rq_call(_Live(sq=True), st, "v2")
    assert d["ev4sq.v2"] == 1 and d["ev4sq.v2.x_milli"] == int(round(1000 * SQ_X0)) and d["ev4sq.v2.mx_milli"] == int(round(1000 * m0))
    assert d["ev4sq.q_milli"] == int(round(1000 * m0 * SQ_CALLER_FOLD0)) and (r is not None) == (m0 * SQ_CALLER_FOLD0 > qstar)
    assert r is None and d["ev4sq.held_rule"] == 1                                    # at this price an unknown squeezer is left alone
    # a player seen squeezing at every one of six opportunities (the crude squeezer): x is high, the start is near 1, the rule fires with no answer on record
    lv = _Live(sq=True)
    lv.see("p5", "lv_sqopp|r6", raises=6)
    r, d = _rq_call(lv, st, "v2")
    x6 = (6 + SQ_X0 * R_PRIOR_C) / (6 + R_PRIOR_C)
    assert d["ev4sq.v2.x_milli"] == int(round(1000 * x6)) and d["ev4sq.v2.mx_milli"] == int(round(1000 * (1 - SQ_C0 / x6))) and d["ev4sq.v2.opps"] == 6 and d["ev4sq.v2.squeezes"] == 6
    assert r == {"action": "raise", "amount": st["min_raise_to"]} and d["ev4sq.fired"] == 1 and d["ev4sq.fired.k2"] == 1 and d["ev4sq.fired.prior"] == 1
    # the same player, but its answers on record are never folds: held
    r, d = _rq_call(lv, st, "v2", x_obs={"p5": (0, 8)})
    assert r is None and d["ev4sq.held_rule"] == 1
    # a player that had twelve opportunities and never squeezed: x is at or below C0, no firing at all, whatever its answers on record say
    lv = _Live(sq=True)
    lv.see("p5", "lv_sqopp|r6", folds=9, calls=3)
    r, d = _rq_call(lv, st, "v2", x_obs={"p5": (8, 8)})
    assert (0 + SQ_X0 * R_PRIOR_C) / (12 + R_PRIOR_C) <= SQ_C0 and r is None and d["ev4sq.v2.held_x"] == 1 and d["ev4sq.v2.mx_milli"] == 0 and "ev4sq.fired" not in d
    # squeeze opportunities of both regimes are summed
    lv = _Live(sq=True)
    lv.see("p5", "lv_sqopp|r6", raises=2, folds=1)
    lv.see("p5", "lv_sqopp|r4", raises=1, calls=2)
    r, d = _rq_call(lv, st, "v2")
    assert d["ev4sq.v2.opps"] == 6 and d["ev4sq.v2.squeezes"] == 3
    # one squeeze seen at one opportunity: with the engine's weight the share reads (1 + X0 * R) / (1 + R)
    lv = _Live(sq=True)
    lv.see("p5", "lv_sqopp|r6", raises=1)
    r, d = _rq_call(lv, st, "v2")
    x1 = (1 + SQ_X0 * R_PRIOR_C) / (1 + R_PRIOR_C)
    assert d["ev4sq.v2.x_milli"] == int(round(1000 * x1))
    # v2m: the same rule with the measured prior total in place of the engine's weight; one squeeze at one opportunity moves the share far less
    from s9.sq_pop import SQ_R
    r, d = _rq_call(lv, st, "v2m")
    x1m = (1 + SQ_X0 * SQ_R) / (1 + SQ_R)
    assert 10.0 < SQ_R < 60.0 and d["ev4sq.v2.x_milli"] == int(round(1000 * x1m)) and x1m < 0.6 * x1
    r, d = _rq_call(_Live(sq=True), st, "v2m")
    assert d["ev4sq.v2.x_milli"] == int(round(1000 * SQ_X0)) and d["ev4sq.q_milli"] == int(round(1000 * m0 * SQ_CALLER_FOLD0))      # the same start with nothing on record
    lv = _Live(sq=True)
    lv.see("p5", "lv_sqopp|r6", raises=6)
    r, d = _rq_call(lv, st, "v2m")
    x6m = (6 + SQ_X0 * SQ_R) / (6 + SQ_R)
    assert r is not None and d["ev4sq.fired"] == 1 and d["ev4sq.v2.x_milli"] == int(round(1000 * x6m))                             # the crude squeezer is still answered
    REPORT["rr4sq_v2m_example"] = {"R": SQ_R, "x_after_1_of_1": round(x1m, 3), "start_after_1_of_1": round(1 - SQ_C0 / x1m, 3), "x_after_6_of_6": round(x6m, 3), "start_after_6_of_6": round(1 - SQ_C0 / x6m, 3)}
    REPORT["rr4sq_v2_example"] = {"qstar": round(qstar, 3), "start_unknown": round(m0, 3), "Q_unknown": round(m0 * SQ_CALLER_FOLD0, 3), "x_after_1_of_1": round(x1, 3),
                                  "start_after_1_of_1": round(1 - SQ_C0 / x1, 3), "x_after_6_of_6": round(x6, 3), "start_after_6_of_6": round(1 - SQ_C0 / x6, 3)}


def test_rr4sq_v2_reads_the_callers_from_their_own_key_and_v1_is_as_it_was():
    from s9.sq_pop import SQ_CALLER_FOLD0
    st = _sqz_state()
    vf, vc, qstar = _rq_values(st)
    cold = lambda lv: lv.see("p4", "pf_vs_multi_notown|r6", folds=10)
    # v1 (`on`): ten cold folds of the caller carry Q over the bar with nothing known about the squeezer; v2 does not read that key
    lv = _Live(sq=True)
    cold(lv)
    r, d = _rq_call(lv, st, "on")
    assert r is not None and d["ev4sq.fired"] == 1 and d["ev4sq.q_milli"] > int(1000 * qstar)
    r2, d2 = _rq_call(lv, st, "v2")
    r0, d0 = _rq_call(_Live(sq=True), st, "v2")
    assert r2 is None and d2["ev4sq.q_milli"] == d0["ev4sq.q_milli"]
    # v1 with nothing on record holds at the indifference point, exactly as before; off never acts
    r, d = _rq_call(_Live(sq=True), st, "on")
    assert r is None and d["ev4sq.held_rule"] == 1 and d["ev4sq.q_milli"] == int(round(1000 * qstar)) and "ev4sq.v2" not in d
    assert _rq_call(lv, st, "off")[0] is None
    # v2 against a crude squeezer: a caller that never folded to a raise over its call (0 of 6) holds the rule; one that always did (6 of 6) lets it fire
    for folds, calls, fires in ((0, 6, False), (6, 0, True)):
        lv = _Live(sq=True)
        lv.see("p5", "lv_sqopp|r6", raises=6)
        lv.see("p4", "lv_caller_vs_rr|r6", folds=folds, calls=calls)
        r, d = _rq_call(lv, st, "v2")
        q_c = (folds + SQ_CALLER_FOLD0 * 2.0) / (6 + 2.0)
        assert (r is not None) == fires and abs(d["ev4sq.q_milli"] - 1000 * q_c * d["ev4sq.v2.mx_milli"] / 1000.0) < 1.5
    # a model without the squeeze keys (any build but ev_rr4_sq=v2): v2 has nothing to read and never acts
    r, d = _rq_call(_Live(), st, "v2")
    assert r is None and d["ev4sq.no_model"] == 1


# ================================================================================================ the bundler
def test_bundler_accepts_the_new_flag_values_and_rejects_junk(tmp_path):
    ok = [dict(EV3G_FLAGS, ev_reraise="v13"), dict(EV3G_FLAGS, ev_reraise="v13p"), dict(EV3G_FLAGS, ev_steal="v3"), dict(EV3G_FLAGS, ev_rr4="min:ind:c"), dict(EV3G_FLAGS, ev_rr4="x22:str:c"),
          dict(EV4_FLAGS), dict(EV4_FLAGS, ev_reraise="v13p"), dict(EV3G_FLAGS, ev_lvkeys="off"), dict(EV4_FLAGS, ev_rr4_sq="v2"), dict(EV3G_FLAGS, ev_rr4_sq="v2"), dict(EV3G_FLAGS, ev_rr4_sq="v2m"), dict(EV3G_FLAGS, ev_rr4_sq="on")]
    for fl in ok:
        text, _ = B.build(live_model=True, tracker=True, flags=dict(fl))
        mods = next(l for l in text.split("\n")[:8] if l.startswith("# modules"))
        assert ("ev_tables13" in mods) == (fl["ev_reraise"] in ("v13", "v13p"))
        assert ("ev_steal_tables3" in mods) == (fl["ev_steal"] == "v3") and ("ev_rr4_tables2" in mods) == fl["ev_rr4"].endswith(":c")
        assert ("lv_keys" in mods and "lv_pop" in mods) == (fl["ev_steal"] == "v3" or "ev_lvkeys" in fl)
        assert ("sq_keys" in mods and "sq_pop" in mods) == (fl.get("ev_rr4_sq") in ("v2", "v2m"))
    for fl in ({"ev_reraise": "v14"}, {"ev_reraise": "v12", "ev_steal": "v4"}, {"ev_reraise": "v12", "ev_rr4": "min:ind:x"}, {"ev_reraise": "v12", "ev_rr4": "probe:min:c"},
               {"ev_reraise": "v12", "ev_rr4": "min:ind", "ev_rr4_sq": "v3"}, {"ev_reraise": "v12", "ev_lvkeys": "on"}, {"ev_reraise": "v13", "ev_lvkeys": "yes"}, {"ev_lvkeys": "on"}):
        with pytest.raises(Exception):
            B.build(live_model=True, tracker=True, flags=dict(fl))
    with pytest.raises(Exception):
        B.build(live_model=False, flags={"ev_reraise": "v13"})


def test_the_ev4_bundles_pass_the_contract_check(tmp_path):
    from bench.contract import contract as C
    for name, fl in (("ev4", EV4_FLAGS), ("ev4p", dict(EV4_FLAGS, ev_reraise="v13p")), ("ev5a2", dict(EV3G_FLAGS, ev_rr4_sq="v2")), ("ev5a2m", dict(EV3G_FLAGS, ev_rr4_sq="v2m"))):
        f = _write(tmp_path / name, live_model=True, tracker=True, flags=dict(fl))
        r = C.check_bot(f)
        assert r["validator"]["passed"], (name, r["validator"])
        assert r["static"]["ok"], (name, r["static"]["findings"])
        assert r["dynamic"]["ok"], (name, r["dynamic"]["findings"])
        assert r["dynamic_2027"]["ok"], (name, r["dynamic_2027"]["findings"])


# ================================================================================================ C1: every new flag value off == the frozen ev3g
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


def test_c1_new_flags_off_answer_exactly_like_the_frozen_ev3g():
    """C1. ev3g's flag set rebuilt from today's sources (obs.py with the lv_ observations, live.py, keymap.py, the rule modules, the bundler), and the same with ev_lvkeys=off (which bundles the
    lv_ keys into the model's spec without any rule reading them): 0 differing replies against results/experiments/ev3/frozen/ev3g/bot.py on the recorded corpus (10,405 requests), each bundle
    fed the whole stream of one match in order. Also the old squeezed-pot rule: ev3g + ev_rr4_sq=on rebuilt today against the frozen ev5a (the v2 rewrite left the `on` path as it was)."""
    if not RECORDS.exists() or not FROZEN_EV3G.exists():
        pytest.skip("records or frozen ev3g missing")
    fresh = _write(BUILD / "ev3g_fresh", live_model=True, tracker=True, flags=dict(EV3G_FLAGS))
    lvoff = _write(BUILD / "ev3g_lvoff", live_model=True, tracker=True, flags=dict(EV3G_FLAGS, ev_lvkeys="off"))
    bundles = [FROZEN_EV3G, fresh, lvoff]
    if FROZEN_EV5A.exists():
        bundles += [FROZEN_EV5A, _write(BUILD / "ev5a_fresh", live_model=True, tracker=True, flags=dict(EV3G_FLAGS, ev_rr4_sq="on"))]
    by, mids = _records()
    jobs = [(m, by[m], b) for m in mids for b in bundles]
    workers = max(1, min(3, int(os.environ.get("EV_CORR_WORKERS", "1"))))
    if workers == 1:
        res = [_replay(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            res = list(ex.map(_replay, jobs))
    nb = len(bundles)
    cmp = d_fresh = d_lv = d_sq = 0
    for i in range(0, len(res), nb):
        out = [r[1] for r in res[i:i + nb]]
        assert len({len(o) for o in out}) == 1
        for j in range(len(out[0])):
            cmp += 1
            d_fresh += out[0][j] != out[1][j]
            d_lv += out[0][j] != out[2][j]
            if nb == 5:
                d_sq += out[3][j] != out[4][j]
    REPORT["c1_flag_off_equality"] = {"requests": cmp, "differing_fresh_ev3g_flags_vs_frozen": d_fresh, "differing_with_lv_keys_bundled_and_unread_vs_frozen": d_lv,
                                      "differing_fresh_ev_rr4_sq_on_vs_frozen_ev5a": d_sq if nb == 5 else None}
    assert cmp >= 10_000 and d_fresh == 0 and d_lv == 0 and d_sq == 0


def test_corrected_rules_fire_on_the_corpus_without_errors():
    """Counters smoke on the recorded corpus with the debug build of ev4p's flags (these requests are base-played hands: the rules are asked at every trigger, their own actions never occur)."""
    if not RECORDS.exists():
        pytest.skip("records missing")
    d = _write(BUILD / "ev4p_dbg", live_model=True, tracker=True, debug=True, flags=dict(EV4_FLAGS, ev_reraise="v13p"))
    by, mids = _records()
    tot = {}
    for mid in mids[:3]:
        m = _load(d, "dbg_" + mid)
        m.decide({"type": "warmup"})
        for s in by[mid]:
            r = m.decide(copy.deepcopy(s))
            for k, v in (r.get("_dbg") or {}).items():
                tot[k] = tot.get(k, 0) + v
    REPORT["corpus_counters_3_matches"] = {k: v for k, v in sorted(tot.items()) if k.startswith(("ev.v13", "ev.lv", "ev.pool", "evs.v3", "ev4.c", "ev.fired", "evs.fired", "ev4.fired", "ev4.trig")) and k.count(".") <= 2}
    assert not [k for k in tot if k.endswith((".error", ".rejected"))], [k for k in tot if k.endswith((".error", ".rejected"))]
    assert tot.get("ev.v13", 0) > 0 and tot.get("ev.lv", 0) > 0 and tot.get("ev.pool", 0) > 0 and tot.get("evs.v3", 0) > 0 and tot.get("evs.v3.split", 0) > 0
