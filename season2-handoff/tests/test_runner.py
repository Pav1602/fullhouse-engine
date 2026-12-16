"""Tests for the paired match runner (bench/). Run: .venv/bin/python -m pytest tests/test_runner.py"""
import json
import os
import shutil
import sys
import textwrap
import time
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))

from bench import decks                                   # noqa: E402
from bench.compare import compare, build_specs, bootstrap_ci   # noqa: E402
from bench.runner import MatchSpec, run_specs, RUNS_ROOT, dedupe_ids   # noqa: E402

BOTS = S2 / "bots"
def b(name): return str(BOTS / name)
REFS = [b(n) for n in ("aggressor", "mathematician", "ref_bot_2", "shark", "template")]
WORKERS = 8      # house rule: at most 8 parallel matches


@pytest.fixture(autouse=True, scope="module")
def _clean_runs():
    yield
    for d in RUNS_ROOT.glob("test_*"):
        shutil.rmtree(d, ignore_errors=True)


def test_deck_reconstruction_matches_engine():
    """>= 1000 hands: reconstructed hole cards == revealed_cards at showdown, board == engine board."""
    sys.path.insert(0, str(S2 / "sandbox"))
    from sandbox.match import run_match
    order = [b(n) for n in ("mathematician", "template", "ref_bot_2", "shark", "aggressor", "skantbot8")]
    n_hands = n_show = n_board = 0
    for seed in range(1, 9):
        rot = seed % 6
        bots = order[rot:] + order[:rot]
        ids = [Path(x).name for x in bots]
        res = run_match("deck_s%d" % seed, dict(zip(ids, bots)), n_hands=200, seed=seed)
        prev = {i: 10000 for i in ids}
        net = {i: [] for i in ids}
        for h in res["hands"]:
            for i in ids:
                if i in h["final_stacks"]:
                    net[i].append(h["final_stacks"][i] - prev[i]); prev[i] = h["final_stacks"][i]
                else:
                    net[i].append(0)
        rec = decks.reconstruct_match(ids, net, seed, len(res["hands"]))
        assert len(rec) == len(res["hands"])
        for r, h in zip(rec, res["hands"]):
            assert r["alive"] == [i for i in h["final_stacks"]]          # seat order == engine alive order
            n_hands += 1
            board = h["community_cards"]
            assert r["board"][:len(board)] == board
            n_board += 1
            if h["showdown"]:
                assert len(board) == 5
                for bid, cards in h["revealed_cards"].items():
                    assert r["hole"][bid] == cards, (seed, h["hand_num"], bid)
                n_show += 1
    assert n_hands >= 1000, n_hands
    assert n_show >= 100, n_show
    print("hands=%d showdowns=%d" % (n_hands, n_show))


def test_same_spec_twice_identical_per_hand():
    bots = REFS + [b("skantbot8")]
    spec = lambda tag: MatchSpec(bots=bots[1:] + bots[:1], seed=5, hands=150, match_id="det", tag={"t": tag})
    r = run_specs([spec(1), spec(2)], run_id="test_det", workers=2, resume=False, progress=False)
    assert all(x["status"] == "ok" for x in r)
    assert r[0]["per_hand_net"] == r[1]["per_hand_net"]
    assert r[0]["chip_delta"] == r[1]["chip_delta"]
    assert sum(r[0]["chip_delta"].values()) == 0


def test_without_shim_unseeded_bots_differ():
    """Documents why the shim exists: aggressor/shark use unseeded random."""
    bots = REFS + [b("skantbot8")]
    sp = lambda: MatchSpec(bots=bots, seed=5, hands=150, match_id="noshim", shim=False)
    r = run_specs([sp(), MatchSpec(bots=bots, seed=5, hands=150, match_id="noshim", shim=False, tag={"x": 1})],
                  run_id="test_noshim", workers=2, resume=False, progress=False)
    assert r[0]["per_hand_net"] != r[1]["per_hand_net"]


@pytest.mark.parametrize("hero,table", [
    ("shark", ["aggressor", "mathematician", "ref_bot_2", "template", "skantbot8"]),
    ("skantbot8", ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]),
])
def test_compare_self_is_exactly_zero(hero, table):
    rep = compare(b(hero), b(hero), [[b(t) for t in table]], [1, 2, 3], 100, workers=WORKERS,
                  run_id="test_self_" + hero, timeout_s=300)
    assert rep["n_failed"] == 0
    diffs = rep["paired_match_diffs_chips"]
    assert len(diffs) == 3 * 6
    assert all(v == 0 for v in diffs.values()), {k: v for k, v in diffs.items() if v}
    assert rep["overall"]["diff_bb100"] == 0.0
    assert rep["overall"]["diff_ci95"] == (0.0, 0.0) or tuple(rep["overall"]["diff_ci95"]) == (0.0, 0.0)


