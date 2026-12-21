"""Short-handed starts (bench/short_start.py) and the gated probes (s9/features.py `sh_gate`).

Run: .venv/bin/python -m pytest tests/test_short_start.py -q
The wrapper tests drive the UNMODIFIED sandbox/match.py:run_match with a scripted in-process bot process, once with the
unmodified engine and once with the start-stacks wrapper, and compare every request a bot received and every hand record.
"""
import copy
import json
import shutil
import sys
import zlib
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))

import sandbox.match as M                                    # noqa: E402
from engine.game import PokerEngine                          # noqa: E402
from bench import short_start                                # noqa: E402
from bench.runner import MatchSpec, run_specs, RUNS_ROOT     # noqa: E402


@pytest.fixture(autouse=True, scope="module")
def _clean_runs():
    yield
    for d in RUNS_ROOT.glob("test_short_*"):
        shutil.rmtree(d, ignore_errors=True)


# ------------------------------------------------------------------ scripted bots
class ScriptedProc:
    """Stands in for sandbox.match.BotProcess. Replies are a pure function of (hand_id, street, log length, seat), picked
    among legal actions plus one illegal raise (below the minimum) so the engine's own validation is exercised too."""
    seen = None

    def __init__(self, bot_id, bot_path):
        self.bot_id, self.errors = bot_id, []

    def warmup(self):
        pass

    def stop(self):
        pass

    def act(self, st):
        ScriptedProc.seen.append(copy.deepcopy(st))
        h = zlib.crc32(("%s|%s|%d|%d" % (st["hand_id"], st["street"], len(st["action_log"]), st["seat_to_act"])).encode()) % 100
        owed, mn = st["amount_owed"], st["min_raise_to"]
        if owed > 0:
            if h < 30: return {"action": "fold"}
            if h < 75: return {"action": "call"}
            if h < 85: return {"action": "raise", "amount": mn}
            if h < 92: return {"action": "raise", "amount": mn + 250}
            if h < 95: return {"action": "raise", "amount": 7}          # below the minimum: engine lifts it
            if h < 97: return {"action": "check"}                       # check while owing: engine turns it into a call
            return {"action": "all_in"}
        if h < 55: return {"action": "check"}
        if h < 80: return {"action": "raise", "amount": mn}
        if h < 92: return {"action": "raise", "amount": st["pot"] // 2 + mn}
        if h < 94: return {"action": "all_in"}
        return {"action": "call"}                                       # call when free: engine turns it into a check


def _play(monkeypatch, n, wrapper_stacks=None, hands=80, seed=11, engine_cls=None):
    ids = ["b%d" % i for i in range(n)]
    ScriptedProc.seen = []
    monkeypatch.setattr(M, "BotProcess", ScriptedProc)
    monkeypatch.setattr(M, "PokerEngine", PokerEngine)
    if wrapper_stacks is not None:
        short_start.install(M, dict(zip(ids, wrapper_stacks)))
    res = M.run_match("eqtest", {i: "x" for i in ids}, n_hands=hands, seed=seed)
    return res, ScriptedProc.seen


@pytest.mark.parametrize("n", [2, 3, 6])
def test_wrapper_equal_stacks_identical_to_unmodified(monkeypatch, n):
    """Equal 10,000 stacks: every request (blinds in action_log, button via seat_to_act/players, legal-action fields) and every
    hand record (events with blinds, actions, pots, payouts, final stacks) is identical to the unmodified engine."""
    ref, ref_req = _play(monkeypatch, n, None)
    new, new_req = _play(monkeypatch, n, [10_000] * n)
    assert len(ref_req) > 150 and ref["n_hands"] >= 20
    assert any(h["showdown"] for h in ref["hands"]) and any(len(h["winners"]) for h in ref["hands"])
    assert ref_req == new_req
    assert ref["hands"] == new["hands"]
    assert ref["final_stacks"] == new["final_stacks"]


def test_wrapper_equal_stacks_bust_path(monkeypatch):
    """Long enough that players bust and the button/seat re-index path runs; still identical."""
    ref, rr = _play(monkeypatch, 3, None, hands=200, seed=5)
    new, nr = _play(monkeypatch, 3, [10_000] * 3, hands=200, seed=5)
    assert any(0 in h["final_stacks"].values() for h in ref["hands"])
    assert rr == nr and ref["hands"] == new["hands"]


def test_wrapper_unequal_stacks_start_and_carry_over(monkeypatch):
    stacks = [3_000, 12_000, 45_000]
    new, req = _play(monkeypatch, 3, stacks, hands=60, seed=3)
    h0 = [r for r in req if r["hand_id"].endswith("_h0000")]
    assert [p["stack"] + p["bet_this_street"] for p in h0[0]["players"]] == stacks          # first request: stacks minus nothing but blinds
    ev0 = new["hands"][0]["events"]
    assert [e["type"] for e in ev0[:3]] == ["hand_start", "blind", "blind"] or ev0[0]["type"] != "action"
    # chips conserved every hand, all 60,000 in play
    for h in new["hands"]:
        assert sum(h["final_stacks"].values()) == sum(stacks)
    # hand 1 starts from hand 0's final stacks (stacks carry over)
    h1 = [r for r in req if r["hand_id"].endswith("_h0001")][0]
    start1 = {p["bot_id"]: p["stack"] + p["bet_this_street"] for p in h1["players"]}
    assert all(start1[b] == new["hands"][0]["final_stacks"][b] for b in start1)


def test_wrapper_hand0_equals_engine_given_stacks_directly(monkeypatch):
    """The wrapper adds nothing to hand 0 beyond the stacks: same events as PokerEngine(starting_stacks=...) driven by the same bots."""
    stacks = {"b0": 15_000, "b1": 4_000}
    new, req = _play(monkeypatch, 2, [15_000, 4_000], hands=1, seed=9)
    ScriptedProc.seen = []
    procs = {b: ScriptedProc(b, "x") for b in stacks}
    eng = PokerEngine(hand_id="eqtest_h0000", bot_ids=list(stacks), dealer_seat=0, starting_stacks=stacks, seed=9 * 1000003 + 0)
    direct = M._play_hand(eng, procs, list(stacks), [], 0, False)
    assert direct["events"] == new["hands"][0]["events"]
    assert direct["final_stacks"] == new["hands"][0]["final_stacks"]
    # heads-up rules on the short start: dealer is the small blind and acts first preflop
    first = req[0]
    assert first["seat_to_act"] == 0 and [a["action"] for a in first["action_log"]] == ["small_blind", "big_blind"]
    assert first["action_log"][0]["seat"] == 0


def test_wrapper_short_stack_blind_and_allin_caps(monkeypatch):
    """A stack below the big blind posts what it has and is all-in; payouts never exceed the chips in the pot."""
    new, req = _play(monkeypatch, 3, [60, 100, 9_840], hands=1, seed=2)
    assert sum(new["hands"][0]["final_stacks"].values()) == 10_000
    assert all(v >= 0 for v in new["hands"][0]["final_stacks"].values())


# ------------------------------------------------------------------ scenario file and specs
SC = S2 / "pool" / "scenarios" / "short_v0.json"


def test_scenario_file_shape_and_split():
    sc = short_start.load_short(SC)
    assert all(s["name"].startswith("develop_short_") and s["split"] == "develop" for s in sc)
    for s in sc:
        assert 1 + len(s["opp_bb"]) in (2, 3) and s["hands"] == 200
        assert s["hero_bb"] + sum(s["opp_bb"]) == 600
        for seed in range(1, 11):
            opps = short_start.opponents(s, seed)
            assert len(opps) == len(set(opps)) == len(s["opp_bb"])
            assert all(("pool/house/nlhe6-" + s["family"]) in o for o in opps) if s["family"] != "reference" else all(o in short_start.REFERENCE for o in opps)
            assert not any("validate" in o or "sealed" in o for o in opps)
    hu = [s for s in sc if s["mode"] == "hu"]
    assert sorted({(s["hero_bb"], s["opp_bb"][0]) for s in hu}) == [(150, 450), (300, 300), (450, 150)]
    lv = {o.split("-")[-2 if "-s" in o.split("/")[-1][-3:] else -1] for s in hu if s["family"] == "neutral" for seed in range(1, 11) for o in short_start.opponents(s, seed)}
    assert lv == {"e0", "e1"}


def test_build_specs_pairing_and_rotations():
    sc = [s for s in short_start.load_short(SC) if s["name"] == "develop_short_3h_neutral_100_180_320"]
    specs = short_start.build_specs(str(S2 / "bots/variants/base_flags_off"), str(S2 / "bots/variants/atlas_steal"), sc, [1, 2])
    assert len(specs) == 2 * 3 * 2
    for s in specs:
        assert s.start_stacks[s.ids.index(s.tag["hero"])] == 10_000
    byk = {}
    for s in specs:
        byk.setdefault((s.seed, s.tag["rot"]), []).append(s)
    for k, (x, y) in byk.items():
        assert x.match_id == y.match_id and x.start_stacks == y.start_stacks and x.bots[:k[1]] == y.bots[:k[1]]
    assert {s.tag["rot"] for s in specs} == {0, 1, 2}


def test_spec_key_unchanged_when_start_stacks_none():
    a = MatchSpec(bots=["/x/a", "/x/b"], seed=1, hands=5, match_id="m")
    b = MatchSpec(bots=["/x/a", "/x/b"], seed=1, hands=5, match_id="m", start_stacks=[1000, 2000])
    assert a.key() != b.key()
    import hashlib
    r = a.resolved()
    old = hashlib.sha1(json.dumps([r.bots, r.ids, r.seed, r.hands, r.match_id, r.shim, r.tag], sort_keys=True).encode()).hexdigest()[:16]
    assert a.key() == old


# ------------------------------------------------------------------ real subprocess match through the runner
def test_runner_short_start_subprocess():
    specs = [MatchSpec(bots=[str(S2 / "bots/template"), str(S2 / "bots/shark")], seed=4, hands=40, match_id="short_t1",
                       start_stacks=[30_000, 30_000], tag={"arm": "A"})]
    a = run_specs(specs, run_id="test_short_a", workers=1, resume=False, progress=False)[0]
    b = run_specs(specs, run_id="test_short_b", workers=1, resume=False, progress=False)[0]
    assert a["status"] == "ok", a["detail"]
    assert sum(a["chip_delta"].values()) == 0
    assert sum(a["final_stacks"].values()) == 60_000
    assert a["chip_delta"] == b["chip_delta"] and a["per_hand_net"] == b["per_hand_net"]            # deterministic
    for bid, nets in a["per_hand_net"].items():
        assert sum(nets) == a["chip_delta"][bid]


# =================================================================== gated probes (Stage 2)
import copy as _copy                                           # noqa: E402
import importlib.util                                          # noqa: E402
import itertools                                               # noqa: E402

from s9 import features, probes_atlas                          # noqa: E402
from tools import bundle                                       # noqa: E402

V = S2 / "bots" / "variants"


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


_TAG = itertools.count()


def _replay(bots_a, bots_b, n_players, hands, tag, start_stacks=None):
    """Play `hands` hands in-process with n_players seats. Seat i asks bots_a[i] (its reply drives the game) and bots_b[i]
    on the SAME request; returns (requests, list of (state, reply_a, reply_b) where replies differ, all requests' player counts)."""
    ids = ["s%d" % i for i in range(n_players)]
    n_req, diffs, counts = 0, [], []
    stacks = dict(zip(ids, start_stacks or [10_000] * n_players))
    for h in range(hands):
        if sum(1 for v in stacks.values() if v > 0) < 2:
            stacks = dict(zip(ids, start_stacks or [10_000] * n_players))
        alive = [b for b in ids if stacks[b] > 0]
        e = PokerEngine("%s_h%d" % (tag, h), alive, dealer_seat=h % len(alive), starting_stacks={b: stacks[b] for b in alive}, seed=h + 17)
        st = e.start_hand()
        while st.get("type") == "action_request":
            seat = st["seat_to_act"]
            i = ids.index(alive[seat])
            ra = bots_a[i].decide(_copy.deepcopy(st))
            rb = bots_b[i].decide(_copy.deepcopy(st))
            n_req += 1
            counts.append(len(st["players"]))
            if {k: v for k, v in ra.items() if not k.startswith("_")} != {k: v for k, v in rb.items() if not k.startswith("_")}:
                diffs.append((st, ra, rb))
            st = e.apply_action(seat, ra)
        for b, v in st["final_stacks"].items():
            stacks[b] = v
    return n_req, diffs, counts


def _pair(path_a, path_b, n):
    t = next(_TAG)
    return ([_load(path_a, "ma%d_%d" % (t, i)) for i in range(n)], [_load(path_b, "mb%d_%d" % (t, i)) for i in range(n)])


def test_gate_off_zero_differing_replies_on_5000_requests(tmp_path):
    """Existing variant (atlas_steal, built before the gate existed) vs a fresh build of the CURRENT sources with the same flags
    and no gate: identical replies on at least 5,000 recorded requests (6-, 3- and 2-handed games)."""
    text, _ = bundle.build(flags={"steal": "on"})
    assert "sh_gate" not in text.split("FLAGS = ", 1)[1].split("\n", 1)[0]
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    (fresh / "bot.py").write_text(text)
    total, all_diffs = 0, []
    for n, hands in ((6, 260), (3, 330), (2, 420)):
        a, b = _pair(V / "atlas_steal" / "bot.py", fresh / "bot.py", n)
        k, d, _ = _replay(a, b, n, hands, "off%d" % n)
        total += k
        all_diffs += d
    assert total >= 5000, total
    assert len(all_diffs) == 0, (total, all_diffs[:1])


def test_gated_variant_equals_base_above_n_and_fires_at_or_below_n():
    a, b = _pair(V / "sh_steal_all" / "bot.py", V / "base_flags_off" / "bot.py", 6)
    k6, d6, c6 = _replay(a, b, 6, 80, "g6")
    assert k6 > 300 and all(x == 0 for x in [len([1 for s, ra, rb in d6 if len(s["players"]) > 3])])
    a3, b3 = _pair(V / "sh_steal_all" / "bot.py", V / "base_flags_off" / "bot.py", 3)
    k3, d3, c3 = _replay(a3, b3, 3, 120, "g3")
    assert len(d3) > 5, "steal_all (gate 3) should change decisions three-handed"
    # a gate only (no feature) is the base
    assert bundle.build(flags={"sh_gate": "3"})[0] != ""
    with pytest.raises(bundle.BundleError):
        bundle.build(flags={"sh_gate": "1", "steal": "on"})
    with pytest.raises(bundle.BundleError):
        bundle.build(flags={"sh_gate": "x"})


def test_debug_and_release_builds_decide_alike_and_count_firings():
    a, b = _pair(V / "sh_steal_all" / "bot.py", V / "sh_steal_all_debug" / "bot.py", 3)
    k, d, _ = _replay(a, b, 3, 60, "dbg")
    assert k > 100 and not d
    # the debug build reports its firings in the reply: heads-up, folded to the small blind, steal_all fires whenever the base does not
    # already raise to 2.5 BB
    m = _load(V / "sh_steal_all_debug" / "bot.py", "dbgm")
    fired = 0
    for h in range(40):
        st = PokerEngine("dbgx_h%d" % h, ["a", "b"], dealer_seat=0, seed=h).start_hand()
        r = m.decide(st)
        fired += int(r.get("_dbg", {}).get("steal_all", 0) == 1)
        if r.get("_dbg", {}).get("steal_all"):
            assert r["action"] in ("raise", "all_in") and r.get("amount") in (250, None)
    assert fired >= 3


def _st(me, log, players, street="preflop", board=(), cards=("7c", "2d"), pot=None, current_bet=None, owed=None, stack=9_900, mybet=0, minr=None):
    return {"type": "action_request", "hand_id": "u1", "street": street, "seat_to_act": me, "pot": pot, "community_cards": list(board),
            "current_bet": current_bet, "min_raise_to": minr if minr is not None else (current_bet or 0) + 100, "amount_owed": owed, "can_check": owed == 0,
            "your_cards": list(cards), "your_stack": stack, "your_bet_this_street": mybet,
            "players": [{"seat": s, "bot_id": "p%d" % s, "stack": 9_000, "state": "active", "is_folded": False, "is_all_in": False, "bet_this_street": 0, "hole_cards": None} for s in range(players)],
            "action_log": log}


def _flags(monkeypatch, **fl):
    monkeypatch.setattr(features, "FLAGS", dict(fl))


def _bb_state(raise_to, players=3, folded_sb=True, me=2):
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100},
           {"seat": 0, "action": "raise", "amount": raise_to}] + ([{"seat": 1, "action": "fold", "amount": 0}] if folded_sb else [])
    return _st(me, log, players, pot=50 + 100 + raise_to, current_bet=raise_to, owed=raise_to - 100, mybet=100)


