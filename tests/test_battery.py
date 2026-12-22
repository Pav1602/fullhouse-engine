"""bench/battery.py: adapters on stored data, the container lock with a fake holder, leg selection, spec rebuild against stored specs, the report on a tiny fixture. No container, no match."""
import json
import os
import subprocess
import sys
from pathlib import Path
import pytest
S2 = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S2), str(S2.parent)]
from bench import battery as B
from bench import runs as RUNS

EXP = S2 / "results/experiments"
F = B.load_fields()
EV12A, EV14A = "b8e47c408e856c89", "fbffdf7e0f060fe3"


def _canon(prefix):
    return [k for k in F["builds"] if k.startswith(prefix)][0]


# ---- builds and legs
def test_fields_and_build_resolution():
    assert set(F["legs"]) == set(B.KNOWN_LEGS) and B.KNOWN_LEGS[:5] == B.ALL_LEGS and "rivals" not in B.ALL_LEGS
    a = B.resolve_build(EXP / "v2/c/ev14a_log/bot.py", F)
    assert a["is_twin"] and a["canon"] == _canon(EV14A) and a["name"] == "ev14a"
    n = B.resolve_build(EXP / "v2/c/ev16r", F)
    assert not n["is_twin"] and n["canon"] == n["sha"] and n["name"] == "ev16r"


def test_leg_selection_and_seed_override():
    ns = type("A", (), {"legs": "nonsense", "bot_a": "x", "bot_b": "y", "twin": None, "seeds": 100, "report_only": True, "dry_run": False, "out": None, "workers": 4})
    with pytest.raises(SystemExit):
        B.cli_main(ns)
    assert B.leg_seeds("real6", F["legs"]["real6"], None) == {"*": list(range(14101, 14117))}
    assert B.leg_seeds("real6", F["legs"]["real6"], "5-6") == {"*": [5, 6]}
    assert B.leg_seeds("exploiters", F["legs"]["exploiters"], None)["hu"][:2] == [14711, 14712]


# ---- adapters on stored data
def test_adapters_read_stored_arms_in_place():
    leg = B.Leg("real6", F)
    st, desc = leg.stored(_canon(EV14A))
    assert len(st) == 576 and all(k in leg.universe() for k in st) and desc
    k = ("top64_a", 14101, 0)
    assert st[k]["seed"] == 14101 and st[k]["rot"] == 0 and st[k]["errs"] == 0
    assert leg.stored("0" * 64)[0] == {}                      # an unknown build has no stored arm
    l478 = B.Leg("real478", F)
    s478, _ = l478.stored(_canon(EV12A))
    assert len(s478) == 478
    own = B.Leg("own", F)
    so, _ = own.stored(_canon(EV14A))
    assert len(so) == 1248 and so["fx_house_s14801_r0"]["seed"] == 14801


def test_universe_sizes():
    sizes = {n: len(B.Leg(n, F).universe()) for n in B.ALL_LEGS}
    assert sizes == {"own": 1248, "exploiters": 2268, "real6": 576, "real478": 478, "llm": 288}


def _n(paths):
    """stored specs hold .../season2-handoff/... (the folder before the fold; it is now a symlink to the repo root): the same files"""
    return [str(b).replace("/season2-handoff/", "/") for b in paths]


@pytest.mark.parametrize("leg_name,build_prefix,hero_dir", [("real6", EV14A, "v2/c/ev14a_log"), ("llm", EV14A, "v2/c/ev14a_log")])
def test_rebuilt_specs_equal_stored_specs(leg_name, build_prefix, hero_dir):
    leg = B.Leg(leg_name, F)
    keys = list(leg.universe())[::37][:12]
    specs = {(s.tag["src"], s.match_id): s for s in B.build_specs(leg, S2 / hero_dir, "C", keys)}
    seen = 0
    for st in F["legs"][leg_name]["stored"][_canon(build_prefix)]:
        for lu in {k[0] for k in keys}:
            for d in RUNS.read_records(S2 / st["path"].format(lineup=lu)):
                sp = d["spec"]
                if (lu, sp["match_id"]) in specs and sp["tag"].get("arm") == st["arm"]:
                    s = specs[(lu, sp["match_id"])]
                    seen += 1
                    assert list(s.ids) == sp["ids"] and s.seed == sp["seed"] and s.hands == sp["hands"]
                    assert [Path(b).name for b in s.bots] == [Path(b).name for b in sp["bots"]]
                    assert _n(b for b, i in zip(s.bots, s.ids) if i != F["legs"][leg_name]["hero_id"]) == _n(b for b, i in zip(sp["bots"], sp["ids"]) if i != F["legs"][leg_name]["hero_id"])
                    assert (s.shim, s.engine, s.stable_decks, s.start_stacks) == (sp["shim"], sp["engine"], sp["stable_decks"], sp["start_stacks"])
                    assert {k: v for k, v in s.tag.items() if k not in ("arm", "src")} == {k: v for k, v in sp["tag"].items() if k not in ("arm", "src")}
    assert seen >= len(keys)