def test_compare_a_vs_b_runs_and_reports():
    rep = compare(b("skantbot8"), b("shark"), [REFS], [1, 2], 50, workers=WORKERS, run_id="test_ab", timeout_s=300)
    assert rep["n_failed"] == 0 and rep["n_matches"] == 2 * 2 * 6
    assert rep["overall"]["n_clusters"] == 2
    assert rep["worst_table"] == 0
    # the five opponent seats + hero appear for both arms
    assert any(k.startswith("A:skantbot8") for k in rep["bots"]) and any(k.startswith("B:shark_hero") for k in rep["bots"])
    md = (RUNS_ROOT / "test_ab" / "compare.md").read_text()
    assert "BB/100" in md


def test_hero_seat_and_table_layout():
    specs = build_specs(b("skantbot8"), b("shark"), [REFS], [1], 10)
    assert len(specs) == 12
    for s in specs:
        r = s.resolved()
        assert len(r.ids) == 6 and len(set(r.ids)) == 6
        assert r.ids[r.tag["rot"]] == r.tag["hero"]
    a0, b0 = specs[0].resolved(), specs[1].resolved()
    assert a0.match_id == b0.match_id and a0.seed == b0.seed and a0.ids[0] != b0.ids[0]


def test_watchdog_kills_hung_match():
    hang = S2 / "results" / "runs" / "test_hang_bot"
    hang.mkdir(parents=True, exist_ok=True)
    (hang / "bot.py").write_text("import time\ntime.sleep(100000)\ndef decide(s):\n    return {'action':'fold'}\n")
    bots = REFS + [str(hang)]
    t0 = time.time()
    r = run_specs([MatchSpec(bots=bots, seed=1, hands=10, match_id="hang", shim=False)],
                  run_id="test_watchdog", workers=1, timeout_s=6, resume=False, progress=False)
    assert r[0]["status"] == "timeout"
    assert time.time() - t0 < 30
    time.sleep(1)
    left = []
    for pid in os.listdir("/proc"):
        if pid.isdigit():
            try:
                if b"test_hang_bot" in open("/proc/%s/environ" % pid, "rb").read():
                    left.append(pid)
            except OSError:
                pass
    assert left == [], "bot processes survived the watchdog: %s" % left
    line = json.loads((RUNS_ROOT / "test_watchdog" / "matches.jsonl").read_text().splitlines()[-1])
    assert line["status"] == "timeout"


def test_persisted_record_has_everything():
    run_specs([MatchSpec(bots=REFS + [b("skantbot8")], seed=2, hands=30, match_id="persist")],
              run_id="test_persist", workers=1, resume=False, progress=False)
    rec = json.loads((RUNS_ROOT / "test_persist" / "matches.jsonl").read_text().splitlines()[0])
    for k in ("spec", "chip_delta", "bot_errors", "duration_s", "per_hand_net", "decision_time", "status"):
        assert k in rec
    assert all(len(v) == rec["n_hands_played"] for v in rec["per_hand_net"].values())
    assert all(sum(v) == rec["chip_delta"][k] for k, v in rec["per_hand_net"].items())


def test_bootstrap_and_ids():
    m, lo, hi = bootstrap_ci([1.0, 2.0, 3.0, 4.0])
    assert lo <= m <= hi and m == 2.5
    assert dedupe_ids(["a", "b", "a"]) == ["a", "b", "a_2"]


CONTAINER = (S2 / "sandbox_local" / "docker").exists()


def test_pairing_fraction_sane():
    from bench import pairing
    from bench.compare import compare as _c
    _c(b("skantbot8"), b("shark"), [REFS], [1], 60, workers=6, run_id="test_pair", timeout_s=300)
    recs = pairing.load(RUNS_ROOT / "test_pair" / "matches.jsonl")
    rep = pairing.pairing(recs, 60, bin_size=30)
    assert 0 <= rep["overall"]["both"] <= rep["overall"]["board"] <= 1
    assert rep["by_hand_bin"][0]["board"] > 0


@pytest.mark.skipif(not CONTAINER, reason="no sandbox_local docker shim")
def test_container_mode_acceptance():
    """Official match.py in Docker mode (podman shim): seed shim works with /bot read-only, results deterministic
    and equal to subprocess mode."""
    bots = REFS + [b("skantbot8")]
    mk = lambda t: MatchSpec(bots=bots, seed=7, hands=100, match_id="ctr", tag={"t": t})
    c = run_specs([mk(1), mk(2)], run_id="test_ctr", workers=2, mode="docker", resume=False, progress=False, timeout_s=600)
    s = run_specs([mk(3)], run_id="test_ctr_sub", workers=1, mode="subprocess", resume=False, progress=False)
    assert all(r["status"] == "ok" for r in c + s), [r["detail"] for r in c + s]
    assert c[0]["per_hand_net"] == c[1]["per_hand_net"]
    assert c[0]["per_hand_net"] == s[0]["per_hand_net"]
    assert all(e == [] for e in c[0]["bot_errors"].values()), c[0]["bot_errors"]
    assert c[0]["mode"] == "docker"