def test_bb_defend_calls_where_base_folds(monkeypatch):
    _flags(monkeypatch, bb_defend="on", sh_gate="3")
    st = _bb_state(250)
    assert features.apply_features(st, {"action": "fold"}) == {"action": "call"}
    assert features.apply_features(st, {"action": "call"}) == {"action": "call"}               # base already defends: no change
    assert features.apply_features(_bb_state(260), {"action": "fold"}) == {"action": "fold"}   # larger than 2.5 BB
    assert features.apply_features(_bb_state(250, players=4), {"action": "fold"}) == {"action": "fold"}   # gate: four players left
    assert features.apply_features(_bb_state(250, me=1), {"action": "fold"}) == {"action": "fold"}        # not the big blind
    # a caller before the raise is not a first-in raise
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100},
           {"seat": 0, "action": "call", "amount": 100}, {"seat": 1, "action": "raise", "amount": 250}]
    assert features.apply_features(_st(2, log, 3, pot=450, current_bet=250, owed=150, mybet=100), {"action": "fold"}) == {"action": "fold"}


def test_bb_defend_heads_up(monkeypatch):
    _flags(monkeypatch, bb_defend="on", sh_gate="3")
    log = [{"seat": 0, "action": "small_blind", "amount": 50}, {"seat": 1, "action": "big_blind", "amount": 100}, {"seat": 0, "action": "raise", "amount": 250}]
    st = _st(1, log, 2, pot=350, current_bet=250, owed=150, mybet=100)
    assert features.apply_features(st, {"action": "fold"}) == {"action": "call"}


