"""skantbot9 anchor tests: the bundled bot must play exactly as skantbot8 did in the real event.

  .venv/bin/python -m pytest tests/test_s9_base.py -q

Fixtures are built on demand: tools/bundle.py builds
results/s9_equiv/{release,oldseed,debug}/skantbot9/bot.py; tools/record_s8.py records the real
action_request messages (results/s9_equiv/records.jsonl.gz, ~10 s).
"""
import gzip
import importlib.util
import json
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))

from bench.contract import contract as C                       # noqa: E402
from bench.compare import compare                              # noqa: E402
from bench.runner import MatchSpec, run_specs, RUNS_ROOT       # noqa: E402
from tools import bundle as B                                  # noqa: E402

REFS = [str(S2 / "bots" / n) for n in ("aggressor", "mathematician", "ref_bot_2", "shark", "template")]
RELEASE = S2 / "results" / "s9_equiv" / "release" / "skantbot9" / "bot.py"      # scratch build; bots/skantbot9 is never written by tests
OLDSEED = S2 / "results" / "s9_equiv" / "oldseed" / "skantbot9" / "bot.py"
DEBUG = S2 / "results" / "s9_equiv" / "debug" / "skantbot9" / "bot.py"
S8 = S2 / "bots" / "skantbot8" / "bot.py"
RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"


def _write(path, **flags):
    text, _ = B.build(**flags)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture(scope="session", autouse=True)
def bundles():
    _write(RELEASE)
    _write(OLDSEED, old_seeding=True)
    _write(DEBUG, debug=True)
    yield
    for d in RUNS_ROOT.glob("s9t_*"):
        shutil.rmtree(d, ignore_errors=True)


@pytest.fixture(scope="session")
def records():
    if not RECORDS.exists():
        from tools import record_s8
        record_s8.main([])
    by = {}
    with gzip.open(RECORDS, "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            by.setdefault(d["m"], []).append(d)
    return by


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _replay_match(args):
    """Fresh skantbot8 and fresh bundle per match (no hand_complete ever delivered); returns mismatches."""
    mid, states, bundle = args
    a = load(S8, "s8_" + mid)
    b = load(bundle, "s9_" + mid)
    assert b.decide({"type": "warmup"}) == {"ok": True}
    bad = []
    for st in states:
        ra = a.decide(json.loads(json.dumps(st)))
        rb = b.decide(json.loads(json.dumps(st)))
        if ra != rb:
            bad.append((mid, st["hand_id"], st["street"], ra, rb))
    return len(states), bad


def test_equivalence_with_skantbot8_on_real_messages(records):
    jobs = [(m, [r["state"] for r in recs], str(OLDSEED)) for m, recs in records.items()]
    with ProcessPoolExecutor(12) as ex:
        res = list(ex.map(_replay_match, jobs))
    total = sum(n for n, _ in res)
    bad = [x for _, b in res for x in b]
    print("equivalence: %d/%d identical (action and amount, whole reply dict) over %d matches" % (total - len(bad), total, len(jobs)))
    assert total >= 20000, total
    assert not bad, bad[:5]


def test_debug_copy_of_skantbot8_is_behaviourally_identical(records):
    dbg = S2 / "bots" / "skantbot8_debug" / "bot.py"
    a, b = load(S8, "s8_ref"), load(dbg, "s8_dbg")
    n = 0
    for recs in list(records.values())[:12]:
        for r in recs:
            ra = a.decide(json.loads(json.dumps(r["state"])))
            rb = b.decide(json.loads(json.dumps(r["state"])))
            rb.pop("_dbg", None)
            assert ra == rb
            n += 1
    assert n > 3000


def test_paired_compare_oldseed_bundle_vs_skantbot8_is_exactly_zero():
    rep = compare(str(OLDSEED.parent), str(S8.parent), [REFS], [1, 2], 200, workers=12,
                  run_id="s9t_paired", timeout_s=900)
    assert rep["n_failed"] == 0
    diffs = rep["paired_match_diffs_chips"]
    assert len(diffs) == 2 * 6
    assert all(v == 0 for v in diffs.values()), {k: v for k, v in diffs.items() if v}
    assert rep["overall"]["diff_bb100"] == 0.0
    assert tuple(rep["overall"]["diff_ci95"]) == (0.0, 0.0)


@pytest.mark.parametrize("path", [RELEASE, OLDSEED, DEBUG])
def test_bundle_passes_validator_and_contract_check(path):
    assert path.stat().st_size < 5 * 1024 * 1024
    r = C.check_bot(path)
    assert r["validator"]["passed"], r["validator"]
    assert r["static"]["ok"], r["static"]["findings"]
    assert r["dynamic"]["ok"], r["dynamic"]["findings"]
    assert r["dynamic_2027"]["ok"], r["dynamic_2027"]["findings"]


def test_bundle_is_deterministic_and_header_has_hash_and_flags():
    t1, h1 = B.build()
    t2, h2 = B.build()
    assert t1 == t2 and h1 == h2
    assert RELEASE.read_text(encoding="utf-8") == t1
    head = t1.split("\n")[:4]
    assert head[1] == "# content-sha256: " + h1
    assert "debug=False old_seeding=False" in head[2]
    assert "debug=True" in B.build(debug=True)[0].split("\n")[2]
    assert "old_seeding=True" in B.build(old_seeding=True)[0].split("\n")[2]


def test_release_never_emits_debug_key_and_has_no_file_or_stderr_io():
    src = RELEASE.read_text(encoding="utf-8")
    assert "_dbg" not in src and "DEBUG = False" in src and "OLD_SEEDING = False" in src
    import ast
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Import):
            assert not any(a.name.split(".")[0] in ("os", "sys") for a in n.names), ast.dump(n)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            assert n.func.id not in ("open", "print", "exec", "eval"), n.func.id
        if isinstance(n, ast.Attribute):
            assert n.attr not in ("stderr", "stdout"), n.attr


