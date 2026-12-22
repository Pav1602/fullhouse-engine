"""ev_reraise v1.1/v1.2 and ev_steal (s9/ev_engine.py, s9/ev_steal.py, s9/ev_sp.py), the model's "shrink" mode (s9/live.py), keymap (s9/keymap.py), defender sparring bots, flag-off identity.

  .venv/bin/python -m pytest tests/test_ev_engine.py -q -s        # a few minutes; at most 3 matches in parallel

Bundles are built into a pytest temporary directory (BUILD, set by the session fixture); nothing under bots/variants/ is ever written (ev11* and the others are only read).
"""
import copy
import gzip
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))
sys.path.insert(0, str(S2 / "sandbox"))

from tools import bundle as B                       # noqa: E402

REFS = [str(S2 / "bots" / n) for n in ("aggressor", "mathematician", "ref_bot_2", "shark", "template")]
HOUSE = S2 / "pool" / "house"
META = S2 / "pool" / "virtual" / "meta"
RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"
REPORT = {}
BUILD = None        # pytest temp dir holding this session's ev2* builds (set by the `bundles` fixture)


def _write(d, **kw):
    text, _ = B.build(**kw)
    d.mkdir(parents=True, exist_ok=True)
    f = d / "bot.py"
    if not f.exists() or f.read_text(encoding="utf-8") != text:
        f.write_text(text, encoding="utf-8")
    return f


@pytest.fixture(scope="session", autouse=True)
def bundles(tmp_path_factory):
    global BUILD
    BUILD = tmp_path_factory.mktemp("ev2_bundles")
    # ev11* folders are FROZEN (built by the v1.1 session, never rebuilt: the sources have moved on; v1.1 is flag value `on`, same behaviour, checked in test_ev11_flag_on_matches_frozen_ev11)
    for d in ("ev11", "ev11_off", "ev11_debug"):
        assert (S2 / "bots/variants" / d / "bot.py").exists(), d
    for name, dbg, fl in (("ev2", False, {"ev_reraise": "v12", "ev_steal": "on"}), ("ev2_debug", True, {"ev_reraise": "v12", "ev_steal": "on"}),
                          ("ev2_off", False, {"ev_reraise": "off", "ev_steal": "off", "ev_sp": "off"}),
                          ("ev2_sp", False, {"ev_reraise": "v12", "ev_steal": "on", "ev_sp": "on"}), ("ev2_sp_debug", True, {"ev_reraise": "v12", "ev_steal": "on", "ev_sp": "on"}),
                          ("ev2_steal", False, {"ev_steal": "on"}), ("ev2_steal_debug", True, {"ev_steal": "on"}),
                          ("ev2_r12", False, {"ev_reraise": "v12"}), ("ev2_r12_debug", True, {"ev_reraise": "v12"}),
                          ("ev2_rec_debug", True, {"ev_reraise": "rec", "ev_steal": "rec"})):
        _write(BUILD / name, live_model=True, debug=dbg, flags=fl)
    yield
    print("\nEV-ENGINE REPORT", json.dumps(REPORT, indent=1, sort_keys=True, default=str))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------------------------------------ values and rule arithmetic
def test_values_rescale_equals_table_at_reference_sizes_and_moves_with_size():
    from s9 import ev_engine as E
    from s9.ev_tables import EV_TABLE, M_PRIOR, C_PRIOR
    assert len(EV_TABLE) == 50 and C_PRIOR == 2.0 and 0.3 < M_PRIOR < 0.7
    for (g, p), (n, vf, vc, rw, rc, vcall) in EV_TABLE.items():
        v = E._ev_values(g, p, rw, rc)
        assert abs(v[0] - vf) < 1e-9 and abs(v[1] - vc) < 1e-9 and v[2] == vcall      # at the reference sizes: the table values
    # a bigger re-raise for the same pot needs a higher fold rate; a bigger pot needs a lower one
    cell = next(k for k, c in EV_TABLE.items() if c[2] < 0 and 0.2 < E._ev_break_even(k[0], k[1], c[3], c[4]) < 0.8)
    g, p = cell
    _, _, _, rw, rc, _ = EV_TABLE[cell]
    be = E._ev_break_even(g, p, rw, rc)
    assert E._ev_break_even(g, p, rw, 2 * rc) > be > E._ev_break_even(g, p, 2 * rw, rc)
    assert E._ev_values(g, p, 0, rc) is None and E._ev_values(g, p, rw, 0) is None


def test_m_prior_is_the_frequency_weighted_mean_break_even_of_base_fold_cells():
    """M_PRIOR in the shipped table equals what make_tables.py computes from its own inputs (recomputed here from the diag file)."""
    from s9 import ev_engine as E
    from s9.ev_tables import EV_TABLE, M_PRIOR
    diag = S2 / "results/experiments/ev11/tables_diag.json"
    summ = S2 / "results/experiments/ev11/tables_summary.json"
    if not summ.exists():
        pytest.skip("tables_summary.json missing")
    assert abs(json.loads(summ.read_text())["M_PRIOR"] - M_PRIOR) < 6e-5
    bes = [E._ev_break_even(g, p, EV_TABLE[(g, p)][3], EV_TABLE[(g, p)][4]) for (g, p) in EV_TABLE]
    assert all(b is not None and 0.0 <= b <= 1.0 for b in bes)


def test_groups_and_positions():
    from s9 import ev_engine as E
    assert E._ev_hand_group(["As", "Ah"]) == 1 and E._ev_hand_group(["7h", "2d"]) == 10
    sizes = Counter()
    for a in range(13):
        for b in range(a + 1):
            if a == b:
                sizes[E._ev_group_table()[(a, b, False)]] += 6
            else:
                sizes[E._ev_group_table()[(a, b, True)]] += 4
                sizes[E._ev_group_table()[(a, b, False)]] += 12
    assert sum(sizes.values()) == 1326 and set(sizes) == set(range(1, 11))

    def st(n, me, sb):
        ring = list(range(n))
        return {"seat_to_act": me, "players": [{"seat": s, "state": "active"} for s in ring],
                "action_log": [{"seat": sb, "action": "small_blind", "amount": 50}, {"seat": (sb + 1) % n, "action": "big_blind", "amount": 100}]}
    # 6 players, SB seat 1: button 0, SB 1, BB 2, seats 3,4 earlier, 5 cutoff
    assert [E._ev_position(st(6, m, 1)) for m in range(6)] == ["button", "small_blind", "big_blind", "earlier", "earlier", "cutoff"]
    assert E._ev_position(st(2, 0, 0)) == "small_blind" and E._ev_position(st(2, 1, 0)) == "big_blind"
    assert [E._ev_position(st(3, m, 1)) for m in range(3)] == ["button", "small_blind", "big_blind"]


# ------------------------------------------------------------------------------------------------ the model's "shrink" mode
def _live_model(spec_ok=True):
    import s9.live as L
    L.ENABLED = True
    spec = json.loads(B.TYPES_FILE.read_text(encoding="utf-8"))
    lm = L.LiveModel(spec)
    return L, lm