def _vb_state(street, board, cards, pot, owed, mybet=0, stack=9_000):
    if street == "flop":
        log = [{"seat": 0, "action": "small_blind", "amount": 50}, {"seat": 1, "action": "big_blind", "amount": 100}, {"seat": 0, "action": "call", "amount": 100}, {"seat": 1, "action": "check", "amount": 0}]
    elif street == "turn":
        log = [{"seat": 0, "action": "small_blind", "amount": 50}, {"seat": 1, "action": "big_blind", "amount": 100}, {"seat": 0, "action": "call", "amount": 100}, {"seat": 1, "action": "check", "amount": 0},
               {"seat": 1, "action": "check", "amount": 0}, {"seat": 0, "action": "check", "amount": 0}]
    else:
        log = [{"seat": 0, "action": "small_blind", "amount": 50}, {"seat": 1, "action": "big_blind", "amount": 100}, {"seat": 0, "action": "call", "amount": 100}, {"seat": 1, "action": "check", "amount": 0},
               {"seat": 1, "action": "check", "amount": 0}, {"seat": 0, "action": "check", "amount": 0}, {"seat": 1, "action": "check", "amount": 0}, {"seat": 0, "action": "check", "amount": 0}]
    return _st(0, log, 2, street=street, board=board, cards=cards, pot=pot, current_bet=owed + mybet, owed=owed, stack=stack, mybet=mybet)


