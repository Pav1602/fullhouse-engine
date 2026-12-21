"""
Front-door tests: last season's commands (sandbox/match.py, harness.cli compare) with --protocol {legacy,official}.

Own bots only: bots/skantbot8, season2-handoff/results/experiments/ev3/frozen/ev8u, house bots under season2-handoff/pool/house.
Run with an interpreter that has eval7 (season2-handoff/.venv/bin/python -m pytest tests/test_front_door.py -s).
Keep it small: at most 2 worker processes, at most 60 hands per match.
"""
import json
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
S2 = ROOT / "season2-handoff"
HOUSE = S2 / "pool" / "house"
SKB8 = ROOT / "bots" / "skantbot8" / "bot.py"
EV8U = S2 / "results" / "experiments" / "ev3" / "frozen" / "ev8u" / "bot.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
ENV = {**os.environ, "PYTHONHASHSEED": "0"}      # BENCH_SLOTS is left alone: the cap is machine-wide and shared with other runs

pytest.importorskip("eval7", reason="run with the season 2 venv (needs eval7)")


def _run(cmd, cwd=ROOT, check=True, timeout=170):
    p = subprocess.run([str(c) for c in cmd], cwd=str(cwd), env=ENV, capture_output=True, text=True, timeout=timeout)
    if check:
        assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
    return p


def _json_line(stdout):
    return json.loads([l for l in stdout.splitlines() if l.startswith("{")][-1])


# ---------------------------------------------------------------------------
# a. legacy unchanged
# ---------------------------------------------------------------------------

def test_a_legacy_output_unchanged():
    """Fixture = output of the untouched sandbox/match.py (run_match seed 7, 40 hands). duration_s is wall clock, so it is zeroed on both sides."""
    p = _run([sys.executable, "harness/match_cli.py", SKB8, HOUSE / "nlhe6-neutral-e0" / "bot.py",
              "--hands", 40, "--seed", 7, "--match-id", "fixture_legacy", "--json"])
    got = _json_line(p.stdout)
    got["duration_s"] = 0
    assert json.dumps(got) == (FIXTURES / "legacy_match_before.json").read_text().strip()
    # same with the explicit flag
    p2 = _run([sys.executable, "harness/match_cli.py", "--protocol", "legacy", SKB8, HOUSE / "nlhe6-neutral-e0" / "bot.py",
               "--hands", 40, "--seed", 7, "--match-id", "fixture_legacy", "--json"])
    got2 = _json_line(p2.stdout)
    got2["duration_s"] = 0
    assert got2 == got


# ---------------------------------------------------------------------------
# b. official == vendored official
# ---------------------------------------------------------------------------

def test_b_official_equals_vendored_official():
    bots = [EV8U.parent, HOUSE / "nlhe6-neutral-e0"]
    ours = _json_line(_run([sys.executable, "harness/match_cli.py", "--protocol", "official", *bots,
                            "--hands", 60, "--seed", 7, "--match-id", "m", "--json"]).stdout)
    direct = _json_line(_run([sys.executable, "sandbox/match.py", *bots, "--hands", 60, "--seed", 7, "--match-id", "m", "--json"], cwd=S2).stdout)
    assert ours["final_stacks"] == direct["final_stacks"]
    assert ours["chip_delta"] == direct["chip_delta"] and ours["n_hands"] == direct["n_hands"]
    assert "seed" not in ours                      # same keys as the legacy json format
    assert set(ours) == {"match_id", "n_hands", "duration_s", "final_stacks", "chip_delta", "bot_errors"}


def test_guard_third_party_needs_container():
    p = _run([sys.executable, "harness/match_cli.py", "--protocol", "official", HOUSE / "nlhe6-neutral-e0",
              S2 / "pool" / "candidates" / "nobody_bot", "--hands", 5, "--json"], check=False)
    assert p.returncode != 0 and "REFUSED" in (p.stdout + p.stderr) and "container" in (p.stdout + p.stderr)


# ---------------------------------------------------------------------------
# c. real self-compare, official protocol
# ---------------------------------------------------------------------------

TABLE = [HOUSE / n for n in ("nlhe6-neutral-e0", "nlhe6-tight-e0", "nlhe6-loose-e0", "nlhe6-aggressive-e0", "nlhe6-neutral-e1-s0")]