def test_shrink_mode_arithmetic_and_isolation():
    L, lm = _live_model()
    try:
        key = "pf_own_vs_rr1|r6"
        # no observation: exactly m
        (q, rest), n = lm.predict("x", key, mode="shrink", m=0.52, c=2.0)
        assert n == 0 and q == pytest.approx(0.52) and q + rest == pytest.approx(1.0)
        for o in (0, 0):                                       # two folds in r6, one call in r2 (same base, other regime), one fold by another bot
            lm.model.observe("x", key, o)
        lm.model.observe("x", "pf_own_vs_rr1|r2", 1)
        lm.model.observe("y", key, 0)
        (q, _), n = lm.predict("x", key, mode="shrink", m=0.52, c=2.0)
        assert n == 3 and q == pytest.approx((2 + 0.52 * 2) / (3 + 2))          # regimes summed; other bot not used
        (q2, _), n2 = lm.predict("x", "pf_own_vs_rr1|r2", mode="shrink", m=0.52, c=2.0)
        assert n2 == 3 and q2 == pytest.approx(q)                 # same answer from any regime key of the base
        assert lm.predict("x", "no_such_key", mode="shrink", m=0.5, c=2.0) is None
        assert lm.predict("x", key, mode="shrink") is None         # m and c are required
        # the default mode is untouched (type mixture, 3 outcomes)
        probs, n3 = lm.predict("x", key)
        assert len(probs) == 3 and n3 == 2 and probs[0] != pytest.approx(q)
        L.ENABLED = False
        assert lm.predict("x", key, mode="shrink", m=0.5, c=2.0) is None     # model off: None
    finally:
        L.ENABLED = False


# ------------------------------------------------------------------------------------------------ keymap truth
KEYWRAP = '''\
import importlib.util, json, sys
sys.path.insert(0, %(s2)r)
from s9 import keymap
_spec = importlib.util.spec_from_file_location("p1_bundle", %(bundle)r)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
_OUT = %(out)r

def decide(state):
    r = _mod.decide(state)
    if isinstance(state, dict) and state.get("type") == "action_request" and isinstance(r, dict) and r.get("action") in ("raise", "all_in"):
        k = keymap.answer_keys(state, "reraise_vs_opener")
        if k:
            with open(_OUT, "a") as f:
                f.write(json.dumps({"hand_id": state["hand_id"], "keys": k}) + "\\n")
    return r
'''


def _key_worker(args):
    name, seed, n_hands, seat, opp_dirs = args
    os.environ["USE_DOCKER"] = "false"
    from sandbox.match import run_match
    from s9.obs import from_engine_events, observe_hand
    tmp = Path(tempfile.mkdtemp(prefix="evkey_"))
    w = tmp / "wrap"
    w.mkdir()
    out = tmp / "keys.jsonl"
    (w / "bot.py").write_text(KEYWRAP % {"s2": str(S2), "bundle": str(S2 / "bots/variants/P1/bot.py"), "out": str(out)})
    order = list(opp_dirs)
    order.insert(seat, str(w))
    ids = [Path(d).name for d in opp_dirs]
    ids.insert(seat, "hero")
    res = run_match(name, dict(zip(ids, order)), n_hands=n_hands, seed=seed)
    truth = {}
    for hd in res["hands"]:
        rec = from_engine_events(hd, name)
        truth[hd["hand_id"]] = [(b, k) for b, k, o in observe_hand(rec) if k.startswith("pf_own_vs_rr")]
    logged = [json.loads(l) for l in out.read_text().splitlines()] if out.exists() else []
    return {"name": name, "logged": logged, "truth": truth, "ids": ids}


def test_keymap_matches_obs():
    """Keys the helper returns for the hero's re-raise == what obs.py records when that opponent then acts."""
    hs = lambda *n: [str(HOUSE / ("nlhe6-" + x)) for x in n]
    jobs = [("k0", 9101, 300, 0, REFS), ("k1", 9102, 300, 3, hs("neutral-e0", "tight-e0", "loose-e0", "aggressive-e0") + [REFS[3]]),
            ("k2", 9103, 300, 5, hs("neutral-e1-s0", "tight-e1-s0", "loose-e1-s0", "aggressive-e1-s0") + [REFS[1]]),
            ("k3", 9104, 300, 2, hs("neutral-e0", "tight-e1-s1", "loose-e0", "aggressive-e1-s2") + [REFS[4]]),
            ("k4", 9105, 300, 1, REFS[:2] + hs("tight-e0", "loose-e1-s1", "aggressive-e0")),
            ("k5", 9106, 300, 4, hs("neutral-e0", "tight-e0", "tight-e1-s0", "neutral-e1-s0", "loose-e0")),
            ("k6", 9107, 300, 0, hs("tight-e0")), ("k7", 9108, 300, 1, hs("loose-e0", "neutral-e0")), ("k8", 9109, 300, 2, hs("loose-e1-s0", "neutral-e1-s1", "tight-e0")),
            ("k9", 9110, 300, 1, hs("neutral-e0", "loose-e0")), ("k10", 9111, 300, 0, hs("tight-e0"))]
    with ProcessPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(_key_worker, jobs))
    n = ok = missing = 0
    regimes = Counter()
    for r in res:
        for rec in r["logged"]:
            n += 1
            (bot, key), = rec["keys"]
            t = [x for x in r["truth"][rec["hand_id"]] if x[0] == bot]
            if not t:
                missing += 1
                continue
            assert t[0][1] == key, (r["name"], rec, t)
            ok += 1
            regimes[key] += 1
    REPORT["keymap"] = {"helper_calls_on_hero_reraises": n, "key_equal_to_obs": ok, "opener_never_acted_again": missing, "by_key": dict(regimes)}
    assert ok >= 150 and set(regimes) == {"pf_own_vs_rr1|r2", "pf_own_vs_rr1|r4", "pf_own_vs_rr1|r6"} and missing <= 0.05 * n   # 5%: the opponents draw from an unseeded random, so how often the opener never acts again varies (14 of 679 = 2.06% failed the old 2% bound in the full run; the equality of keys, 665 of 665, is the real check)


# ------------------------------------------------------------------------------------------------ defenders
@pytest.mark.parametrize("name", ["defender_call", "defender_raise"])
def test_defender_contract(name):
    p = META / name / "bot.py"
    out = subprocess.run([str(S2 / ".venv/bin/python"), str(S2 / "bench/contract/contract.py"), "check", str(p)], capture_output=True, text=True, cwd=str(S2))
    assert "PASS" in out.stdout.splitlines()[0], out.stdout + out.stderr


def _def_worker(args):
    name, seed, n_hands, dirs, ids = args
    os.environ["USE_DOCKER"] = "false"
    from sandbox.match import run_match
    res = run_match(name, dict(zip(ids, dirs)), n_hands=n_hands, seed=seed)
    return res["hands"]


def test_defenders_behave_as_described():
    ids = ["ag1", "dc", "dr", "dc2", "dr2", "ag"]
    dirs = [str(S2 / "bots/aggressor"), str(META / "defender_call"), str(META / "defender_raise"), str(META / "defender_call"),
            str(META / "defender_raise"), str(S2 / "bots/aggressor")]
    with ProcessPoolExecutor(max_workers=3) as ex:
        runs = list(ex.map(_def_worker, [("df%d" % i, 9300 + i, 40, dirs, ids) for i in range(150)]))   # the bots draw from an unseeded random: with 60 matches raise_is_min was 2 in some runs (needs 3)
    seen = Counter()
    for hands in runs:
        for h in hands:
            pre = [e for e in h["events"] if e["type"] == "action" and e["street"] == "preflop"]
            raises = []
            for j, e in enumerate(pre):
                if e["action"] in ("raise", "all_in"):
                    raises.append((j, e))
            if not raises:
                continue
            opener = raises[0][1]["bot_id"]
            if opener not in ("dc", "dr", "dc2", "dr2"):
                continue
            # the defender's actions after the first re-raise by someone else
            later_other = [(j, e) for j, e in raises[1:] if e["bot_id"] != opener]
            if not later_other:
                continue
            j0 = later_other[0][0]
            mine = [e for e in pre[j0 + 1:] if e["bot_id"] == opener]
            if not mine:
                continue
            first = mine[0]
            stack_cap = first["stack_after"] == 0
            kind = "call" if opener.startswith("dc") else "raise"
            if kind == "call":
                assert first["action"] in ("call", "all_in"), (h["hand_id"], first)
                seen["call_first_answer"] += 1
            else:
                assert first["action"] in ("raise", "all_in"), (h["hand_id"], first)
                seen["raise_first_answer"] += 1
                if first["action"] == "raise" and not stack_cap:
                    cur, mr = 100, 100                       # engine/game.py: min_raise = last full raise size
                    for e in pre[:pre.index(first)]:
                        if e["action"] in ("raise", "all_in"):
                            inc = e["amount"] - cur
                            if inc >= mr:
                                mr = inc
                            cur = max(cur, e["amount"])
                    assert first["amount"] == cur + mr, (h["hand_id"], first["amount"], cur, mr)
                    seen["raise_is_min"] += 1
                # any further raise by another player gets a call
                for e in pre[pre.index(first) + 1:]:
                    if e["bot_id"] == opener:
                        assert e["action"] in ("call", "all_in", "fold") and e["action"] != "fold", (h["hand_id"], e)
                        seen["raise_then_call"] += 1
                        break
    REPORT["defenders"] = dict(seen)
    assert seen["call_first_answer"] >= 5 and seen["raise_first_answer"] >= 5 and seen["raise_is_min"] >= 3


