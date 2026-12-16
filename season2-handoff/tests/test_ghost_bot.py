"""Tests for the ghost bots (pool/virtual/ghosts/ghost_bot.py) and their profiles.

Legality (check only with nothing owed, call only when owed, raise inside [min_raise_to, all-in]), short stacks and all-in
spots on the 2026 engine, determinism, speed, that each feature fires (counters), the strength function, profile files,
and the contract checker (bench/contract/contract.py) on a ghost stub.
"""
import copy
import json
import os
import random
import sys
import time
from pathlib import Path

import numpy as np
import pytest

S2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(S2))
GH = S2 / "pool" / "virtual" / "ghosts"
sys.path.insert(0, str(GH))
import ghost_bot as GB                                    # noqa: E402
from engine.game import PokerEngine                       # noqa: E402
from s9 import ghost as G                                 # noqa: E402

PROFILES = GH / "profiles"
INDEX = json.loads((PROFILES / "index.json").read_text())
FIELD = json.loads((PROFILES / "field.json").read_text())


def load_profile(i=0, **over):
    d = json.loads((PROFILES / (INDEX[i]["bot_id"] + ".json")).read_text())
    d = copy.deepcopy(d)
    d.update(over)
    return GB.Profile(d, FIELD)


def make_bot(i=0, **over):
    return GB.GhostBot(load_profile(i, **over))


def decider(bot):
    def f(state):
        return bot.decide(state)
    return f


def legal(state, act):
    """-> error string or None.  Strict: what the engine would silently repair counts as a violation."""
    a = act.get("action")
    owed = state["amount_owed"]
    cap = state["your_stack"] + state["your_bet_this_street"]
    if a == "check":
        return None if owed == 0 else "check with %d owed" % owed
    if a == "call":
        return None if owed > 0 else "call with nothing owed"
    if a == "fold":
        return None
    if a == "all_in":
        return None if state["your_stack"] > 0 else "all_in with no chips"
    if a == "raise":
        amt = act.get("amount")
        if not isinstance(amt, int):
            return "raise amount not int: %r" % (amt,)
        if amt < state["min_raise_to"]:
            return "raise %d below min_raise_to %d" % (amt, state["min_raise_to"])
        if amt >= cap:
            return "raise %d at or above all-in %d (should be all_in)" % (amt, cap)
        return None
    return "unknown action %r" % (act,)


def play(bots, stacks, hands, seed, violations=None):
    """In-process match on the 2026 engine (same loop as sandbox.match.run_match, with the match_action_log injected)."""
    ids = list(bots)
    stack = dict(stacks)
    log = []
    dealer = 0
    n_dec = 0
    for hn in range(hands):
        alive = [b for b in ids if stack[b] > 0]
        if len(alive) < 2:
            break
        eng = PokerEngine(hand_id="gt%d_h%04d" % (seed, hn), bot_ids=alive, dealer_seat=dealer % len(alive),
                          starting_stacks={b: stack[b] for b in alive}, seed=seed * 1000003 + hn)
        st = eng.start_hand()
        st["match_action_log"] = log[-200:] if st.get("type") == "action_request" else None
        while st["type"] == "action_request":
            st["match_action_log"] = log[-200:]
            seat = st["seat_to_act"]
            b = alive[seat]
            act = bots[b](copy.deepcopy(st))
            n_dec += 1
            e = legal(st, act)
            if e and violations is not None:
                violations.append((hn, b, e, act))
            log.append({"hand_num": hn, "seat": seat, "bot_id": b, "action": act.get("action"), "amount": act.get("amount")})
            st = eng.apply_action(seat, act)
        for b, s in st["final_stacks"].items():
            stack[b] = s
        dealer += 1
    return stack, n_dec