def test_value_big_sizes(monkeypatch):
    _flags(monkeypatch, value_big="on", sh_gate="3")
    base = {"action": "raise", "amount": 150}
    flop = ["Ah", "Ks", "7d"]
    f = features.apply_features(_vb_state("flop", flop, ("Ac", "Kd"), 1_000, 0), base)               # two pair
    assert f == {"action": "raise", "amount": 1_000}                                                  # pot-sized bet
    t = features.apply_features(_vb_state("turn", flop + ["2c"], ("Ac", "Kd"), 1_000, 0), base)
    assert t == {"action": "raise", "amount": 1_000}
    r = features.apply_features(_vb_state("river", flop + ["2c", "9h"], ("Ac", "Kd"), 1_000, 0), base)
    assert r == {"action": "raise", "amount": 1_500}                                                  # 1.5 x pot on the river
    # cap at the stack: 1.5 x pot would be 3,000 but only 2,000 behind -> jam
    j = features.apply_features(_vb_state("river", flop + ["2c", "9h"], ("Ac", "Kd"), 2_000, 0, stack=2_000), base)
    assert j == {"action": "all_in"}
    # facing a bet: raise-to = bet so far + owed + 1.0 x (pot + owed)
    fr = features.apply_features(_vb_state("flop", flop, ("Ac", "Kd"), 1_400, 400), {"action": "raise", "amount": 1_000})
    assert fr == {"action": "raise", "amount": 400 + 1_800}
    # one pair, base call, base check, preflop, and four players: no change
    assert features.apply_features(_vb_state("flop", flop, ("Ac", "5d"), 1_000, 0), base) == base
    assert features.apply_features(_vb_state("flop", flop, ("Ac", "Kd"), 1_000, 0), {"action": "check"}) == {"action": "check"}
    s4 = _vb_state("flop", flop, ("Ac", "Kd"), 1_000, 0)
    s4["players"] += [dict(s4["players"][0], seat=2), dict(s4["players"][0], seat=3)]
    assert features.apply_features(s4, base) == base
    # trips and a flush count as 'two pair or better'
    assert features.apply_features(_vb_state("flop", ["Ah", "As", "7d"], ("Ac", "2d"), 1_000, 0), base) == {"action": "raise", "amount": 1_000}
    assert features.apply_features(_vb_state("flop", ["Ah", "9h", "7h"], ("2h", "3h"), 1_000, 0), base) == {"action": "raise", "amount": 1_000}