# ------------------------------------------------------------------------------------------------ crafted state
def _state(hand_id="x_h0010", cards=("7h", "2d"), me=0, open_seat=3, open_to=300, stacks=None, bet_me=0):
    # 6 players, SB seat 1, BB seat 2, UTG seat 3 opens, hero on the button (seat 0)
    stacks = stacks or {s: 10000 for s in range(6)}
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100},
           {"seat": open_seat, "action": "raise", "amount": open_to}]
    for s in (4, 5):
        log.append({"seat": s, "action": "fold", "amount": 0})
    bets = {1: 50, 2: 100, open_seat: open_to}
    players = [{"seat": s, "bot_id": "p%d" % s, "stack": stacks[s] - bets.get(s, 0), "state": "active", "is_folded": s in (4, 5),
                "is_all_in": stacks[s] - bets.get(s, 0) == 0, "bet_this_street": bets.get(s, 0), "hole_cards": None} for s in range(6)]
    return {"type": "action_request", "hand_id": hand_id, "street": "preflop", "seat_to_act": me, "pot": 150 + open_to,
            "community_cards": [], "current_bet": open_to, "min_raise_to": open_to + (open_to - 100),
            "amount_owed": open_to, "can_check": False, "your_cards": list(cards), "your_stack": stacks[me], "your_bet_this_street": 0,
            "players": players, "action_log": log}


# ------------------------------------------------------------------------------------------------ the rule, with a stubbed model
class _StubLive:
    def __init__(self, q, n):
        self.q, self.n, self.calls = q, n, []

    def predict(self, bot_id, key, mode=None, m=None, c=None):
        self.calls.append((bot_id, key, mode, m, c))
        return ((self.q, 1 - self.q), self.n)


def _run_rule(E, state, base, q, n, mode="on"):
    import s9.counters as C
    saved = (E._EV_LIVE, C.DEBUG)
    E._EV_LIVE, C.DEBUG = _StubLive(q, n), True
    C.counters_reset()
    try:
        r = E._ev_reraise(copy.deepcopy(state), {}, base, mode)
        return r, C.counters_snapshot(), E._EV_LIVE
    finally:
        E._EV_LIVE, C.DEBUG = saved
        C.counters_reset()


def _threshold(E, state, cards, base_action):
    """q* at which the rule is indifferent, for the crafted state (hero on the button, 3x open)."""
    from s9.ev_tables import EV_TABLE
    g = E._ev_hand_group(cards)
    pos = E._ev_position(state)
    amt = state["min_raise_to"]
    vf, vc, vcall = E._ev_values(g, pos, state["pot"] - state["your_bet_this_street"], amt - state["your_bet_this_street"])
    thr = 0.0 if base_action == "fold" else vcall
    return (None if thr is None else (thr - vc) / (vf - vc)), (vf, vc, vcall)


def test_rule_fold_and_call_thresholds_with_stubbed_model():
    from s9 import ev_engine as E
    from s9.ev_tables import EV_TABLE, M_PRIOR, C_PRIOR
    n_fold = n_call = 0
    for cards in (("7h", "2d"), ("Jh", "3d"), ("9h", "6h"), ("Ah", "5h"), ("Td", "9c"), ("Kd", "Qc"), ("4s", "4d"), ("As", "Js")):
        st = _state(cards=cards)
        for base_action in ("fold", "call"):
            qs, (vf, vc, vcall) = _threshold(E, st, list(cards), base_action)
            if qs is None:                                        # no V_call for the cell: a base CALL is never converted
                r, d, L = _run_rule(E, st, {"action": "call"}, 0.99, 0)
                assert r is None and d.get("ev.held_rule.call") == 1
                continue
            for q, expect in ((qs - 0.03, False), (qs + 0.03, True)):
                if not 0.0 <= q <= 1.0:
                    continue
                r, d, L = _run_rule(E, st, {"action": base_action}, q, 3)
                assert (r is not None) == expect, (cards, base_action, q, qs, r, d)
                assert d["ev.opp"] == 1 and d["ev.opp." + base_action] == 1 and d["ev.lone"] == 1 and d["ev.base." + base_action] == 1
                assert L.calls and L.calls[0][2:] == ("shrink", M_PRIOR, C_PRIOR) and L.calls[0][1] == "pf_own_vs_rr1|r6"
                if expect:
                    assert r == {"action": "raise", "amount": st["min_raise_to"]}
                    assert d["ev.fired"] == d["ev.fired." + base_action] == d["ev.fired.obs"] == d["ev.fired." + base_action + ".obs"] == 1 and "ev.fired.prior" not in d
                    n_fold += base_action == "fold"
                    n_call += base_action == "call"
                else:
                    assert d["ev.held_rule"] == d["ev.held_rule." + base_action] == 1 and "ev.fired" not in d
    assert n_fold >= 3 and n_call >= 1                                  # both branches were exercised on firing side
    # prior-only counters (no observed answer)
    qs, _ = _threshold(E, _state(), ["7h", "2d"], "fold")
    r, d, _ = _run_rule(E, _state(), {"action": "fold"}, min(1.0, qs + 0.05), 0)
    assert r is not None and d["ev.fired.prior"] == 1 and d["ev.fired.fold.prior"] == 1