def test_c_official_self_compare_is_exactly_zero(tmp_path):
    a, b = tmp_path / "a" / "ev8u", tmp_path / "b" / "ev8u"      # same file name, byte-identical, different paths
    for d in (a, b):
        d.mkdir(parents=True)
        shutil.copy(EV8U, d / "bot.py")
    assert (a / "bot.py").read_bytes() == (b / "bot.py").read_bytes() and a.resolve() != b.resolve()
    out = tmp_path / "out"
    p = _run([sys.executable, "-m", "harness.cli", "compare", "--protocol", "official", a / "bot.py", b / "bot.py",
              "--table", *TABLE, "--seeds", 3, "--hands", 20, "--workers", 2,
              "--runs-root", tmp_path / "runs", "--out-dir", out, "--run-id", "selfcmp"])
    print(p.stdout)
    rep = json.loads((out / "compare.json").read_text())
    diffs = rep["paired_match_diffs_chips"]
    assert len(diffs) == 3 * 6 and rep["n_failed"] == 0                 # 3 seeds x 6 rotations
    assert all(v == 0.0 for v in diffs.values()), diffs
    assert rep["overall"]["diff_bb100"] == 0.0 and rep["overall"]["diff_ci95"] == [0.0, 0.0]
    assert "Seeds: 3" in p.stdout and "rotations per seed: 6" in p.stdout and "bootstrap 95% interval" in p.stdout


# ---------------------------------------------------------------------------
# d. the same self-compare on the LEGACY harness path (no same-path shortcut): record, do not assert zero
# ---------------------------------------------------------------------------

_CHILD = r"""
import sys, json
sys.path.insert(0, %(root)r)
import harness.match_runner as M
tasks = json.loads(sys.argv[1])
for t in tasks:
    mid, bots, seed, nh = t
    r = M._run_one_match_inproc((mid, bots, seed, nh, {}))
print(json.dumps([[h["hand_num"], h["action_log"], h["final_stacks"]] for h in r["hands"]]))
"""
_POOL6 = ["nlhe6-neutral-e0", "nlhe6-tight-e0", "nlhe6-loose-e0", "nlhe6-aggressive-e0", "nlhe6-neutral-e1-s0", "nlhe6-loose-e1-s0"]


def _legacy_tasks(bot_path, n_seeds, n_tables, n_hands, pool):
    """Same table / seat / match-id recipe as harness.match_runner._compare_6max (match_runner.py:~485-525)."""
    keys = list(pool)
    out = []
    for i in range(n_seeds):
        for t in range(n_tables):
            opp = random.Random(f"{i}_{t}").sample(keys, 5)
            tid = "table_" + "_".join(sorted(opp))
            S = random.Random(f"seat_{i}_{t}").randint(0, 5)
            for tag, seat in (("norm", S), ("swap", (S + 3) % 6)):
                bd, oi = {}, 0
                for pos in range(6):
                    if pos == seat:
                        bd[f"test_bot_{pos}"] = str(bot_path)
                    else:
                        bd[f"{opp[oi]}_{pos}"] = pool[opp[oi]]
                        oi += 1
                out.append((f"cmp_{tid}_{i}_{tag}", bd, i, n_hands))
    return out


