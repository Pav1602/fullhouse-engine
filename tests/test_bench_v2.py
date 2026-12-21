"""Bench v2: the --engine switch (2026 / 2027) and --stable-decks (EXPLORATION ONLY, not the official dealing).

Run: .venv/bin/python -m pytest tests/test_bench_v2.py -q
"""
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))

from bench import decks                                          # noqa: E402
from bench.runner import MatchSpec, run_specs, RUNS_ROOT        # noqa: E402
from bench.seedshim import make_shim                              # noqa: E402

REFS = [str(S2 / "bots" / n) for n in ("aggressor", "mathematician", "ref_bot_2", "shark", "template")]
SK8 = str(S2 / "bots" / "skantbot8")
SIX = REFS + [SK8]


@pytest.fixture(autouse=True, scope="module")
def _clean_runs():
    yield
    for d in RUNS_ROOT.glob("test_*"):
        shutil.rmtree(d, ignore_errors=True)


def _run(specs, rid):
    r = run_specs(specs, run_id="test_v2_" + rid, workers=6, resume=False, progress=False)
    assert all(x["status"] == "ok" for x in r), [x["detail"] for x in r]
    return r


# ---- engine switch ----------------------------------------------------------------

def test_engine_switch_selects_the_2027_code(tmp_path):
    """A probe bot folds if the request carries `small_blind` (2027 only) and calls otherwise."""
    d = tmp_path / "probe"
    d.mkdir()
    (d / "bot.py").write_text(textwrap.dedent('''
        def decide(s):
            if s.get("type") != "action_request":
                return {"ok": True}
            if "small_blind" in s:
                return {"action": "fold"}
            return {"action": "check"} if s["can_check"] else {"action": "call"}
    '''))
    bots = REFS[:5] + [str(d)]
    r26, r27 = _run([MatchSpec(bots=bots, seed=3, hands=60, engine="2026", match_id="sw"),
                     MatchSpec(bots=bots, seed=3, hands=60, engine="2027", match_id="sw")], "switch")
    assert r26["spec"]["engine"] == "2026" and r27["spec"]["engine"] == "2027"
    assert r27["chip_delta"]["probe"] < 0                       # folded every hand on 2027
    assert r27["chip_delta"]["probe"] != r26["chip_delta"]["probe"]
    assert sum(r27["chip_delta"].values()) == 0 and sum(r26["chip_delta"].values()) == 0


def test_2026_default_unchanged_keys_and_results():
    s = MatchSpec(bots=SIX, seed=1, hands=10)
    s2 = MatchSpec(bots=SIX, seed=1, hands=10, engine="2026", stable_decks=False)
    assert s.key() == s2.key()                                   # old resume files stay valid
    assert MatchSpec(bots=SIX, seed=1, hands=10, engine="2027").key() != s.key()
    assert MatchSpec(bots=SIX, seed=1, hands=10, stable_decks=True).key() != s.key()


# ---- stable decks -----------------------------------------------------------------

def _direct_official(seed, hands, bots):
    """The unmodified official run_match (2026), same shims as the runner: the 'before' behaviour."""
    from sandbox.match import run_match
    ids = [Path(b).name for b in bots]
    tmp = Path(tempfile.mkdtemp())
    try:
        paths = {i: str(make_shim(b, i, seed, tmp, copy_real=False)) for i, b in zip(ids, bots)}
        res = run_match("direct", paths, n_hands=hands, seed=seed)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return res, ids


def test_stable_off_matches_official_per_hand():
    """(i) stable decks off: per-hand results equal the official engine run directly."""
    seed, hands = 5, 150
    res, ids = _direct_official(seed, hands, SIX)
    spec = MatchSpec(bots=SIX, seed=seed, hands=hands, match_id="direct", stable_decks=False)
    r = _run([spec], "off")[0]
    prev = {i: 10000 for i in ids}
    net = {i: [] for i in ids}
    for h in res["hands"]:
        for i in ids:
            if i in h["final_stacks"]:
                net[i].append(h["final_stacks"][i] - prev[i]); prev[i] = h["final_stacks"][i]
            else:
                net[i].append(0)
    assert r["per_hand_net"] == net
    assert r["chip_delta"] == res["chip_delta"]


def test_stable_on_is_identical_to_official_until_the_first_bust():
    """With nobody busted the seat-stable deal IS the official deal: per-hand results equal up to and including the first bust hand."""
    seeds = range(1, 7)
    specs = []
    for sd in seeds:
        specs += [MatchSpec(bots=SIX, seed=sd, hands=400, match_id="nb%d" % sd),
                  MatchSpec(bots=SIX, seed=sd, hands=400, match_id="nb%d" % sd, stable_decks=True)]
    rs = _run(specs, "nobust")
    compared = 0
    for off, on in zip(rs[0::2], rs[1::2]):
        ids = off["spec"]["ids"]
        stacks = {i: 10000 for i in ids}
        first = off["n_hands_played"] - 1
        for h in range(off["n_hands_played"]):
            for i in ids:
                stacks[i] += off["per_hand_net"][i][h]
            if min(stacks.values()) == 0:
                first = h
                break
        for i in ids:
            assert off["per_hand_net"][i][:first + 1] == on["per_hand_net"][i][:first + 1], off["spec"]["seed"]
        compared += first + 1
        assert sum(on["chip_delta"].values()) == 0
    assert compared >= 30, compared


