"""pushfold flag (s9/pushfold.py) and the offline solver tables (tools/solver).

  .venv/bin/python -m pytest tests/test_pushfold.py -q -p no:warnings

Bundles are built into pytest temporary directories only.
"""
import random
import subprocess
import sys
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))

from s9 import counters, features, pushfold as PF       # noqa: E402
from tools import bundle as B                             # noqa: E402

BIN = S2 / "tools" / "solver" / "pfsolve"
BB = 100


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setattr(counters, "DEBUG", True)
    monkeypatch.setattr(features, "FLAGS", {"pushfold": "on"})
    counters.counters_reset()


def mk(me, cards, acts, totals, sb=1, bb=2, n=6):
    """A 2026-format preflop request. acts = [(seat, action)] after the blinds, in order; action in fold / all_in / call.
    totals[seat] = starting stack in chips (blind included); None = busted seat."""
    log = [{"seat": sb, "action": "small_blind", "amount": 50}, {"seat": bb, "action": "big_blind", "amount": BB}]
    bet = {s: 0 for s in range(n)}
    bet[sb], bet[bb] = 50, BB
    folded, allin = set(), set()
    cur = BB
    for seat, a in acts:
        if a == "fold":
            folded.add(seat); amt = 0
        elif a == "all_in":
            amt = totals[seat] - bet[seat]; bet[seat] = totals[seat]; allin.add(seat); cur = max(cur, bet[seat])
        elif a == "call":
            amt = cur - bet[seat]; bet[seat] = cur
        log.append({"seat": seat, "action": a, "amount": amt})
    players = []
    for s in range(n):
        if totals[s] is None:
            players.append({"seat": s, "bot_id": "b%d" % s, "stack": 0, "state": "busted", "is_folded": True, "is_all_in": False, "bet_this_street": 0})
            continue
        st = "folded" if s in folded else "active"
        players.append({"seat": s, "bot_id": "b%d" % s, "stack": totals[s] - bet[s], "state": st, "is_folded": s in folded,
                        "is_all_in": s in allin, "bet_this_street": bet[s]})
    return {"type": "action_request", "hand_id": "t_h0001", "street": "preflop", "seat_to_act": me, "pot": sum(bet.values()), "community_cards": [],
            "current_bet": cur, "min_raise_to": 2 * cur, "amount_owed": cur - bet[me], "can_check": cur == bet[me], "can_raise": True,
            "your_cards": cards, "your_stack": totals[me] - bet[me], "your_bet_this_street": bet[me], "players": players, "action_log": log}


def run(state, base=None):
    ctx = features.make_ctx(state)
    return PF._pushfold(state, ctx, base or {"action": "fold"}, "on")


# ------------------------------------------------------------------------------------------------ table
def test_table_decodes_and_is_monotone_heads_up():
    shove, call = PF._pf_tables()
    assert len(shove) == 55 and len(call) == 165
    share = lambda v: sum(v[c] for c in range(169)) / 169 / 255
    assert share(shove[(2, 2)]) > 0.8                                      # two big blinds: every hand shoves
    last = 2.0
    for S in range(2, 13):
        s = share(shove[(2, S)])
        assert s <= last + 0.03                                           # the shove range narrows as the stack deepens
        last = s
    aa, sevtwo = PF._pf_class(["As", "Ah"]), PF._pf_class(["7s", "2d"])
    for S in range(2, 13):
        for n in range(2, 7):
            assert shove[(n, S)][aa] == 255
    assert shove[(6, 12)][sevtwo] == 0


def test_class_ids():
    assert PF._pf_class(["As", "Ah"]) == 12 * 13 + 12
    assert PF._pf_class(["As", "Ks"]) == 12 * 13 + 11 and PF._pf_class(["Ks", "As"]) == 12 * 13 + 11
    assert PF._pf_class(["As", "Kd"]) == 11 * 13 + 12
    assert len({PF._pf_class([a + s1, b + s2]) for a in "23456789TJQKA" for b in "23456789TJQKA" for s1, s2 in (("s", "s"), ("s", "h")) if not (a == b and s1 == s2)}) == 169