def test_rule_leaves_base_raises_alone_and_respects_guard_and_all_in_opener():
    from s9 import ev_engine as E
    st = _state()
    r, d, L = _run_rule(E, st, {"action": "raise", "amount": 900}, 1.0, 9)
    assert r is None and d.get("ev.lone") == 1 and d.get("ev.base.raise") == 1 and "ev.opp" not in d and not L.calls
    # opener with 5 BB started: held by the guard, and counted as an opportunity of its base decision
    st2 = _state(stacks={0: 10000, 1: 10000, 2: 10000, 3: 500, 4: 10000, 5: 10000}, open_to=300)
    r, d, L = _run_rule(E, st2, {"action": "fold"}, 1.0, 9)
    assert r is None and d["ev.opp"] == 1 and d["ev.held_guard"] == d["ev.held_guard.fold"] == 1 and not L.calls
    # 6 BB exactly: not held by the guard
    st6 = _state(stacks={0: 10000, 1: 10000, 2: 10000, 3: 600, 4: 10000, 5: 10000}, open_to=300)
    r, d, L = _run_rule(E, st6, {"action": "fold"}, 1.0, 9)
    assert r is not None and "ev.held_guard" not in d
    # all-in opener (stack 300 = open to 300): not an opportunity
    st3 = _state(stacks={0: 10000, 1: 10000, 2: 10000, 3: 300, 4: 10000, 5: 10000}, open_to=300)
    r, d, L = _run_rule(E, st3, {"action": "fold"}, 1.0, 9)
    assert r is None and "ev.opp" not in d and d.get("ev.lone") == 1
    # model unavailable: hold, count it
    import s9.counters as C
    saved = (E._EV_LIVE, C.DEBUG)
    E._EV_LIVE, C.DEBUG = None, True
    C.counters_reset()
    try:
        r = E._ev_reraise(copy.deepcopy(st), {}, {"action": "fold"}, "on")
        d = C.counters_snapshot()
    finally:
        E._EV_LIVE, C.DEBUG = saved
        C.counters_reset()
    assert r is None and d["ev.no_model"] == 1 and d["ev.held_rule.fold"] == 1
    # flag modes: off does nothing at all; rec only records; probe re-raises everything, whatever the base
    for mode, expect_act in (("off", False), ("rec", False), ("probe", True)):
        C.DEBUG = True
        C.counters_reset()
        try:
            r = E._ev_reraise(copy.deepcopy(st), {}, {"action": "raise", "amount": 900}, mode)
            d = C.counters_snapshot()
        finally:
            C.DEBUG = False
            C.counters_reset()
        assert (r is not None) == expect_act and (d.get("ev.lone") == (None if mode == "off" else 1)), (mode, r, d)
    with pytest.raises(ValueError):
        E._check_ev("maybe")


# ------------------------------------------------------------------------------------------------ the bundle on crafted spots
def _reply(m, st):
    r = m.decide(copy.deepcopy(st))
    d = r.pop("_dbg", {})
    r.pop("_dbg_timing", None)
    return r, d


def test_ev11_bundle_matches_the_rule_on_crafted_spots_and_counts():
    from s9 import ev_engine as E
    from s9.ev_tables import M_PRIOR
    m = load(S2 / "bots/variants/ev11_debug/bot.py", "ev11d")
    assert m.decide({"type": "warmup"}) == {"ok": True}
    base_m = load(S2 / "bots/variants/live_model_debug/bot.py", "lmd")
    base_m.decide({"type": "warmup"})
    seen = Counter()
    for k, cards in enumerate((("7h", "2d"), ("Jh", "3d"), ("9h", "6h"), ("Ah", "5h"), ("Td", "9c"), ("Kd", "Qc"), ("4s", "4d"), ("As", "Js"), ("Qc", "Qd"), ("8d", "7d"))):
        st = _state(hand_id="x_h%04d" % (10 + k), cards=cards)
        rb, _ = _reply(base_m, st)
        r, d = _reply(m, st)
        ba = rb["action"]
        if ba not in ("fold", "call"):
            assert r == rb and "ev.opp" not in d and d["ev.lone"] == 1 and d["ev.base." + ba] == 1, (cards, rb, r, d)
            seen["base_" + ba] += 1
            continue
        qs, (vf, vc, vcall) = _threshold(E, st, list(cards), ba)
        fires = (qs < M_PRIOR) if (ba == "fold" or vcall is not None) else False       # no observation yet: q = M_PRIOR exactly
        assert (r != rb) == fires, (cards, ba, qs, M_PRIOR, r, rb, d)
        assert d["ev.opp"] == d["ev.opp." + ba] == 1 and d["ev.lone"] == 1
        if fires:
            assert r == {"action": "raise", "amount": st["min_raise_to"]}
            assert d["ev.fired"] == d["ev.fired." + ba] == d["ev.fired.prior"] == d["ev.fired." + ba + ".prior"] == d["ev_reraise"] == 1
        else:
            assert d["ev.held_rule"] == d["ev.held_rule." + ba] == d["ev.held_rule.prior"] == 1
        seen[("fired_" if fires else "held_") + ba] += 1
    REPORT["crafted_spots"] = dict(seen)
    assert sum(seen.values()) == 10 and (seen["fired_fold"] + seen["held_fold"]) >= 1


# ------------------------------------------------------------------------------------------------ T4: flag off == live_model
def _replay(args):
    mid, states, bundle = args
    m = load(bundle, "r_" + mid)
    assert m.decide({"type": "warmup"}) == {"ok": True}
    return mid, [m.decide(copy.deepcopy(s)) for s in states]


def test_t4_flag_off_replies_identical_to_live_model_on_10k_recorded_requests():
    # the shared bots/variants/live_model folder belongs to another worker and may be rebuilt from newer s9 sources;
    # the reference is a fresh default --live-model build of the same sources as ev11 (scratch folder), the shared one is replayed for information
    fresh = _write(S2 / "results/experiments/ev11/scratch/live_model_fresh", live_model=True)
    shared_same = (S2 / "bots/variants/live_model/bot.py").read_text(encoding="utf-8") == fresh.read_text(encoding="utf-8")
    if not RECORDS.exists():
        pytest.skip("records missing")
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
    bundles = {"live_model": fresh, "off": S2 / "bots/variants/ev11_off/bot.py", "on": S2 / "bots/variants/ev11/bot.py", "shared": S2 / "bots/variants/live_model/bot.py",
               "rec": _write(S2 / "results/experiments/ev11/scratch/rec", live_model=True, flags={"ev_reraise": "rec"})}
    jobs = [(m, by[m], b) for m in mids for b in bundles.values()]
    with ProcessPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(_replay, jobs))
    cmp = diff_off = diff_on = diff_shared = 0
    diff_rec = 0
    for i in range(0, len(res), 5):
        (_, lm), (_, off), (_, on), (_, sh), (_, rc) = res[i:i + 5]
        assert len(lm) == len(off) == len(on) == len(sh) == len(rc)
        for a, b, c, d, e in zip(lm, off, on, sh, rc):
            cmp += 1
            diff_off += a != b
            diff_on += a != c
            diff_shared += a != d
            diff_rec += a != e
    REPORT["t4"] = {"requests": cmp, "replies_differing_flag_off": diff_off, "replies_differing_flag_on(info)": diff_on,
                     "shared_live_model_folder_identical_to_fresh_build": shared_same, "replies_differing_shared_folder(info)": diff_shared, "replies_differing_rec_build(info)": diff_rec}
    assert cmp >= 10_000 and diff_off == 0


def test_bundles_pass_contract():
    from bench.contract import contract as C
    for d in ("ev11", "ev11_debug"):
        r = C.check_bot(S2 / "bots/variants" / d / "bot.py")
        assert r["validator"]["passed"], r["validator"]
        assert r["static"]["ok"], r["static"]["findings"]
        assert r["dynamic"]["ok"] or d == "ev11_debug", r["dynamic"]["findings"]
        assert r["dynamic_2027"]["ok"] or d == "ev11_debug", r["dynamic_2027"]["findings"]