def _recorded_match(seed, hands, hero_dir, stable, engine="2026"):
    """In-process match that records, per hand, the ENGINE's own hole cards (by original seat) and the next five deck cards (board)."""
    code = textwrap.dedent('''
        import json, sys, tempfile, shutil
        from pathlib import Path
        sys.path.insert(0, %(s2)r)
        import sandbox.match as M
        from bench.seedshim import make_shim
        from bench.stable_engine import install
        ids = %(ids)r
        bots = %(bots)r
        rec = {}
        if %(stable)r:
            install(M, ids)
        base = M.PokerEngine
        class Rec(base):
            def start_hand(self):
                st = super().start_hand()
                rec[self.hand_id] = {"hole": {p.bot_id: [str(c) for c in p.hole_cards] for p in self.players},
                                     "board": [str(c) for c in self._deck_cards[self._deck_idx:self._deck_idx + 5]]}
                return st
        M.PokerEngine = Rec
        tmp = Path(tempfile.mkdtemp())
        paths = {i: str(make_shim(b, i, %(seed)d, tmp, copy_real=False)) for i, b in zip(ids, bots)}
        res = M.run_match("pm", paths, n_hands=%(hands)d, seed=%(seed)d)
        shutil.rmtree(tmp, ignore_errors=True)
        print(json.dumps({"rec": rec, "final": res["final_stacks"], "n": res["n_hands"]}))
    ''') % {"s2": str(S2), "ids": ["p0", "p1", "p2", "p3", "p4", "p5"],
            "bots": REFS[:0] + [hero_dir] + REFS, "stable": stable, "seed": seed, "hands": hands}
    code = code.replace("['p0', 'p1', 'p2', 'p3', 'p4', 'p5']", "['p0', 'p1', 'p2', 'p3', 'p4', 'p5']")
    env = {**os.environ, "PYTHONHASHSEED": "0", "USE_DOCKER": "false"}
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=str(S2), timeout=600)
    assert p.returncode == 0, p.stderr[-800:]
    import json
    return json.loads(p.stdout.strip().splitlines()[-1])


def test_stable_decks_make_paired_hero_cards_and_board_identical():
    """(ii) paired A (skantbot8) and B (shark) in seat 0, same seed: identical hero cards and board for every hand both played
    with stable decks; official dealing diverges once the two matches differ in who has busted. The engine's own cards are compared."""
    # 6 original seats: the engine id list is p0..p5 (hero p0 is skantbot8 or shark; the five reference bots follow)
    n_diverged_official = 0
    for seed in (1, 2, 3):
        res = {}
        for stable in (False, True):
            a = _recorded_match(seed, 400, SK8, stable)
            b = _recorded_match(seed, 400, str(S2 / "bots" / "shark"), stable)
            # hands both matches played in which the hero is still alive in both (a busted hero is dealt nothing)
            common = [h for h in sorted(set(a["rec"]) & set(b["rec"]))
                      if "p0" in a["rec"][h]["hole"] and "p0" in b["rec"][h]["hole"]]
            assert len(common) > 20
            same = 0
            for h in common:
                ha, hb = a["rec"][h], b["rec"][h]
                same += ha["hole"].get("p0") == hb["hole"].get("p0") and ha["board"] == hb["board"]
            res[stable] = (same, len(common))
        same_on, n_on = res[True]
        assert same_on == n_on, ("stable decks must give 1.0", seed, res)
        if res[False][0] < res[False][1]:
            n_diverged_official += 1
        print("seed", seed, "official identical %d/%d, stable %d/%d" % (res[False] + res[True]))
    assert n_diverged_official >= 1, "the test never exercised a bust divergence"


def test_stable_decks_conserve_chips_and_match_reconstruction():
    seed = 3
    r = _run([MatchSpec(bots=SIX, seed=seed, hands=400, match_id="cons", stable_decks=True)], "cons")[0]
    assert sum(r["final_stacks"].values()) == 60000
    assert min(r["final_stacks"].values()) == 0, "want a bust in this match"
    ids = r["spec"]["ids"]
    rec = decks.reconstruct_match(ids, r["per_hand_net"], seed, r["n_hands_played"], stable=True)
    # an all-in showdown reveals real cards: compare the first few against the stable reconstruction through a direct run
    out = _recorded_match(seed, 400, SIX[0], True)
    assert sum(out["final"].values()) == 60000
    rec_ids = ["p0", "p1", "p2", "p3", "p4", "p5"]
    for h, v in list(out["rec"].items()):
        n = int(h.rsplit("_h", 1)[1])
        d = decks.deal_stable(seed, n, 6)
        for pid, cards in v["hole"].items():
            assert d["hole"][rec_ids.index(pid)] == cards
        assert d["board"] == v["board"]
    assert len(rec) == r["n_hands_played"]


@pytest.mark.parametrize("which", ["2026", "2027"])
def test_official_engine_tests_pass_under_the_subclass(which):
    """(iii) the official engine test files, unchanged, with PokerEngine replaced by the stable subclass."""
    root = S2 if which == "2026" else S2 / "engine_2027"
    files = ["tests/test_engine.py"] if which == "2026" else ["tests/test_engine.py", "tests/test_rules.py", "tests/test_tournament.py"]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(S2 / "tests" / "helpers"), str(S2)])}
    p = subprocess.run([sys.executable, "-m", "pytest", "-p", "stable_plugin", "-q", "-p", "no:cacheprovider"] + files,
                       cwd=str(root), env=env, capture_output=True, text=True, timeout=600)
    print(p.stdout[-600:])
    assert p.returncode == 0, p.stdout[-1500:] + p.stderr[-500:]
    assert "passed" in p.stdout