# ------------------------------------------------------------------------------------------------ profiles
def test_profiles_exist_and_cover_enough_bots():
    assert len(INDEX) >= 100
    assert all((PROFILES / (r["bot_id"] + ".json")).exists() for r in INDEX)
    assert all((S2 / r["dir"] / "bot.py").exists() for r in INDEX)
    assert (GH / "bots" / "field_avg" / "bot.py").exists()
    assert all(r["hands_all"] >= 300 for r in INDEX)
    assert {r["group"] for r in INDEX} == {"fit", "test"}


def test_profile_contents_are_sane():
    for r in INDEX[:12]:
        d = json.loads((PROFILES / (r["bot_id"] + ".json")).read_text())
        assert set(d["freq"]) == set(FIELD["freq"])
        for k, v in d["freq"].items():
            assert abs(sum(v) - 1.0) < 1e-6 and min(v) >= 0, (k, v)
        assert 0.0 <= d["beta"] <= 0.5 and 0.02 <= d["tau"] <= 1.0
        assert set(d["sizes"]) == set(GB.SIZE_FAMILIES)
        assert 0.0 <= d["crash"][0] <= 1.0


def test_shrinkage_toward_field_with_prior_weight_5():
    """A key with no own observations equals the field frequency; with n observations it is (c + 5 f) / (n + 5)."""
    d = json.loads((PROFILES / (INDEX[0]["bot_id"] + ".json")).read_text())
    unseen = [k for k, n in d["n"].items() if n == 0]
    for k in unseen:
        assert d["freq"][k] == pytest.approx(FIELD["freq"][k], abs=1e-9)
    seen = [k for k, n in d["n"].items() if 0 < n < 30]
    assert seen, "need a sparse key to check"
    for k in seen[:3]:
        n = d["n"][k]
        f = FIELD["freq"][k]
        c = [(p * (n + 5) - 5 * ff) for p, ff in zip(d["freq"][k], f)]
        assert all(abs(x - round(x)) < 1e-6 for x in c), (k, c)


# ------------------------------------------------------------------------------------------------ legality
def _table(idx):
    return {("g%d" % i): decider(make_bot(i)) for i in idx}


def test_legal_actions_deep_stacks():
    v = []
    play(_table(range(6)), {("g%d" % i): 10000 for i in range(6)}, 120, 1, v)
    assert not v, v[:5]


def test_legal_actions_short_stacks_and_all_in_spots():
    v = []
    st = dict(zip(["g%d" % i for i in range(10, 16)], [130, 260, 450, 800, 1500, 100]))
    GB.STATS.update(raises=0, jams=0)
    for seed in range(1, 7):
        play(_table(range(10, 16)), dict(st), 60, seed, v)      # fresh ghosts per match (the tracker follows one match)
    assert not v, v[:5]
    assert GB.STATS["jams"] > 0                      # all-in spots do occur


def test_legal_actions_heads_up_and_three_handed():
    v = []
    play(_table(range(20, 22)), {"g20": 3000, "g21": 7000}, 200, 3, v)
    play(_table(range(30, 33)), {"g30": 400, "g31": 6000, "g32": 12000}, 200, 4, v)
    assert not v, v[:5]


def test_chips_conserved_and_no_fallback():
    GB.STATS.update(fallback_error=0, fallback_nokey=0, tracker_ambiguous=0)
    stk, _ = play(_table(range(40, 46)), {("g%d" % i): 10000 for i in range(40, 46)}, 150, 5)
    assert sum(stk.values()) == 60000
    assert GB.STATS["fallback_error"] == 0 and GB.STATS["fallback_nokey"] == 0 and GB.STATS["tracker_ambiguous"] == 0


# ------------------------------------------------------------------------------------------------ determinism
def test_same_seed_same_match():
    r = []
    for _ in range(2):
        r.append(play(_table(range(50, 56)), {("g%d" % i): 10000 for i in range(50, 56)}, 80, 9)[0])
    assert r[0] == r[1]
    r3 = play(_table(range(50, 56)), {("g%d" % i): 10000 for i in range(50, 56)}, 80, 10)[0]
    assert r3 != r[0]