@pytest.mark.skipif(not BIN.exists(), reason="pfsolve not built")
def test_c_evaluator_agrees_with_eval7():
    eval7 = pytest.importorskip("eval7")
    R, Su = "23456789TJQKA", "shdc"
    nm = lambda i: R[i >> 2] + Su[i & 3]
    rnd = random.Random(5)
    for _ in range(120):
        a, b = rnd.sample(range(52), 7), rnd.sample(range(52), 7)
        ea, eb = (eval7.evaluate([eval7.Card(nm(i)) for i in h]) for h in (a, b))
        ca, cb = (int(subprocess.check_output([str(BIN), "rank7"] + [str(i) for i in h])) for h in (a, b))
        assert (ea > eb) - (ea < eb) == (ca > cb) - (ca < cb)


# ------------------------------------------------------------------------------------------------ geometry
T8 = [800] * 6


def test_open_utg_six_players_8bb():
    st = mk(3, ["As", "Ad"], [], T8)
    assert PF._pf_geometry(st, features.make_ctx(st)) == ("i", 5, 8.0)
    assert run(st, {"action": "fold"}) == {"action": "all_in"}
    c = counters.counters_snapshot()
    assert c["pf.i.lookup"] == 1 and c["pf.i.changed"] == 1
    counters.counters_reset()
    st = mk(3, ["7s", "2d"], [], T8)
    assert run(st, {"action": "raise", "amount": 250}) == {"action": "fold"}
    assert counters.counters_snapshot()["pf.i.changed"] == 1


def test_same_as_base_counts_lookup_not_change_and_stays_final():
    st = mk(3, ["As", "Ad"], [], T8)
    assert run(st, {"action": "all_in"}) == {"action": "all_in"}
    st = mk(3, ["As", "Ad"], [], T8)
    assert run(st, {"action": "raise", "amount": 800}) == {"action": "raise", "amount": 800}      # a raise of the whole stack counts as the same decision
    c = counters.counters_snapshot()
    assert c["pf.i.lookup"] == 2 and "pf.i.changed" not in c
    # base already agrees: the feature loop must stop (terminal), so a later feature cannot replace it
    calls = []
    features._REGISTRY.append(("zz_probe", lambda s, c, b, p: calls.append(1) or {"action": "raise", "amount": 250}))
    try:
        monkey = dict(features.FLAGS); features.FLAGS.update({"zz_probe": "x"})
        st = mk(3, ["As", "Ad"], [], T8)
        assert features.apply_features(st, {"action": "all_in"}) == {"action": "all_in"}
        assert calls == []
    finally:
        features._REGISTRY.pop(); features.FLAGS.pop("zz_probe", None)


def test_small_blind_and_effective_stack():
    st = mk(1, ["As", "Ad"], [(3, "fold"), (4, "fold"), (5, "fold"), (0, "fold")], T8)               # small blind, one behind
    assert PF._pf_geometry(st, features.make_ctx(st)) == ("i", 1, 8.0)
    tot = [800, 800, 800, 800, 800, 800]; tot[2] = 3000                                              # big blind covers us: E = our stack
    st = mk(1, ["As", "Ad"], [(3, "fold"), (4, "fold"), (5, "fold"), (0, "fold")], tot)
    assert PF._pf_geometry(st, features.make_ctx(st))[-1] == 8.0
    tot = [3000] * 6; tot[3] = 800                                                                   # we are short, everyone else deep: E = our stack
    st = mk(3, ["As", "Ad"], [], tot)
    assert PF._pf_geometry(st, features.make_ctx(st)) == ("i", 5, 8.0)
    tot = [3000] * 6                                                                                 # deep: leave alone
    st = mk(3, ["As", "Ad"], [], tot)
    assert run(st) is None and counters.counters_snapshot() == {}
    tot = [800] * 6; tot[4] = 0; tot[4] = None                                                       # a busted seat is not a player behind us
    st = mk(3, ["As", "Ad"], [], tot)
    assert PF._pf_geometry(st, features.make_ctx(st))[1] == 4