def _child(tasks):
    p = subprocess.run([sys.executable, "-c", _CHILD % {"root": str(ROOT)}, json.dumps(tasks)], env=ENV, capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr[-1500:]
    return json.loads(p.stdout.splitlines()[-1])


def test_d_legacy_self_compare_without_shortcut(tmp_path, capsys):
    sys.path.insert(0, str(ROOT))
    from harness.match_runner import compare
    a, b = tmp_path / "a" / "skantbot8", tmp_path / "b" / "skantbot8"
    for d in (a, b):
        d.mkdir(parents=True)
        shutil.copy(SKB8, d / "bot.py")
    assert str(a / "bot.py") != str(b / "bot.py")                       # so match_runner.py:559-566 shortcut is not taken
    pool = {n: str(HOUSE / n / "bot.py") for n in _POOL6}
    res = compare(str(a / "bot.py"), str(b / "bot.py"), pool, n_seeds=3, n_hands=30, mode="6max", n_tables=2, max_concurrent_matches=2)
    diffs = {k: v["paired_diff_mean"] for k, v in res.items()}
    record = {"paired_diff_mean_by_table": diffs, "all_zero": all(v == 0.0 for v in diffs.values()),
              "note": "2 worker processes: which worker runs which match varies from run to run, so this record can differ between runs"}

    # Deterministic demonstration of the cause: one skantbot8 copy, one match X, run (1) alone in a fresh process and (2) after another match Y
    # in the same process (what a pool worker does). Any X whose decisions differ proves order dependence; scan Y for the first that does.
    tasks = _legacy_tasks(a / "bot.py", 3, 2, 30, pool)
    found = None
    for xi in range(len(tasks)):
        fresh = _child([tasks[xi]])
        for yi in range(len(tasks)):
            if yi == xi:
                continue
            after = _child([tasks[yi], tasks[xi]])
            for h, (p, q) in enumerate(zip(fresh, after)):
                if p != q:
                    k = next((k for k, (u, v) in enumerate(zip(p[1], q[1])) if u != v), None)
                    seats = list(tasks[xi][1])
                    shared = sorted(k2 for k2 in set(tasks[xi][1]) & set(tasks[yi][1]) if not k2.startswith("test_bot"))
                    found = {"match_X": tasks[xi][0], "after_match_Y": tasks[yi][0], "first_diverging_hand": h, "action_index": k,
                             "X_alone_action": p[1][k] if k is not None else None, "X_after_Y_action": q[1][k] if k is not None else None,
                             "acting_seat_name": seats[p[1][k]["seat"]] if k is not None else None,
                             "opponent_ids_present_in_both_matches": shared}
                    break
            if found:
                break
        if found:
            break
    record["order_dependence_demo"] = found
    if os.environ.get("REGENERATE_FIXTURES") == "1":      # off by default: a normal run never writes into tests/fixtures/
        (FIXTURES / "legacy_selfcompare_d.json").write_text(json.dumps(record, indent=1) + "\n")
    with capsys.disabled():
        print("\n[test d] paired differences (copy A vs copy B of skantbot8, legacy harness):", json.dumps(diffs, indent=1))
        print("[test d] all exactly zero:", record["all_zero"])
        print("[test d] order-dependence demo:", json.dumps(found, indent=1))
    assert set(res) and len(diffs) >= 1                                  # recorded, not judged
    assert found is not None, "expected a skantbot8 decision to depend on the preceding match in the same process"


# ---------------------------------------------------------------------------
# e. refusals
# ---------------------------------------------------------------------------

def _validate_table_scenario():
    from importlib import util
    spec = util.spec_from_file_location("fh_official", ROOT / "harness" / "official.py")
    m = util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.find_scenario("validate_one_neutral")


def test_e_validate_scenario_refused_without_flag(tmp_path):
    scn = _validate_table_scenario()
    assert scn["split"] == "validate"                                   # the bench's own recipe says so
    a = tmp_path / "a" / "ev8u"
    a.mkdir(parents=True)
    shutil.copy(EV8U, a / "bot.py")
    p = _run([sys.executable, "-m", "harness.cli", "compare", "--protocol", "official", a / "bot.py", a / "bot.py",
              "--scenario", "validate_one_neutral", "--seeds", 1, "--hands", 5, "--runs-root", tmp_path / "runs"], check=False, timeout=60)
    assert p.returncode != 0 and "REFUSED" in (p.stdout + p.stderr) and "validate" in (p.stdout + p.stderr)
    assert not (tmp_path / "runs").exists() or not any((tmp_path / "runs").iterdir())     # nothing was run
    # a table containing a validate-split house bot (e2 level) is refused too
    t = [str(x) for x in TABLE[:4]] + [str(HOUSE / "nlhe6-neutral-e2-s0")]
    p = _run([sys.executable, "-m", "harness.cli", "compare", "--protocol", "official", a / "bot.py", a / "bot.py",
              "--table", *t, "--seeds", 1, "--hands", 5, "--runs-root", tmp_path / "runs"], check=False, timeout=60)
    assert p.returncode != 0 and "REFUSED" in (p.stdout + p.stderr) and "validate" in (p.stdout + p.stderr)


# ---------------------------------------------------------------------------
# f. --seed-start, lineup key cycling, guard provenance, season 2 pools in load_pool
# ---------------------------------------------------------------------------

def _off():
    sys.path.insert(0, str(ROOT)) if str(ROOT) not in sys.path else None
    from harness import official
    return official


def test_f_lineup_key_cycles_inside_stored_range():
    off = _off()
    listed = {"kind": "listed", "lineups": {str(i): ["x"] for i in range(1, 121)}}
    assert [off.lineup_key(listed, s) for s in (1, 7, 120)] == [1, 7, 120]          # inside the stored range: the seed itself
    assert [off.lineup_key(listed, s) for s in (121, 122, 240, 241)] == [1, 2, 120, 1]
    assert off.lineup_key({"kind": "one_type"}, 5000) == 5000                         # computed scenarios take any seed


def test_f_guard_tells_generated_from_third_party_by_register():
    off = _off()
    for own in (S2 / "pool" / "virtual" / "meta" / "blind_caller", S2 / "pool" / "virtual" / "ghosts" / "bots" / "field_avg", HOUSE / "nlhe6-neutral-e0"):
        assert not off.is_third_party(own), own
    reg = json.loads((S2 / "pool" / "registry.json").read_text())
    assert off.is_third_party(S2 / reg[0]["path"])                                    # registered third-party bot
    assert off.is_third_party(S2 / "pool" / "candidates" / "nobody_bot")
    assert off.is_third_party(S2 / "pool" / "staged_husky" / "x")
    assert off.is_third_party(S2 / "pool" / "unknown_dir" / "x")                       # no provenance: stays strict
    off.require_container([S2 / "pool" / "virtual" / "meta" / "blind_caller"], False)  # stand-in: allowed in-process
    with pytest.raises(SystemExit, match="REFUSED"):
        off.require_container([S2 / "pool" / "candidates" / "nobody_bot"], False)
    off.require_container([S2 / "pool" / "candidates" / "nobody_bot"], True)           # container mode: allowed


def test_f_load_pool_season2_splits():
    _off()
    from harness.opponents.registry import load_pool, validate_pool
    from harness.opponents.season2 import pool_hash, scenario_names
    pool = load_pool(season2="develop")
    validate_pool(pool)
    assert "nlhe6-neutral-e0" in pool and "nlhe6-neutral-e2-s0" not in pool and len(pool) > 50
    assert len(pool_hash(pool)) == 16 and pool_hash(pool) == pool_hash(dict(reversed(list(pool.items()))))
    assert "develop_one_neutral" in scenario_names("develop")
    log = S2 / "SEALED_LOG.md"
    before = log.read_bytes() if log.exists() else None
    for split in ("validate", "sealed"):
        with pytest.raises(SystemExit, match="REFUSED"):
            load_pool(season2=split)
        with pytest.raises(SystemExit, match="REFUSED"):
            scenario_names(split)
    assert (log.read_bytes() if log.exists() else None) == before                     # refusal path writes nothing


def test_f_seed_start_equals_runner_direct(tmp_path, monkeypatch):
    off = _off()
    bc, br, _ = off.import_bench()
    out = tmp_path / "out"
    p = _run([sys.executable, "-m", "harness.cli", "compare", "--protocol", "official", EV8U, SKB8, "--table", *TABLE,
              "--seeds", 2, "--seed-start", 5, "--hands", 60, "--workers", 2,
              "--runs-root", tmp_path / "runs", "--out-dir", out, "--run-id", "cli"], timeout=600)
    assert "engine seeds 5..6" in p.stdout and "Seeds: 2" in p.stdout
    rep = json.loads((out / "compare.json").read_text())
    assert rep["seeds"] == [5, 6]
    monkeypatch.setattr(br, "RUNS_ROOT", tmp_path / "direct_runs")
    specs = bc.build_specs(off.hero_dir(EV8U), off.hero_dir(SKB8), [[str(t) for t in TABLE]], [5, 6], 60)
    recs = br.run_specs(specs, run_id="direct", workers=2, mode="subprocess", progress=False)
    direct = bc.analyse(recs, 60)
    assert rep["paired_match_diffs_chips"] == direct["paired_match_diffs_chips"]       # same match ids, same chip results
    assert rep["overall"]["A_bb100"] == direct["overall"]["A_bb100"] and rep["overall"]["B_bb100"] == direct["overall"]["B_bb100"]
    def stacks(path):
        rows = [json.loads(l) for l in (path / "matches.jsonl").read_text().splitlines()]
        return {r["spec"]["match_id"] + "/" + r["spec"]["tag"]["arm"]: r["final_stacks"] for r in rows}
    cli_stacks = stacks(tmp_path / "runs" / "cli")
    assert cli_stacks == stacks(tmp_path / "direct_runs" / "direct")                    # final stacks equal, match by match
    assert len(cli_stacks) == 2 * 6 * 2 and {k.split("_")[2] for k in cli_stacks} == {"s5", "s6"}   # seeds 5 and 6 only