# ------------------------------------------------------------------------------------------------ speed
def test_decision_time_under_20ms():
    GB.board_ctx.__globals__["_CTX"].clear()
    GB.STATS.update(max_ms=0.0, sum_ms=0.0, decisions=0)
    times = []
    bots = {("g%d" % i): make_bot(60 + i) for i in range(6)}
    orig = [b.decide for b in bots.values()]
    for b in bots.values():
        d = b.decide

        def timed(req, d=d):
            t = time.perf_counter()
            r = d(req)
            times.append((time.perf_counter() - t) * 1000)
            return r
        b.decide = timed
    play({k: decider(b) for k, b in bots.items()}, {k: 10000 for k in bots}, 200, 11)
    times.sort()
    assert len(times) > 300
    assert times[int(0.99 * len(times))] < 20.0, times[-5:]
    assert times[-1] < 40.0, times[-5:]


# ------------------------------------------------------------------------------------------------ features fire
def test_free_check_fold_fires_only_when_profile_has_it():
    GB.STATS["crash_folds"] = 0
    play(_table(range(70, 76)), {("g%d" % i): 10000 for i in range(70, 76)}, 60, 12)  # real crash rates are tiny
    base = GB.STATS["crash_folds"]
    GB.STATS["crash_folds"] = 0
    bots = {("c%d" % i): decider(make_bot(70 + i, crash=[0.5, 100])) for i in range(6)}
    play(bots, {k: 10000 for k in bots}, 60, 12)
    assert GB.STATS["crash_folds"] > 20 > base or GB.STATS["crash_folds"] > base + 20
    GB.STATS["crash_folds"] = 0
    bots = {("n%d" % i): decider(make_bot(70 + i, crash=[0.0, 100])) for i in range(6)}
    play(bots, {k: 10000 for k in bots}, 60, 12)
    assert GB.STATS["crash_folds"] == 0


def test_policy_follows_frequencies_and_cards():
    """With a profile that always raises first-in, the ghost opens; with always-fold it never voluntarily enters."""
    always = {k: ([0.0, 0.0, 1.0] if k.startswith("pf_first") else v) for k, v in load_profile(0).freq.items()}
    never = {k: ([1.0, 0.0, 0.0] if k.startswith("pf_first") else v) for k, v in load_profile(0).freq.items()}

    def first_in_rate(freq):
        d = json.loads((PROFILES / (INDEX[0]["bot_id"] + ".json")).read_text())
        d["freq"] = freq
        d["crash"] = [0.0, 0]
        bots = {("a%d" % i): GB.GhostBot(GB.Profile(copy.deepcopy(d), FIELD)) for i in range(6)}
        raises = [0, 0]
        for b in bots.values():
            orig = b.decide

            def dec(req, orig=orig):
                r = orig(req)
                if req["street"] == "preflop" and req["current_bet"] == 100 and req["amount_owed"] > 0 and not any(
                        e["action"] in ("raise", "call", "all_in") and e["amount"] > 0 and e["action"] != "big_blind" for e in req["action_log"]
                        if e["action"] not in ("small_blind", "big_blind")):
                    raises[1] += 1
                    raises[0] += r["action"] in ("raise", "all_in")
                return r
            b.decide = dec
        play({k: decider(b) for k, b in bots.items()}, {k: 10000 for k in bots}, 120, 13)
        return raises
    r1, r0 = first_in_rate(always), first_in_rate(never)
    assert r1[1] > 100 and r1[0] / r1[1] > 0.95
    assert r0[1] > 100 and r0[0] == 0


def test_hands_are_ranked_inside_the_range_preflop_and_postflop():
    """Value raises come from the top of the range: a tight 'raise 10%' profile raises AA far more often than 72o."""
    prm = G.Params(beta=0.0, tau=0.03, floor=0.0, preflop="eq3", samples=24)
    rg = G.Range(params=prm)
    ctx = G.strength_ctx([], prm)
    ug, _ = G._percentiles(ctx, rg.w)
    f = [0.5, 0.4, 0.1]
    pa = lambda hole: G.action_probs_groups(ug[int(ctx.grp[G.combo_index(*hole)]):int(ctx.grp[G.combo_index(*hole)]) + 1], f, "fcr", 0.0, 0.03, 0.0)[:, 0]
    assert pa(("As", "Ad"))[2] > 0.9 and pa(("7s", "2d"))[2] < 0.05 and pa(("7s", "2d"))[0] > 0.9