def test_call_lone_shove():
    st = mk(2, ["As", "Ad"], [(3, "fold"), (4, "fold"), (5, "all_in"), (0, "fold"), (1, "fold")], T8)   # big blind vs button all-in
    g = PF._pf_geometry(st, features.make_ctx(st))
    assert g[0] == "ii" and g[1:3] == (4, 3) and g[3] == 8.0                                      # cutoff all-in: cutoff, button, SB, BB = 4 seats; we are the 3rd after the shover
    assert run(st, {"action": "fold"}) == {"action": "call"}
    c = counters.counters_snapshot()
    assert c["pf.ii.lookup"] == 1 and c["pf.ii.changed"] == 1
    counters.counters_reset()
    st = mk(2, ["7s", "2d"], [(3, "fold"), (4, "fold"), (5, "all_in"), (0, "fold"), (1, "fold")], T8)
    assert run(st, {"action": "call"}) == {"action": "fold"}


def test_not_applicable_cases():
    # a raise (not all-in) in front, a limp, two shovers, a caller of the shove, big blind with a free check: base decision stays
    st = mk(3, ["As", "Ad"], [], T8); st["street"] = "flop"
    assert run(st) is None
    st = mk(0, ["As", "Ad"], [(3, "fold"), (4, "call"), (5, "fold")], T8)
    assert run(st) is None                                                                          # limp in front
    st = mk(0, ["As", "Ad"], [(3, "all_in"), (4, "all_in"), (5, "fold")], T8)
    assert run(st) is None                                                                          # two all-ins
    st = mk(0, ["As", "Ad"], [(3, "all_in"), (4, "call"), (5, "fold")], T8)
    assert run(st) is None                                                                          # shove and a call
    st = mk(2, ["As", "Ad"], [(3, "fold"), (4, "fold"), (5, "fold"), (0, "fold"), (1, "fold")], T8)
    assert st["can_check"] and run(st) is None                                                      # big blind, free check
    st = mk(0, ["As", "Ad"], [(3, "all_in"), (4, "fold"), (5, "fold")], [3000, 3000, 3000, 800, 3000, 3000])
    assert PF._pf_geometry(st, features.make_ctx(st))[-1] == 30.0                                   # we hold 30 big blinds, he holds 8, others 30: E = 30 > 12, leave alone
    assert run(st) is None


def _cards(c):
    R = "23456789TJQKA"
    a, b = divmod(c, 13)
    if a == b:
        return [R[a] + "s", R[a] + "h"]
    return [R[a] + "s", R[b] + "s"] if a > b else [R[b] + "s", R[a] + "h"]


def test_mixing_follows_the_table_probability(monkeypatch):
    shove, _ = PF._pf_tables()
    cells = [(S, c) for S in range(2, 13) for c in range(169) if 40 < shove[(6, S)][c] < 215]
    assert cells, "expected a mixed cell in the six-player tables"
    S, c = cells[0]
    p = shove[(6, S)][c] / 255.0
    ones = 0
    for seed in range(600):
        monkeypatch.setattr(PF, "_pf_random", lambda s=seed: random.Random(s))
        st = mk(3, _cards(c), [], [S * BB] * 6)
        ones += run(st, {"action": "fold"}) == {"action": "all_in"}
    assert abs(ones / 600.0 - p) < 0.07


# ------------------------------------------------------------------------------------------------ bundle
def test_bundle_has_flag_only_when_asked(tmp_path):
    flags = {"ev_reraise": "v12", "ev_steal": "on", "guard_can_raise": "on", "stack_from_game": "on"}
    a, _ = B.build(live_model=True, flags=flags)
    b, _ = B.build(live_model=True, flags=dict(flags, pushfold="on"))
    assert "_pushfold" not in a and "_pushfold" in b
    with pytest.raises(B.BundleError):
        B.build(live_model=True, flags=dict(flags, pushfold="maybe"))
    compile(b, "bot.py", "exec")