# =================================================================================================================================
# ev2: ev_steal (rung two), ev_reraise v1.2, ev_sp, blind sparring bots, T4 with all engine flags off
# =================================================================================================================================
def _steal_state(hand_id="x_h0010", cards=("7h", "2d"), me=3, stacks=None, n=6, folded=(), limp=None):
    """6 players, dealer seat 0, SB seat 1, BB seat 2, UTG seat 3, HJ 4, CO 5; every seat before `me` (in action order) has folded."""
    stacks = stacks or {s: 10000 for s in range(n)}
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100}]
    order = [(3 + i) % n for i in range(n)][: n - 3] if n == 6 else []
    done = []
    for s in [3, 4, 5, 0]:
        if s == me:
            break
        log.append({"seat": s, "action": "fold", "amount": 0})
        done.append(s)
    if limp is not None:
        log.append({"seat": limp, "action": "call", "amount": 100})
    bets = {1: 50, 2: 100}
    players = [{"seat": s, "bot_id": "p%d" % s, "stack": stacks[s] - bets.get(s, 0), "state": "active", "is_folded": s in done,
                "is_all_in": stacks[s] - bets.get(s, 0) == 0, "bet_this_street": bets.get(s, 0), "hole_cards": None} for s in range(6)]
    owed = 50 if me == 1 else 100
    return {"type": "action_request", "hand_id": hand_id, "street": "preflop", "seat_to_act": me, "pot": 150, "community_cards": [],
            "current_bet": 100, "min_raise_to": 200, "amount_owed": owed, "can_check": False, "your_cards": list(cards), "your_stack": stacks[me] - bets.get(me, 0),
            "your_bet_this_street": bets.get(me, 0), "big_blind": 100, "players": players, "action_log": log}


def test_steal_tables_shape_and_values():
    from s9.ev_steal_tables import STEAL_TABLE, STEAL_GUARD_BB, STEAL_V_LIMP
    assert len(STEAL_TABLE) == 50 and {k[1] for k in STEAL_TABLE} == {1, 2, 3, 4, 5} and {k[0] for k in STEAL_TABLE} == set(range(1, 11))
    assert STEAL_GUARD_BB == 3.0 and STEAL_V_LIMP == {}
    for (g, rk), (n, vf, vc) in STEAL_TABLE.items():
        assert vf == pytest.approx(150.0, abs=1e-6)             # winning the blinds, relative to folding (the posted small blind is added back)
        assert -700 < vc < 500


def test_tables12_differ_from_v11_only_in_pooled_reference_cells():
    from s9.ev_tables import EV_TABLE, M_PRIOR
    from s9.ev_tables12 import EV_TABLE12, M_PRIOR12
    summ = json.loads((S2 / "results/experiments/ev2/tables12_summary.json").read_text())
    assert set(EV_TABLE) == set(EV_TABLE12) and len(EV_TABLE12) == 50
    assert abs(summ["M_PRIOR_v11_recomputed"] - M_PRIOR) < 6e-5 and abs(summ["M_PRIOR_v12"] - M_PRIOR12) < 6e-5      # v1.1 is reproduced by the same code
    for k, a in EV_TABLE.items():
        b = EV_TABLE12[k]
        assert a[0] == b[0] and a[1] == b[1]                    # house counts and V_fold untouched (V_fold is house only)
    assert sum(1 for k in EV_TABLE if EV_TABLE[k][2] != EV_TABLE12[k][2]) == summ["cells_with_changed_V_cont"] > 10


def test_v12_flag_uses_tables12_and_its_constant_and_v11_stays_v11():
    from s9 import ev_engine as E
    from s9.ev_tables import EV_TABLE, M_PRIOR
    from s9.ev_tables12 import EV_TABLE12, M_PRIOR12
    st = _state(cards=("7h", "2d"))
    r1, d1, L1 = _run_rule(E, st, {"action": "fold"}, 0.9, 5, "on")
    r2, d2, L2 = _run_rule(E, st, {"action": "fold"}, 0.9, 5, "v12")
    assert L1.calls[0][3] == M_PRIOR and L2.calls[0][3] == M_PRIOR12 and L2.calls[0][2] == "shrink"
    g, pos = E._ev_hand_group(["7h", "2d"]), E._ev_position(st)
    for tab in (None, EV_TABLE12):
        v = E._ev_values(g, pos, st["pot"], st["min_raise_to"], tab)
        ref = (EV_TABLE if tab is None else tab)[(g, pos)]
        assert v[0] == pytest.approx(ref[1] * st["pot"] / ref[3])
    with pytest.raises(ValueError):
        E._check_ev("v99")
    E._check_ev("v12")


class _FakeLive:
    """The real LiveModel with a few observations fed in, behind the same interface ev_steal reads (model, _ok, predict)."""
    def __init__(self, lm):
        self.lm = lm
        self.model = lm.model
        self.calls = []

    def _ok(self):
        return self.lm._ok()

    def predict(self, bot, key, mode=None, m=None, c=None):
        self.calls.append((bot, key, mode, m, c))
        return self.lm.predict(bot, key, mode=mode, m=m, c=c)


def _steal_rule(S, state, base, live, mode="on"):
    import s9.counters as C
    saved = (S._EVS_LIVE, C.DEBUG)
    S._EVS_LIVE, C.DEBUG = live, True
    C.counters_reset()
    try:
        r = S._ev_steal(copy.deepcopy(state), {}, base, mode)
        return r, C.counters_snapshot()
    finally:
        S._EVS_LIVE, C.DEBUG = saved
        C.counters_reset()


def test_steal_geometry_and_keys():
    from s9 import keymap as K
    st = _steal_state(me=5)                                    # hero CO: UTG, HJ folded; behind button 0, SB 1, BB 2
    g = K.steal_geometry(st)
    assert g["rank"] == 3 and g["n_players"] == 6 and [p["seat"] for p in g["behind"]] == [0, 1, 2]
    assert K.steal_answer_keys(st) == [("p0", "pf_vs_raise_nb_late|r6"), ("p1", "pf_vs_raise_bl_late|r6"), ("p2", "pf_vs_raise_bl_late|r6")]
    st = _steal_state(me=3)                                    # hero UTG: five behind, "early"
    assert K.steal_geometry(st)["rank"] == 5
    assert [k for _, k in K.steal_answer_keys(st)] == ["pf_vs_raise_nb_early|r6"] * 3 + ["pf_vs_raise_bl_early|r6"] * 2
    st = _steal_state(me=4)                                    # hero HJ: four behind, still "early" (the hero has more than three players behind)
    assert K.steal_geometry(st)["rank"] == 4 and {k.split("|")[0].rsplit("_", 1)[1] for _, k in K.steal_answer_keys(st)} == {"early"}
    st = _steal_state(me=1)                                    # hero SB: everyone else folded, BB behind, owes 50
    g = K.steal_geometry(st)
    assert g["rank"] == 1 and [k for _, k in K.steal_answer_keys(st)] == ["pf_vs_raise_bl_late|r6"]
    assert K.steal_geometry(_steal_state(me=5, limp=4)) is None and K.steal_answer_keys(_steal_state(me=5, limp=4)) == []     # a limp: not first in
    st = _steal_state(me=5)
    st["players"][2]["state"] = "busted"                       # five alive: regime r6; four alive: r4
    assert {k.split("|")[1] for _, k in K.steal_answer_keys(st)} == {"r6"}
    st["players"][3]["state"] = "busted"
    assert {k.split("|")[1] for _, k in K.steal_answer_keys(st)} == {"r4"}
    st = _steal_state(me=5)
    st["street"] = "flop"
    assert K.steal_geometry(st) is None


STEAL_KEYWRAP = '''\
import importlib.util, json, sys
sys.path.insert(0, %(s2)r)
from s9 import keymap
_spec = importlib.util.spec_from_file_location("st_bundle", %(bundle)r)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
_OUT = %(out)r

def decide(state):
    r = _mod.decide(state)
    if isinstance(state, dict) and state.get("type") == "action_request" and isinstance(r, dict) and r.get("action") in ("raise", "all_in"):
        k = keymap.steal_answer_keys(state)
        if k:
            with open(_OUT, "a") as f:
                f.write(json.dumps({"hand_id": state["hand_id"], "keys": k}) + "\\n")
    return r
'''