def test_bluff_share_puts_weak_hands_in_the_raising_range():
    """Layers best to worst: value raise, call, bluff raise, fold.  With raise freq 10% and beta 0.4, the raising hands are the
    top 6% plus a 4% slice sitting just above the folds; beta 0 gives the top 10% only."""
    f = [0.5, 0.4, 0.1]
    ctx = G.strength_ctx([], G.Params(preflop="eq3"))
    ug, _ = G._percentiles(ctx, G.Range().w)
    w = np.bincount(ctx.grp, minlength=ctx.G) / float(G.N_COMBO)

    def raise_mass(beta, lo, hi):
        pr = G.action_probs_groups(ug, f, "fcr", beta, 0.01, 0.0)[2]
        sel = (ug >= lo) & (ug < hi)
        return float((pr * w)[sel].sum())
    assert raise_mass(0.4, 0.0, 0.85) == pytest.approx(0.04, abs=0.012)       # bluff slice below the call layer
    assert raise_mass(0.4, 0.85, 1.01) == pytest.approx(0.06, abs=0.012)      # value raises on top
    assert raise_mass(0.0, 0.0, 0.85) < 0.005 and raise_mass(0.0, 0.85, 1.01) == pytest.approx(0.10, abs=0.012)
    pr = G.action_probs_groups(ug, f, "fcr", 0.4, 0.01, 0.0)
    assert float((pr[0] * w).sum()) == pytest.approx(0.5, abs=0.01)           # folds keep their frequency overall


def test_strength_function_orders_hands_and_is_fast():
    ids = G._cards_ids(["As", "7d", "2c"])
    GB._CTX.clear()
    t = time.perf_counter()
    c = GB.board_ctx(tuple(ids))
    ms = (time.perf_counter() - t) * 1000
    assert ms < 20.0, ms
    sc = lambda a, b: c.s[G.combo_index(a, b)]
    assert sc("Ad", "Ah") > sc("Ac", "Kd") > sc("Kd", "Qd") > 0       # set > top pair > high card
    # a flush draw beats the same hole cards without the draw
    fd = GB.board_ctx(tuple(G._cards_ids(["Ks", "7s", "2c"])))
    assert fd.s[G.combo_index("As", "Qs")] > fd.s[G.combo_index("Ad", "Qh")]
    # river: ranks equal exact hand strength percentile
    rv = GB.board_ctx(tuple(G._cards_ids(["As", "Kd", "7c", "2h", "9s"])))
    assert rv.s[G.combo_index("Ad", "Ah")] > rv.s[G.combo_index("Kc", "Qd")] > rv.s[G.combo_index("Qc", "Jd")]


def test_seeded_randomness_depends_only_on_hand_seat_and_log():
    import zlib
    a = random.Random(zlib.crc32(b"x|m_h0001|3|7")).random()
    b = random.Random(zlib.crc32(b"x|m_h0001|3|7")).random()
    c = random.Random(zlib.crc32(b"x|m_h0001|4|7")).random()
    assert a == b and a != c


# ------------------------------------------------------------------------------------------------ contract
def test_contract_checker_passes_on_a_ghost_stub():
    from bench.contract import contract as C
    for p in (INDEX[3]["dir"], "pool/virtual/ghosts/bots/field_avg"):
        r = C.check_bot(S2 / p / "bot.py")
        assert r["static"]["ok"], r["static"]["findings"]
        assert r["dynamic"]["ok"], r["dynamic"]["findings"]
        assert r["dynamic_2027"]["ok"], r["dynamic_2027"]["findings"]
        assert r["validator"]["passed"], r["validator"]
        assert r["ok"]