# ---------------------------------------------------------------------------
# Container reuse mode (docker-pool). Needs the rootless podman shim; skip with `-m "not container"`.
# ---------------------------------------------------------------------------
PODMAN = (S2 / "sandbox_local" / "docker").exists()
container = pytest.mark.container
needs_podman = pytest.mark.skipif(not PODMAN, reason="podman shim unavailable")


@pytest.fixture(scope="module")
def pool_env():
    old = os.environ["PATH"]
    os.environ["PATH"] = str(S2 / "bench" / "container") + os.pathsep + old
    yield
    os.environ["PATH"] = old


@pytest.fixture
def probe_pool(pool_env, tmp_path):
    from bench.pool import ContainerPool
    from bench.seedshim import make_generic_shim
    pool = ContainerPool("test_probe_%d" % os.getpid())
    shim = make_generic_shim(tmp_path / "shim")
    yield pool, str(S2 / "tests" / "probe_bot"), str(shim)
    pool.close()
    from bench.pool import remove_by_label
    remove_by_label(pool.label)


@container
@needs_podman
def test_pool_isolation(probe_pool):
    from bench.container_probe import run_probe
    pool, bot_dir, shim = probe_pool
    # match 1
    (_, c), = pool.acquire([bot_dir], shim)
    r, _ = run_probe(c, "net")
    assert r["net"] == {"1.1.1.1": "failed", "8.8.8.8": "failed", "dns": "failed"}, r
    r, _ = run_probe(c, "write")
    assert r["write"] == {"/bot/x": "failed", "/shim/x": "failed", "/etc/x": "failed", "/x": "failed",
                          "/usr/x": "failed", "/home/x": "failed", "/tmp/ok": "WROTE",
                          "/dev/shm/ok": r["write"]["/dev/shm/ok"], "/var/tmp/ok": r["write"]["/var/tmp/ok"], "/run/ok": r["write"]["/run/ok"]}, r
    print("extra writable in a pool container (same flags as fresh):", {k: v for k, v in r["write"].items() if k in ("/dev/shm/ok", "/var/tmp/ok", "/run/ok")})
    r, _ = run_probe(c, "plant")
    assert r["planted"]
    r, _ = run_probe(c, "look")
    assert "marker" in r["tmp"] and any("sleep 100000" in p for p in r["procs"])     # the plant is really there
    pool.release([(bot_dir, c)])
    # match 2 reuses the SAME container (not a fresh one): everything planted must be gone
    (_, c2), = pool.acquire([bot_dir], shim)
    assert c2 == c, "container was not reused"
    r, _ = run_probe(c2, "look")
    assert r["tmp"] == [], r["tmp"]
    assert r["other_writable"] == {d: [] for d in r["other_writable"]}, r["other_writable"]
    assert not any("sleep 100000" in p or "time.time()" in p for p in r["procs"]), r["procs"]
    # memory limit enforced: probe is killed, never answers
    r, rc = run_probe(c2, "mem")
    assert r is None or r.get("mem") != "SURVIVED"
    pool.release([(bot_dir, c2)])
    # whatever the OOM did to the container, the next acquire hands out a working clean one
    (_, c3), = pool.acquire([bot_dir], shim)
    r, _ = run_probe(c3, "look")
    assert r["tmp"] == [] and r["probe"] == "look"
    pool.release([(bot_dir, c3)])


EQ_SPECS = None


def eq_specs():
    bots = REFS + [b("skantbot8")]
    return [MatchSpec(bots=bots[s % 6:] + bots[:s % 6], seed=100 + s, hands=60, match_id="cm%d" % s) for s in range(20)]


@container
@needs_podman
def test_modes_equivalent_20_matches():
    """20 seeded matches (our bots only): identical chips per hand in subprocess, docker and docker-pool.
    Fixed run ids with resume, so a re-run only redoes unfinished matches (container modes are slow)."""
    specs = eq_specs()
    sub = run_specs(specs, run_id="cm_subprocess", workers=3, mode="subprocess", progress=False)
    pool = run_specs(specs, run_id="cm_docker_pool", workers=3, mode="docker-pool", progress=False, timeout_s=3600)
    dock = run_specs(specs, run_id="cm_docker", workers=3, mode="docker", progress=False, timeout_s=3600)
    for name, rs in (("subprocess", sub), ("docker-pool", pool), ("docker", dock)):
        assert all(r["status"] == "ok" for r in rs), (name, [r["detail"] for r in rs if r["status"] != "ok"])
    same = lambda a, c: [r["per_hand_net"] for r in a] == [r["per_hand_net"] for r in c]
    assert same(sub, dock) and same(sub, pool)
    assert all(all(e == [] for e in r["bot_errors"].values()) for r in pool)