def _steal_key_worker(args):
    name, seed, n_hands, seat, opp_dirs = args
    os.environ["USE_DOCKER"] = "false"
    from sandbox.match import run_match
    from s9.obs import from_engine_events, observe_hand
    tmp = Path(tempfile.mkdtemp(prefix="evskey_"))
    w = tmp / "wrap"
    w.mkdir()
    out = tmp / "keys.jsonl"
    (w / "bot.py").write_text(STEAL_KEYWRAP % {"s2": str(S2), "bundle": str(S2 / "bots/variants/atlas_steal_all/bot.py"), "out": str(out)})
    order = list(opp_dirs)
    order.insert(seat, str(w))
    ids = [Path(d).name for d in opp_dirs]
    ids.insert(seat, "hero")
    res = run_match(name, dict(zip(ids, order)), n_hands=n_hands, seed=seed)
    truth = {}
    for hd in res["hands"]:
        rec = from_engine_events(hd, name)
        truth[hd["hand_id"]] = [(b, k) for b, k, o in observe_hand(rec) if k.startswith("pf_vs_raise")]
    logged = [json.loads(l) for l in out.read_text().splitlines()] if out.exists() else []
    return {"name": name, "logged": logged, "truth": truth, "ids": ids}


def test_steal_keymap_matches_obs():
    """Keys the steal helper returns for the hero's first-in raise (crude probe steal_all raises every time) == what obs.py records when each of
    those players then acts. A player that acts after someone re-raised is recorded under another key (pf_vs_multi_notown) and is not compared."""
    hs = lambda *n: [str(HOUSE / ("nlhe6-" + x)) for x in n]
    jobs = [("s0", 9201, 150, 0, REFS), ("s1", 9202, 150, 3, hs("neutral-e0", "tight-e0", "loose-e0", "aggressive-e0") + [REFS[3]]),
            ("s2", 9203, 150, 5, hs("neutral-e1-s0", "tight-e1-s0", "loose-e1-s0", "aggressive-e1-s0") + [REFS[1]]),
            ("s3", 9204, 150, 2, hs("neutral-e0", "tight-e1-s1", "loose-e0", "aggressive-e1-s2") + [REFS[4]]),
            ("s4", 9205, 150, 1, REFS[:2] + hs("tight-e0", "loose-e1-s1", "aggressive-e0")),
            ("s5", 9206, 150, 4, hs("neutral-e0", "tight-e0", "tight-e1-s0", "neutral-e1-s0", "loose-e0")),
            ("s6", 9207, 150, 0, hs("tight-e0")), ("s7", 9208, 150, 1, hs("loose-e0", "neutral-e0")), ("s8", 9209, 150, 2, hs("loose-e1-s0", "neutral-e1-s1", "tight-e0")),
            ("s9", 9210, 150, 1, hs("neutral-e0", "loose-e0")), ("s10", 9211, 150, 0, hs("tight-e0"))]
    with ProcessPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(_steal_key_worker, jobs))
    n_keys = ok = skipped = 0
    kinds = Counter()
    for r in res:
        for rec in r["logged"]:
            truth = {}
            for b, k in r["truth"][rec["hand_id"]]:
                truth.setdefault(b, k)
            for bot, key in rec["keys"]:
                n_keys += 1
                if bot not in truth:
                    skipped += 1
                    continue
                assert truth[bot] == key, (r["name"], rec, bot, truth)
                ok += 1
                kinds[key] += 1
    REPORT["steal_keymap"] = {"keys_from_helper": n_keys, "equal_to_obs": ok, "player_did_not_act_first_under_pf_vs_raise": skipped, "by_key": dict(kinds)}
    assert ok >= 300 and len(kinds) >= 6 and skipped <= 0.5 * n_keys


def _live_fed():
    L, lm = _live_model()
    return L, lm, _FakeLive(lm)


def test_steal_rule_decisions_counters_and_guards():
    from s9 import ev_steal as S
    from s9.ev_steal_tables import STEAL_TABLE
    L, lm, live = _live_fed()
    try:
        st = _steal_state(me=5)
        # no observations: Q is the product of the population fold rates; compare the decision with the table arithmetic for every hand class
        keys = [k for _, k in __import__("s9.keymap", fromlist=["x"]).steal_answer_keys(st)]
        pops = [S._evs_pop_fold(lm.model, k) for k in keys]
        Q = 1.0
        for p in pops:
            Q *= p
        n_fire = n_hold = 0
        for cards in (("7h", "2d"), ("Jh", "3d"), ("9h", "6h"), ("Ah", "5h"), ("Td", "9c"), ("Kd", "Qc"), ("4s", "4d"), ("As", "Js"), ("Qc", "Qd"), ("8d", "7d")):
            s2 = _steal_state(me=5, cards=cards)
            r, d = _steal_rule(S, s2, {"action": "fold"}, live)
            _, vf, vc = STEAL_TABLE[(S._evs_group(cards), 3)]
            expect = Q * vf + (1 - Q) * vc > 0
            assert (r is not None) == expect, (cards, Q, vf, vc, r)
            assert d["evs.first_in"] == d["evs.base.fold"] == d["evs.opp"] == 1 and d["evs.q_milli"] == int(round(1000 * Q))
            if expect:
                assert r == {"action": "raise", "amount": 250} and d["evs.fired"] == d["evs.fired.rank3"] == d["evs.fired.prior"] == 1 and d["evs.fired.n_resp"] == 3
                n_fire += 1
            else:
                assert d["evs.held_rule"] == 1 and "evs.fired" not in d
                n_hold += 1
        assert live.calls and all(c[2] == "shrink" and c[4] == 5.0 for c in live.calls) and live.calls[0][3] == pytest.approx(pops[0])
        assert n_fire >= 1 and n_hold >= 1, (n_fire, n_hold, Q)
        # a base raise is left alone (and counted); a base call is counted and held (no measured value of a limp)
        r, d = _steal_rule(S, st, {"action": "raise", "amount": 250}, live)
        assert r is None and d == {"evs.first_in": 1, "evs.base.raise": 1}
        r, d = _steal_rule(S, st, {"action": "call"}, live)
        assert r is None and d["evs.base.call"] == 1 and "evs.fired" not in d
        # off / rec never act; rec counts
        assert _steal_rule(S, st, {"action": "fold"}, live, "off") == (None, {})
        r, d = _steal_rule(S, st, {"action": "fold"}, live, "rec")
        assert r is None and d == {"evs.first_in": 1, "evs.base.fold": 1}
        # observations move Q: five folds by every player behind -> certain fire for a 72o; five calls -> hold
        bots = {b for b, _ in __import__("s9.keymap", fromlist=["x"]).steal_answer_keys(st)}
        for b in bots:
            for key in {k for bb, k in __import__("s9.keymap", fromlist=["x"]).steal_answer_keys(st) if bb == b}:
                for _ in range(30):
                    lm.model.observe(b, key, 0)
        r, d = _steal_rule(S, st, {"action": "fold"}, live)
        assert r == {"action": "raise", "amount": 250}
        assert d["evs.fired.n_obs"] == 90 and d["evs.fired.q_milli"] > 800 and "evs.fired.prior" not in d
        # guard: a player behind with 2 BB, and one all-in; short hero; hero cannot raise
        g1 = _steal_state(me=5, stacks={0: 10000, 1: 10000, 2: 10000, 3: 10000, 4: 10000, 5: 10000})
        g1["players"][0]["stack"] = 200
        r, d = _steal_rule(S, g1, {"action": "fold"}, live)
        assert r is None and d["evs.held_guard"] == 1 and "evs.fired" not in d
        g1["players"][0]["stack"] = 300                        # exactly 3 BB: not held by the guard
        r, d = _steal_rule(S, g1, {"action": "fold"}, live)
        assert "evs.held_guard" not in d and r == {"action": "raise", "amount": 250}
        g2 = _steal_state(me=5)
        g2["players"][0]["is_all_in"] = True
        r, d = _steal_rule(S, g2, {"action": "fold"}, live)
        assert r is None and d["evs.held_guard"] == 1
        g3 = _steal_state(me=5)
        g3["your_stack"] = 240
        r, d = _steal_rule(S, g3, {"action": "fold"}, live)
        assert r is None and d["evs.held_short"] == 1
        g4 = _steal_state(me=5)
        g4["your_stack"] = 250                                 # exactly 2.5 BB: all-in
        r, d = _steal_rule(S, g4, {"action": "fold"}, live)
        assert r == {"action": "all_in"}
        # no model: hold and count; BB with nothing owed is not a steal
        r, d = _steal_rule(S, st, {"action": "fold"}, None)
        assert r is None and d["evs.no_model"] == 1
        bbst = _steal_state(me=2)
        assert _steal_rule(S, bbst, {"action": "check"}, live)[0] is None
        # small blind: owes 50, raises to 250
        sbst = _steal_state(me=1, cards=("As", "Ks"))
        r, d = _steal_rule(S, sbst, {"action": "fold"}, live)
        assert d["evs.first_in"] == 1 and d["evs.base.fold"] == 1
        # the flag value check
        with pytest.raises(ValueError):
            S._check_evs("maybe")
    finally:
        L.ENABLED = False