def _fresh_state(can_check=True):
    return {"type": "action_request", "hand_id": "g_h0001", "street": "flop", "seat_to_act": 0, "pot": 300,
            "community_cards": ["Th", "6s", "Ks"], "current_bet": 0 if can_check else 100, "min_raise_to": 200,
            "amount_owed": 0 if can_check else 100, "can_check": can_check, "your_cards": ["8c", "Js"],
            "your_stack": 9000, "your_bet_this_street": 0,
            "players": [{"seat": i, "bot_id": "p%d" % i, "stack": 9000, "state": "active", "is_folded": False,
                         "is_all_in": False, "bet_this_street": 0, "hole_cards": None} for i in range(3)],
            "action_log": [], "match_action_log": []}


@pytest.mark.parametrize("target", ["package", "bundle"])
def test_guard_injected_exception_and_slow_path_return_fallback_in_time(target):
    if target == "package":
        import s9.main as m
    else:
        m = load(RELEASE, "s9_guard")
    orig = m._pipeline

    def boom(state, budget):
        raise RuntimeError("injected")

    def slow(state, budget):                     # anytime loop that polls the budget, as real computations must
        while not budget.expired():
            time.sleep(0.005)
        return {"action": "call"}

    def illegal(state, budget):
        return {"action": "teleport"}

    try:
        m._pipeline = boom
        assert m.decide(_fresh_state(True)) == {"action": "check"}          # free: check
        assert m.decide(_fresh_state(False)) == {"action": "fold"}          # no base computed: fold
        m._pipeline = illegal
        assert m.decide(_fresh_state(False)) == {"action": "fold"}
        assert m.decide({"type": "action_request"}) == {"action": "fold"}   # malformed request: still no raise
        m._pipeline = slow
        for can_check, want in ((True, {"action": "check"}), (False, {"action": "call"})):   # base kept when not free
            t0 = time.perf_counter()
            got = m.decide(_fresh_state(can_check))
            dt = time.perf_counter() - t0
            assert got == want
            assert dt < m.CEILING_S + 0.25 and dt < 1.0, dt
    finally:
        m._pipeline = orig
    assert m.decide({"type": "warmup"}) == {"ok": True}


def test_guard_spent_budget_inside_real_code_still_gives_a_legal_action(records):
    m = load(RELEASE, "s9_zero_budget")
    m.CEILING_S = 0.0                             # budget is spent before the first Monte Carlo sample
    n = 0
    for recs in list(records.values())[:3]:
        for r in recs[:150]:
            st = r["state"]
            t0 = time.perf_counter()
            a = m.decide(json.loads(json.dumps(st)))
            assert time.perf_counter() - t0 < 0.5
            assert a["action"] in ("fold", "check", "call", "raise", "all_in")
            if st["can_check"]:
                assert a == {"action": "check"}
            n += 1
    assert n >= 300