def test_rebuilt_478_specs_equal_stored_specs():
    leg = B.Leg("real478", F)
    keys = list(leg.universe())[::97][:5]
    specs = B.build_specs(leg, S2 / "results/experiments/v2/c/ev14a_log", "C", keys)
    assert len(specs) == len(keys)
    for s in specs:
        ok = [d for d in RUNS.read_records(S2 / "results/experiments/v2/t/legB_ev14a/runs/legB_ev14a") if d["spec"]["match_id"] == s.match_id and d["spec"]["tag"]["src"] == s.tag["src"] and d["status"] == "ok"]
        assert ok and _n(ok[0]["spec"]["bots"]) == _n(s.bots) and ok[0]["spec"]["ids"] == list(s.ids) and ok[0]["spec"]["seed"] == s.seed


def test_forbidden_bots_refused():
    leg = B.Leg("real6", F)
    with pytest.raises(SystemExit):
        B.build_specs(leg, S2 / "pool/val/x", "C", [("top64_a", 14101, 0)])


# ---- the lock, with a fake holder
def test_lock_waits_for_live_holder_and_takes_over_dead_one(tmp_path):
    lock = tmp_path / "container.lock"
    holder = subprocess.Popen(["sleep", "30"])
    try:
        lock.write_text(json.dumps({"pid": holder.pid, "leg": "fake_leg"}))
        waits = []
        a = B.ContainerLock("real6", path=lock, poll=0, conmon_fn=lambda: 0, sleep=lambda s: waits.append(s), log=lambda *x: None)
        assert a.acquire(max_wait=0) is False and a.held is False       # live holder: not taken
        assert json.loads(lock.read_text())["leg"] == "fake_leg"
    finally:
        holder.kill(); holder.wait()
    calls = []
    b = B.ContainerLock("real6", path=lock, poll=0, conmon_fn=lambda: (calls.append(1), 0)[1], sleep=lambda s: None, log=lambda *x: None)
    assert b.acquire(max_wait=0) is True                                  # holder dead: stale lock removed, then taken
    h = json.loads(lock.read_text())
    assert h["pid"] == os.getpid() and h["leg"] == "real6"
    c = B.ContainerLock("llm", path=lock, poll=0, conmon_fn=lambda: 0, sleep=lambda s: None, log=lambda *x: None)
    assert c.acquire(max_wait=0) is False                                 # two legs never overlap (holder = this process, alive)
    b.release()
    assert not lock.exists()
    assert c.acquire(max_wait=0) is True
    c.release()


def test_lock_waits_while_conmon_running(tmp_path):
    n = {"v": 2}
    sl = []
    def sleep(s):
        sl.append(s); n["v"] -= 1
    lk = B.ContainerLock("llm", path=tmp_path / "l", poll=7, conmon_fn=lambda: n["v"], sleep=sleep, log=lambda *x: None)
    assert lk.acquire() is True and sl == [7, 7]
    lk.release()
    with B.ContainerLock("llm", path=tmp_path / "l", conmon_fn=lambda: 0, log=lambda *x: None) as l2:
        assert l2.held and (tmp_path / "l").exists()
    assert not (tmp_path / "l").exists()


# ---- report on a tiny fixture: a self-compare is exactly zero, a shifted arm is shifted
def _fixture_leg():
    leg = B.Leg("llm", F)
    leg.cfg = dict(F["legs"]["llm"], lineups={"x": ["a"] * 5, "y": ["b"] * 5}, pools={"pooled (equal weight)": ["x", "y"]}, rotations=6)
    return leg


def _recs(shift=0):
    return {(lu, sd, r): {"chips": 1000 * (sd % 5) + 10 * r + shift, "final": 0 if (sd + r) % 7 == 0 else 12000, "errs": 0, "seed": sd, "rot": r}
            for lu in "xy" for sd in range(1, 9) for r in range(6)}


def test_report_fixture():
    leg = _fixture_leg()
    rows = B.analyse_leg(leg, _recs(), _recs())
    assert [r["group"] for r in rows] == ["x", "y", "pooled (equal weight)"]
    assert all(r["diff"] == (0.0, 0.0, 0.0) for r in rows)
    rows2 = B.analyse_leg(leg, _recs(), _recs(shift=400))
    assert rows2[-1]["diff"][0] == pytest.approx(1.0) and rows2[0]["matches"] == 48
    txt = B.report({"llm": rows2}, {"name": "r", "canon": "a" * 64}, {"name": "c", "canon": "b" * 64}, {})
    assert "## Summary across legs" in txt and "+1.00" in txt and "MATCH" not in txt.split("## Leg llm")[0]