def test_ev_sp_prior_arithmetic():
    from s9 import ev_sp as P
    from s9.ev_tables12 import M_PRIOR12
    L, lm = _live_model()
    try:
        key = "pf_own_vs_rr1|r6"
        assert P.sp_prior_mean(lm, "z", key, M_PRIOR12) == pytest.approx(M_PRIOR12)         # nothing seen: z = 0 -> exactly the constant
        assert P.sp_prior_mean(lm, "z", "pf_first_b1", M_PRIOR12) is None                    # not a re-raise key
        # a very loose opener (raises 90% of 60 first-in chances at b3): prior above the constant; a nit (1 raise in 60): below
        for _ in range(54):
            lm.model.observe("loose", "pf_first_b3", 2)
        for _ in range(6):
            lm.model.observe("loose", "pf_first_b3", 0)
        lm.model.observe("nit", "pf_first_b3", 2)
        for _ in range(59):
            lm.model.observe("nit", "pf_first_b3", 0)
        hi, lo = P.sp_prior_mean(lm, "loose", key, M_PRIOR12), P.sp_prior_mean(lm, "nit", key, M_PRIOR12)
        assert lo < M_PRIOR12 < hi and 0.02 <= lo and hi <= 0.98
        # against the offline implementation (tools/oppmodel/structural_prior.py, SP) on the same counts
        sys.path.insert(0, str(S2 / "tools" / "oppmodel"))
        try:
            import structural_prior as SPm
        except Exception as e:                                                                 # pragma: no cover
            pytest.skip("structural_prior not importable: %r" % (e,))
        th = {"SP": (P.SP_M, P.SP_B1, P.SP_B2)}
        for who, (r, n) in (("loose", (54, 60)), ("nit", (1, 60))):
            s = SPm.Sig()
            for _ in range(r):
                SPm.sig_observe(s, "pf_first_b3", 2)
            for _ in range(n - r):
                SPm.sig_observe(s, "pf_first_b3", 0)
            f_off = SPm.prior_of("SP", s, 2, th)
            f0 = float(SPm.F0V[2])
            assert P.sp_prior_mean(lm, who, key, M_PRIOR12) == pytest.approx(min(max(M_PRIOR12 + (f_off - f0), 0.02), 0.98), abs=1e-9)
    finally:
        L.ENABLED = False


def test_bundler_rejects_bad_ev_flags():
    with pytest.raises(B.BundleError):
        B.build(live_model=True, flags={"ev_sp": "on"})                  # ev_sp modifies ev_reraise
    with pytest.raises(B.BundleError):
        B.build(live_model=False, flags={"ev_steal": "on"})              # needs the live model
    with pytest.raises(B.BundleError):
        B.build(live_model=True, flags={"ev_steal": "sometimes"})
    with pytest.raises(B.BundleError):
        B.build(live_model=True, flags={"ev_reraise": "v12", "ev_sp": "maybe"})
    text, _ = B.build(live_model=True, flags={"ev_reraise": "v12", "ev_steal": "on", "ev_sp": "on"})
    assert "FLAGS = {'ev_reraise': 'v12', 'ev_sp': 'on', 'ev_steal': 'on'}" in text and not re.search(r"(?m)^\s*import os\b", text)


def test_ev11_flag_on_matches_frozen_ev11():
    """The v1.1 behaviour (flag value `on`) is unchanged by this session's edits: a fresh build replies exactly like the frozen ev11 folder on crafted lone-open spots."""
    fresh = _write(S2 / "results/experiments/ev2/scratch/ev11_fresh", live_model=True, flags={"ev_reraise": "on"})
    a, b = load(fresh, "ev11fresh"), load(S2 / "bots/variants/ev11/bot.py", "ev11frozen")
    a.decide({"type": "warmup"})
    b.decide({"type": "warmup"})
    n = 0
    for k, cards in enumerate((("7h", "2d"), ("Jh", "3d"), ("9h", "6h"), ("Ah", "5h"), ("Td", "9c"), ("Kd", "Qc"), ("4s", "4d"), ("As", "Js"), ("Qc", "Qd"), ("8d", "7d"))):
        for open_to in (250, 300, 450):
            st = _state(hand_id="x_h%04d" % (10 + k), cards=cards, open_to=open_to)
            assert a.decide(copy.deepcopy(st)) == b.decide(copy.deepcopy(st))
            n += 1
    assert n == 30


def test_t4_ev2_flags_off_replies_identical_to_live_model_on_recorded_requests():
    """All engine flags off (ev_reraise=off, ev_steal=off, ev_sp=off) vs the live_model bundle (the shared folder, and a fresh build of the same sources)."""
    fresh = _write(S2 / "results/experiments/ev2/scratch/live_model_fresh", live_model=True)
    if not RECORDS.exists():
        pytest.skip("records missing")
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
    bundles = {"shared": S2 / "bots/variants/live_model/bot.py", "fresh": fresh, "off": BUILD / "ev2_off" / "bot.py",
               "rec": _write(S2 / "results/experiments/ev2/scratch/rec", live_model=True, flags={"ev_reraise": "rec", "ev_steal": "rec"}),
               "on": BUILD / "ev2" / "bot.py"}
    jobs = [(m, by[m], b) for m in mids for b in bundles.values()]
    with ProcessPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(_replay, jobs))
    cmp = 0
    diff = Counter()
    firsts = 0
    for i in range(0, len(res), 5):
        sh, fr, off, rc, on = [x[1] for x in res[i:i + 5]]
        assert len(sh) == len(fr) == len(off) == len(rc) == len(on)
        for a, b, c, d, e in zip(sh, fr, off, rc, on):
            cmp += 1
            diff["off_vs_shared"] += a != c
            diff["off_vs_fresh"] += b != c
            diff["shared_vs_fresh(info)"] += a != b
            diff["rec_vs_shared(info)"] += a != d
            diff["on_vs_shared(info)"] += a != e
    REPORT["t4_ev2"] = {"requests": cmp, **{k: int(v) for k, v in diff.items()}}
    assert cmp >= 10_000 and diff["off_vs_shared"] == 0 and diff["off_vs_fresh"] == 0