def test_rng_same_private_history_same_stream_different_cards_different_stream():
    from s9.rng import PrivateRng

    def hand(hid, cards):
        return {"hand_id": hid, "your_cards": cards}

    def run(history, last=("h9", ["As", "Kd"]), n=8):
        r = PrivateRng()
        for hid, cards in history:
            r.begin_decision(hand(hid, cards))
        r.begin_decision(hand(*last))
        g = r.random()
        return r.seed(), [g.random() for _ in range(n)]

    hist = [("h1", ["2c", "7d"]), ("h2", ["Qs", "Qh"]), ("h3", ["9c", "Tc"])]
    assert run(hist) == run(hist)                                   # identical history: identical stream
    s_a, _ = run(hist)
    hist2 = [hist[0], ("h2", ["Qs", "Qd"]), hist[2]]                # one earlier hole card differs
    s_b, _ = run(hist2)
    assert s_a != s_b
    assert run(hist, last=("h9", ["As", "Kh"]))[0] != s_a           # this hand's cards differ
    assert run(hist, last=("h10", ["As", "Kd"]))[0] != s_a          # hand id differs
    assert run(hist + [("h4", ["3c", "3d"])])[0] != s_a             # more history
    assert run(hist, last=("h9", ["Kd", "As"]))[0] == s_a           # card order within a hand is irrelevant
    r = PrivateRng()
    r.begin_decision(hand("a", ["As", "Kd"])); s1 = r.seed()
    r.begin_decision(hand("a", ["As", "Kd"])); s2 = r.seed()
    assert s1 != s2                                                 # per-decision counter advances the stream
    assert PrivateRng().seed() == PrivateRng().seed()


def test_rng_release_seed_does_not_depend_on_what_opponents_can_see():
    """Same table, same hand id and seat, different private cards: the release bot's RNG differs."""
    m1, m2 = load(RELEASE, "s9_r1"), load(RELEASE, "s9_r2")
    s1, s2 = _fresh_state(), _fresh_state()
    s2["your_cards"] = ["8d", "Js"]
    m1.decide(s1); m2.decide(s2)
    g1, g2 = m1.get_hand_rng(s1), m2.get_hand_rng(s2)
    assert g1.random() != g2.random()
    old = load(OLDSEED, "s9_old")
    assert old.get_hand_rng(s1).random() == old.get_hand_rng(s2).random()    # old seeding: only hand id and seat


def _one_match(bot_dir, run_id, collect, monkeypatch):
    if collect:
        monkeypatch.setenv("BENCH_COLLECT_DBG", "1")
    else:
        monkeypatch.delenv("BENCH_COLLECT_DBG", raising=False)
    ids = ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]
    bots = REFS[:2] + [str(bot_dir)] + REFS[2:]
    ids = ids[:2] + [Path(bot_dir).name] + ids[2:]
    [r] = run_specs([MatchSpec(bots=bots, ids=ids, seed=7, hands=120, match_id="dbgproof")], run_id=run_id,
                    workers=1, resume=False, progress=False)
    assert r["status"] == "ok", r
    return r, Path(bot_dir).name


def test_counters_leave_the_real_sandbox_in_debug_build_only(monkeypatch):
    r, me = _one_match(DEBUG.parent, "s9t_dbg", True, monkeypatch)
    d = r["dbg"][me]
    n_dec = r["decision_time"][me]["n"]                       # decide() calls measured inside the shim
    assert d["replies"] == d["dbg_replies"] == d["counts"]["dbg.decisions"] == n_dec > 50
    assert r["bot_errors"][me] == []
    r, me = _one_match(RELEASE.parent, "s9t_rel", True, monkeypatch)
    d = r["dbg"][me]
    assert d["replies"] > 50 and d["dbg_replies"] == 0 and d["counts"] == {}
    r, me = _one_match(RELEASE.parent, "s9t_nocollect", False, monkeypatch)
    assert "dbg" not in r


def test_skantbot8_debug_counters_default_path_only():
    """12 seeded 400-hand official matches vs the reference bots, no hand_complete: zero non-default paths."""
    from tools import run_s8_debug
    res = run_s8_debug.run(S2 / "bots" / "skantbot8_debug", run_id="s9t_s8dbg")
    print(run_s8_debug.table(res))
    assert res["matches"] == 12 and res["failed"] == 0 and res["decisions"] > 2000
    ev = sum(v for k, v in res["counts"].items() if k.startswith("eval:"))
    nd = sum(v for k, v in res["counts"].items() if k.startswith("nondef:"))
    print("TOTAL evaluated %d non-default %d" % (ev, nd))
    assert ev > 0
    assert nd == 0, {k: v for k, v in res["counts"].items() if k.startswith("nondef:") and v}