def test_report_incomplete_seed_dropped():
    leg = _fixture_leg()
    R, C = _recs(), _recs(shift=400)
    del C[("x", 3, 5)]
    rows = B.analyse_leg(leg, R, C)
    assert rows[0]["clusters"] == 7 and rows[1]["clusters"] == 8


def test_match_unit_leg_reports_match_clusters():
    leg = B.Leg("real478", F)
    U = leg.universe()
    keys = list(U)[:40]
    R = {k: {"chips": 100 * i, "final": 10000, "errs": 0, "seed": 1, "rot": i % 6} for i, k in enumerate(keys)}
    C = {k: dict(v, chips=v["chips"] + 400) for k, v in R.items()}
    rows = B.analyse_leg(leg, R, C)
    assert rows[-1]["pooled"] and rows[-1]["diff"][0] == pytest.approx(1.0) and sum(r["matches"] for r in rows[:-1]) == 40


# ---- the rivals leg (develop rivals only)
def test_rivals_leg_universe_tables_and_refusals():
    import copy
    leg = B.Leg("rivals", F)
    U = leg.universe()
    assert len(U) == 288 and sorted({k[1] for k in U}) == list(range(16737, 16785)) and {k[0] for k in U} == {"r%d" % i for i in range(8)}
    assert all(sum(1 for k in U if k[0] == "r%d" % i) == 36 for i in range(8))
    from collections import Counter
    c = Counter(); names = set()
    for sd in range(16737, 16785):
        t = B.rival_table(leg.cfg, sd)
        assert len(t) == 5 and len(set(t)) == 5 and t == B.rival_table(leg.cfg, sd)
        names |= {x.split("/")[-1] for x in t}; c.update(x.split("/")[-1] for x in t)
    assert names == set(B.DEVELOP_RIVALS) and set(c.values()) == {30}          # each rival at 30 of the 48 tables
    # seat orders differ between seeds, and the hero sits in each seat once
    assert len({tuple(B.rival_table(leg.cfg, sd)) for sd in range(16737, 16745)}) > 1
    specs = B.build_specs(leg, S2 / "results/experiments/v2/c/ev16r_log", "C", [k for k in U if k[1] == 16737])
    assert len(specs) == 6 and sorted(s.tag["rot"] for s in specs) == list(range(6)) and all(s.bots[s.tag["rot"]].endswith("ev16r_log") for s in specs)
    assert all(len(set(s.ids)) == 6 and s.ids[s.tag["rot"]] == "ev12a_log" for s in specs)
    # refuses any other rival name: the four held for validation, the held-back half, an unknown name, a path trick
    for bad in ("t02_adaptive", "t04_counter", "t07_survivor", "t10_value", "u02_robust", "u06_bully", "u01_open_a", "x01_counter", "t13_new", "../val/t01_theory"):
        cfg = copy.deepcopy(leg.cfg); cfg["cycle"][0] = bad
        with pytest.raises(SystemExit):
            B.rival_table(cfg, 16737)
    cfg = copy.deepcopy(leg.cfg); cfg["cycle"] = list(B.DEVELOP_RIVALS)[:7] + ["t02_adaptive"]
    with pytest.raises(SystemExit):
        B.rival_table(cfg, 16737)
    # the leg is opt-in: the default battery does not contain it, an unknown leg is refused
    assert "rivals" in B.KNOWN_LEGS and "rivals" not in B.ALL_LEGS


def test_exploiters3_leg_new_members_only_and_cap():
    leg = B.Leg("exploiters3", F)
    U = leg.universe()
    assert {(k[0], k[1]) for k in U} == {("hu", "RT3_B1"), ("six", "RT3_B2"), ("hu", "RT3_B3"), ("six", "RT3_B3")}
    assert len(U) == 16 * 2 * (1 + 0 + 1) + 16 * 6 * (1 + 1)                  # hu: two orders x 16 seeds for B1 and B3; six: six rotations x 16 seeds for B2 and B3
    d3 = leg._drive3()
    assert all(m in d3.MEM for m in ("RT3_B1", "RT3_B2", "RT3_B3")) and "RT3_B1" not in d3.MEMBERS      # the 18 of the exploiters leg are untouched
    assert len(B.Leg("exploiters", F).universe()) == 2268
    from bench import ab
    assert ab.MAX_WORKERS == 14 and "min(workers, 4)" not in open(B.__file__).read()