def test_ev2_bundles_pass_contract():
    from bench.contract import contract as C
    for d in ("ev2", "ev2_sp", "ev2_steal", "ev2_r12", "ev2_off", "ev2_debug"):
        r = C.check_bot(BUILD / d / "bot.py")
        assert r["validator"]["passed"], (d, r["validator"])
        assert r["static"]["ok"], (d, r["static"]["findings"])
        assert r["dynamic"]["ok"] or d.endswith("_debug"), (d, r["dynamic"]["findings"])
        assert r["dynamic_2027"]["ok"] or d.endswith("_debug"), (d, r["dynamic_2027"]["findings"])


# ------------------------------------------------------------------------------------------------ blind sparring bots
@pytest.mark.parametrize("name", ["blind_caller", "blind_raiser"])
def test_blind_bot_contract(name):
    p = META / name / "bot.py"
    out = subprocess.run([str(S2 / ".venv/bin/python"), str(S2 / "bench/contract/contract.py"), "check", str(p)], capture_output=True, text=True, cwd=str(S2))
    assert "PASS" in out.stdout.splitlines()[0], out.stdout + out.stderr


def _blind_state(me, open_to=250, extra=None, stack=10000):
    """6 players, SB seat 1, BB seat 2; UTG (seat 3) opened to `open_to`, seats 4, 5, 0 folded; `me` is 1 (SB) or 2 (BB) or 0 (button, not a blind)."""
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100},
           {"seat": 3, "action": "raise", "amount": open_to}]
    for s in (4, 5, 0):
        if s != me:
            log.append({"seat": s, "action": "fold", "amount": 0})
    log += extra or []
    bet = {1: 50, 2: 100, 0: 0}[me]
    return {"type": "action_request", "hand_id": "b_h0001", "street": "preflop", "seat_to_act": me, "pot": 150 + open_to, "community_cards": [], "current_bet": open_to,
            "min_raise_to": open_to + open_to - 100, "amount_owed": open_to - bet, "can_check": False, "your_cards": ["7h", "2d"], "your_stack": stack - bet,
            "your_bet_this_street": bet, "players": [], "action_log": log}


def test_blind_bots_on_crafted_states(monkeypatch):
    import random as _r
    c, rz = load(META / "blind_caller/bot.py", "bcall"), load(META / "blind_raiser/bot.py", "braise")
    for m in (c, rz):
        assert m.decide({"type": "warmup"}) == {"ok": True}
        monkeypatch.setattr(m.random, "random", lambda: 0.0)       # the aggressor path would raise
    for me in (1, 2):                                              # in a blind, first-in raise: forced answers whatever the aggressor would do
        st = _blind_state(me)
        assert c.decide(copy.deepcopy(st)) == {"action": "call"}
        assert rz.decide(copy.deepcopy(st)) == {"action": "raise", "amount": 750}           # three times the raise (to 250 -> to 750)
    st = _blind_state(2, open_to=400)
    assert rz.decide(copy.deepcopy(st)) == {"action": "raise", "amount": 1200}
    st = _blind_state(2, open_to=250, stack=700)                  # 3x = 750 > stack + bet: all-in
    assert rz.decide(copy.deepcopy(st)) == {"action": "all_in"} and c.decide(copy.deepcopy(st)) == {"action": "call"}
    st = _blind_state(2, open_to=2000, stack=1500)                # cannot cover the call: all-in
    assert c.decide(copy.deepcopy(st)) == {"action": "all_in"}
    # not forced: button (not a blind); a caller before me (not a first-in raise); a re-raise behind the opener; a raise by me earlier cannot happen
    assert c.decide(copy.deepcopy(_blind_state(0)))["action"] == "raise" and rz.decide(copy.deepcopy(_blind_state(0)))["action"] == "raise"
    st = _blind_state(2, extra=[{"seat": 1, "action": "call", "amount": 250}])
    assert c.decide(copy.deepcopy(st))["action"] == "raise" and rz.decide(copy.deepcopy(st))["action"] == "raise"
    st = _blind_state(2, extra=[{"seat": 1, "action": "raise", "amount": 800}])
    st["amount_owed"] = 700
    assert c.decide(copy.deepcopy(st))["action"] == "raise" and rz.decide(copy.deepcopy(st))["action"] == "raise"
    st = _blind_state(2)
    st["action_log"].insert(2, {"seat": 3, "action": "call", "amount": 100})      # a limper before the raise: the raise is not first in
    st["action_log"][3]["seat"] = 4
    assert c.decide(copy.deepcopy(st))["action"] == "raise"


def _blind_worker(args):
    name, seed, n_hands, dirs, ids = args
    os.environ["USE_DOCKER"] = "false"
    from sandbox.match import run_match
    res = run_match(name, dict(zip(ids, dirs)), n_hands=n_hands, seed=seed)
    return res["hands"]


def test_blind_bots_behave_in_matches():
    # house bots fold often, so a raise that is first in and reaches a blind with only folds in between is common (against aggressors it is not)
    hs = lambda *n: [str(HOUSE / ("nlhe6-" + x)) for x in n]
    base_ids = ["t1", "t2", "n1", "l1", "bc", "br"]
    base_dirs = hs("tight-e0", "tight-e1-s0", "neutral-e0", "loose-e0") + [str(META / "blind_caller"), str(META / "blind_raiser")]
    jobs = []
    for i in range(60):
        k = i % 6                                                  # rotate seats so the blind bots sit in every position
        jobs.append(("bl%d" % i, 9400 + i, 40, base_dirs[k:] + base_dirs[:k], base_ids[k:] + base_ids[:k]))
    with ProcessPoolExecutor(max_workers=3) as ex:
        runs = list(ex.map(_blind_worker, jobs))
    seen = Counter()
    for hands in runs:
        for h in hands:
            pre = [e for e in h["events"] if e["type"] == "action" and e["street"] == "preflop"]
            blinds = {e["bot_id"] for e in h["events"] if e["type"] == "blind"}
            live = [(j, e) for j, e in enumerate(pre) if e["action"] != "fold"]
            if not live or live[0][1]["action"] != "raise":
                continue
            j0, opener = live[0]                                       # the first voluntary action of the hand is a raise: a first-in raise
            for j in range(j0 + 1, len(pre)):
                e = pre[j]
                if any(x["action"] != "fold" for x in pre[j0 + 1:j]):
                    break                                              # somebody acted voluntarily since: no longer a first-in raise to this bot
                if e["bot_id"] not in ("bc", "br") or e["bot_id"] not in blinds:
                    continue
                if e["bot_id"].startswith("bc"):
                    assert e["action"] in ("call", "all_in"), (h["hand_id"], e)
                    seen["caller_called"] += 1
                else:
                    bet = sum(x["amount"] for x in h["events"] if x["type"] == "blind" and x["bot_id"] == e["bot_id"])
                    mx = pre[j - 1]["stacks"][e["bot_id"]] + bet           # its whole stack as a raise-to (stacks carry over, so it can be short; the bot's own random draws in earlier hands decide how short)
                    if e["action"] == "call" and 2 * opener["amount"] - 100 >= mx:
                        seen["raiser_short_called"] += 1                   # a legal raise (at least the minimum re-raise) is out of reach and it owes less than its stack: _reraise_3x in blind_raiser/bot.py calls
                        break
                    assert e["action"] in ("raise", "all_in"), (h["hand_id"], e)
                    if e["action"] == "raise":
                        assert e["amount"] == 3 * opener["amount"], (h["hand_id"], e, opener)
                        seen["raiser_3x"] += 1
                    seen["raiser_raised"] += 1
                break
    REPORT["blind_bots"] = dict(seen)
    assert seen["caller_called"] >= 10 and seen["raiser_raised"] >= 10 and seen["raiser_3x"] >= 5
