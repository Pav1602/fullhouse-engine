"""harness/stats.py against the six season 2 helpers it replaces.  Old helpers are imported (or, for a script that runs on import,
extracted with ast) from their own files; nothing is copied.  Read-only: no bytecode is written next to the old files."""
import ast
import importlib
import importlib.util
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pytest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
S2 = ROOT / "season2-handoff"
sys.path.insert(0, str(ROOT))
from harness import stats  # noqa: E402

pytestmark = pytest.mark.skipif(not S2.exists(), reason="season2-handoff not present")
TOL = 1e-12


def same(x, y, tol=TOL):
    if isinstance(x, (list, tuple)):
        assert len(x) == len(y)
        return all(same(a, b, tol) for a, b in zip(x, y))
    if isinstance(x, float) and math.isnan(x):
        return isinstance(y, float) and math.isnan(y)
    return abs(x - y) <= tol * max(1.0, abs(x))


def by_path(name, rel):
    spec = importlib.util.spec_from_file_location(name, str(S2 / rel))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def old():
    sys.path.insert(0, str(S2))
    mods = {
        "compare": importlib.import_module("bench.compare"),
        "scorecard": importlib.import_module("bench.scorecard"),
        "gate_table": by_path("old_gate_table", "tools/gate1/gate_table.py"),
        "gate2": importlib.import_module("tools.gate2.gate2_report"),
        "lib3": by_path("old_lib3", "results/experiments/ev3/lib3.py"),
    }
    # analyze4.py runs main() at import: take only the functions we need, straight from its source
    src = (S2 / "results/experiments/ev4/analyze4.py").read_text()
    tree = ast.parse(src)
    keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("paired", "is_bad", "expected")]
    assert {n.name for n in keep} == {"paired", "is_bad", "expected"}
    lib3 = mods["lib3"]
    ns = {"defaultdict": defaultdict, "boot": lib3.boot, "key": lib3.key, "H": lib3.H}
    exec(compile(ast.Module(body=keep, type_ignores=[]), "analyze4_functions", "exec"), ns)
    mods["analyze4"] = ns
    return mods


ARRAYS = []
_r = random.Random(11)
for n in (0, 1, 2, 3, 5, 10, 57):
    ARRAYS.append([round(_r.gauss(20, 300), 3) for _ in range(n)])
ARRAYS.append([4.0] * 6)


# ------------------------------------------------------------------ plain bootstrap (python engine)
@pytest.mark.parametrize("vals", ARRAYS)
def test_bootstrap_ci_equals_compare(old, vals):
    assert same(old["compare"].bootstrap_ci(vals), stats.bootstrap_ci(vals, n_boot=10000, seed=12345))
    assert same(old["compare"].bootstrap_ci(vals, 500, 3, 0.1), stats.bootstrap_ci(vals, 500, 3, 0.1))


@pytest.mark.parametrize("vals", ARRAYS)
def test_bootstrap_ci_equals_scorecard_and_gate2(old, vals):
    assert same(old["scorecard"].boot(vals), stats.bootstrap_ci(vals, n_boot=4000, seed=12345))
    assert same(old["scorecard"].boot(vals, 700, 9), stats.bootstrap_ci(vals, 700, 9))
    assert same(old["gate2"].boot(vals), stats.bootstrap_ci(vals, n_boot=4000, seed=old["gate2"].SEED))


@pytest.mark.parametrize("vals", ARRAYS)
def test_bootstrap_ci_equals_lib3_boot(old, vals):
    # lib3.boot (and so analyze4): n=10000, seed 7; returns a list
    assert same(old["lib3"].boot(vals), stats.bootstrap_ci(vals, n_boot=10000, seed=7))


def test_stratified_equals_gate2_boot_overall(old):
    for groups in ({"a": ARRAYS[6], "b": ARRAYS[5]}, {"a": ARRAYS[1], "b": [], "c": ARRAYS[4]}, {}, {"a": []}, {"x": ARRAYS[2]}):
        assert same(old["gate2"].boot_overall(groups), stats.stratified_bootstrap_ci(groups, 4000, old["gate2"].SEED))


@pytest.mark.parametrize("vals", [a for a in ARRAYS if len(a) > 0])
def test_numpy_engine_equals_gate_table_boot_mean_ci(old, vals):
    gt = old["gate_table"]
    got = stats.bootstrap_ci(vals, n_boot=gt.NBOOT, engine="numpy", rng=np.random.default_rng(gt.BOOT_SEED))
    assert same(gt.boot_mean_ci(vals, np.random.default_rng(gt.BOOT_SEED)), got)
    # shared stateful generator: two calls in a row
    g1, g2 = np.random.default_rng(4), np.random.default_rng(4)
    a = [gt.boot_mean_ci(vals, g1), gt.boot_mean_ci(vals[::-1], g1)]
    b = [stats.bootstrap_ci(v, gt.NBOOT, engine="numpy", rng=g2) for v in (vals, vals[::-1])]
    assert same(a[0], b[0]) and same(a[1], b[1])
    if len(vals) == 1:   # documented difference: numpy engine gives the value as lo and hi, python engine gives nan
        assert got[1] == got[2] == vals[0]
        assert math.isnan(stats.bootstrap_ci(vals)[1])


def test_numpy_engine_empty(old):
    assert all(math.isnan(x) for x in stats.bootstrap_ci([], engine="numpy"))
    assert all(math.isnan(x) for x in old["gate_table"].boot_mean_ci([], np.random.default_rng(1)))


def test_cluster_bootstrap(old):
    rows = [{"seed": s, "x": v} for s in range(1, 8) for v in ([s * 1.5] * (1 if s == 3 else 4) + [s * 0.5])]
    means = defaultdict(list)
    for r in rows:
        means[r["seed"]].append(r["x"])
    ref = stats.bootstrap_ci([sum(v) / len(v) for v in means.values()], 2000, 5)
    got = stats.cluster_bootstrap_ci(rows, "seed", "x", 2000, 5)
    assert same(ref, got) or abs(ref[0] - got[0]) < TOL      # equal weight: point estimate identical (fmean vs sum/len, 1 ulp)
    assert got[1] < got[0] < got[2]
    pooled = stats.cluster_bootstrap_ci(rows, lambda r: r["seed"], lambda r: r["x"], 2000, 5, weight="pooled")
    assert abs(pooled[0] - sum(r["x"] for r in rows) / len(rows)) < TOL
    assert math.isnan(stats.cluster_bootstrap_ci([], "seed", "x")[0])
    one = stats.cluster_bootstrap_ci([{"seed": 1, "x": 2.0}, {"seed": 1, "x": 4.0}], "seed", "x")
    assert one[0] == 3.0 and math.isnan(one[1])


# ------------------------------------------------------------------ paired helpers
def rec(table, seed, rot, v, bad=False):
    return {"spec": {"tag": {"table": table, "seed": seed, "rot": rot, "scenario": table}}, "chip_delta": {"hero": v},
            "status": "error" if bad else "ok", "bot_errors": {}}


def arms(tables, seeds, rots=6, rng_seed=3):
    r = random.Random(rng_seed)
    A, B = [], []
    for t in tables:
        for s in seeds:
            for rot in range(rots):
                A.append(rec(t, s, rot, r.randrange(-3000, 3000)))
                B.append(rec(t, s, rot, r.randrange(-3000, 3000)))
    return A, B


def mine_lib3(A, B, tables=None, **kw):
    keep = (lambda r: True) if tables is None else (lambda r: r["spec"]["tag"]["table"] in tables)
    kfn = lambda r: (r["spec"]["tag"]["table"], r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"])
    return stats.paired([r for r in A if keep(r)], B, key=kfn, value=lambda r: r["chip_delta"]["hero"],
                        cluster=lambda k: k[:2], scale=400, cluster_size=6, n_boot=10000, seed=7, **kw)


SIZES = [(["t1"], [1]), (["t1", "t2"], [1, 2, 3]), (["a", "b", "c"], list(range(1, 8))), (["t1"], list(range(1, 40)))]


@pytest.mark.parametrize("tables,seeds", SIZES)
def test_paired_equals_lib3(old, tables, seeds):
    A, B = arms(tables, seeds)
    for sel in (None, set(tables[:1])):
        o = old["lib3"].paired(A, B, tables=sel)
        m = mine_lib3(A, B, sel, on_incomplete="raise")
        assert same(o, [m["mean"], m["lo"], m["hi"]])


def test_paired_lib3_incomplete_cluster_raises_in_both(old):
    A, B = arms(["t1"], [1, 2])
    A = [r for r in A if not (r["spec"]["tag"]["seed"] == 2 and r["spec"]["tag"]["rot"] == 5)]   # one cluster of size 5
    with pytest.raises(AssertionError):
        old["lib3"].paired(A, B)
    with pytest.raises(AssertionError):
        mine_lib3(A, B, on_incomplete="raise")


@pytest.mark.parametrize("tables,seeds", SIZES)
def test_paired_equals_analyze4_no_drops(old, tables, seeds):
    A, B = arms(tables, seeds)
    o = old["analyze4"]["paired"](A, B, set(tables))
    m = mine_lib3(A, B, set(tables), exclude=lambda a, b: old["analyze4"]["is_bad"](a) or old["analyze4"]["is_bad"](b))
    assert same(o[:3], [m["mean"], m["lo"], m["hi"]]) and o[3] == m["n_clusters"] and o[4] == m["dropped"] == 0


def test_paired_equals_analyze4_drop_in_complete_cluster(old):
    A, B = arms(["t1", "t2"], [1, 2, 3])
    A[7]["status"] = "error"          # one bad pair inside an otherwise complete cluster
    A[30]["bot_errors"] = {"hero": ["x"]}
    ok = lambda a, b: old["analyze4"]["is_bad"](a) or old["analyze4"]["is_bad"](b)
    o = old["analyze4"]["paired"](A, B, {"t1", "t2"})
    m = mine_lib3(A, B, {"t1", "t2"}, exclude=ok)
    assert same(o[:3], [m["mean"], m["lo"], m["hi"]]) and o[3] == m["n_clusters"] and o[4] == m["dropped"] == 2


def test_paired_analyze4_error_global_dropped_count(old):
    """analyze4.py compares len(v) + (pairs dropped over ALL clusters) with 6: a cluster short of pairs survives because of drops elsewhere."""
    A, B = arms(["t1"], [1, 2, 3])
    A[0]["status"] = "error"                                                      # cluster (t1,1): 5 pairs + 1 dropped
    B = [r for r in B if not (r["spec"]["tag"]["seed"] == 2 and r["spec"]["tag"]["rot"] == 5)]   # cluster (t1,2): only 5 pairs, none dropped
    ok = lambda a, b: old["analyze4"]["is_bad"](a) or old["analyze4"]["is_bad"](b)
    o = old["analyze4"]["paired"](A, B, {"t1"})
    m = mine_lib3(A, B, {"t1"}, exclude=ok)
    assert o[3] == 3 and m["n_clusters"] == 2 and m["incomplete"] == [("t1", 2)]     # old keeps the short cluster, new does not
    assert abs(o[0] - m["mean"]) > 1e-6                                               # and the means differ
    assert m["unmatched_a"] == 1 and m["unmatched_b"] == 0 and m["dropped"] == 1


def test_paired_equals_gate2(old):
    g2 = old["gate2"]
    r = random.Random(5)

    def mk(scn, seed, rot, hands=400):
        return {"chip_delta": {"hero": r.randrange(-2000, 2000)}, "spec": {"hands": hands}}
    rc, rr = {}, {}
    for scn, seats in (("A/field", 6), ("S8/loose", 8), ("S10/x", 10), ("A/strong", 6)):
        for seed in (1, 2, 3, 4):
            for rot in range(seats):
                if scn == "A/strong" and seed == 3 and rot == 2:
                    continue                               # missing in cand -> cluster of 5, dropped
                rc[(scn, seed, rot)] = mk(scn, seed, rot)
                if not (scn == "S8/loose" and seed == 4 and rot == 7):   # missing in ref -> cluster of 7
                    rr[(scn, seed, rot)] = mk(scn, seed, rot)
    rc[("A/extra", 1, 0)] = mk("A/extra", 1, 0)            # only in cand: unmatched
    expect = g2.paired(rc, rr)
    size = lambda c: {"S8": 8, "S10": 10}.get(c[0].split("/")[0], 6)
    m = stats.paired(rc, rr, value=g2.val, cluster=lambda k: (k[0], k[1]), cluster_size=size, on_incomplete="drop", n_boot=None)
    got = defaultdict(dict)
    for (scn, seed), v in m["cluster_values"].items():
        got[scn][seed] = v
    exp = {s: d for s, d in expect.items() if d}
    assert set(got) == set(exp)
    for scn in exp:
        assert set(got[scn]) == set(exp[scn]) and all(same(got[scn][k], exp[scn][k]) for k in exp[scn])
    assert m["unmatched_a"] == 2 and m["unmatched_b"] == 0 and len(m["incomplete"]) == 2


def test_paired_equals_gate_table(old):
    class Arm:
        def __init__(self, d):
            self.d = d

        def seed_values(self, scn, seeds):
            return {s: self.d[s] for s in seeds if s in self.d}
    r = random.Random(8)
    base = {s: r.gauss(0, 50) for s in (1, 2, 3, 5, 7)}
    cand = {s: r.gauss(5, 50) for s in (2, 3, 4, 5, 7, 8)}
    common, d, b, c = old["gate_table"].paired(Arm(base), Arm(cand), "scn", range(1, 9))
    m = stats.paired(cand, base, n_boot=None)
    assert sorted(m["diffs"]) == common and all(same(m["diffs"][s], d[s]) for s in common)
    assert m["unmatched_a"] == 2 and m["unmatched_b"] == 1 and m["n_pairs"] == len(common)


def test_paired_misc():
    a = [{"k": 1, "v": 10}, {"k": 2, "v": 20}, {"k": 3, "v": 5}]
    b = [{"k": 1, "v": 4}, {"k": 2, "v": 20}, {"k": 9, "v": 1}]
    m = stats.paired(a, b, key="k", value="v", n_boot=200, seed=1)
    assert m["diffs"] == {1: 6, 2: 0} and m["unmatched_a"] == 1 and m["unmatched_b"] == 1 and m["mean"] == 3.0
    with pytest.raises(ValueError):
        stats.paired(a + a[:1], b, key="k", value="v")
    # a run paired with itself gives exactly 0.0 (CRN self-test)
    s = stats.paired(a, a, key="k", value="v", n_boot=100)
    assert s["mean"] == s["lo"] == s["hi"] == 0.0


def test_mean_se_matches_match_runner():
    src = (ROOT / "harness/match_runner.py").read_text()
    assert "np.std(arr, ddof=1) / math.sqrt(n)) if n > 1 else 0.0" in src        # the rule mean_se mirrors (lines 387-389, 535, 632)
    arr = [3.0, 5.0, 10.0, -2.0]
    mean, se = stats.mean_se(arr)
    assert same(mean, float(np.mean(arr))) and same(se, float(np.std(arr, ddof=1) / math.sqrt(4)))
    assert stats.mean_se([2.0]) == (2.0, 0.0) and stats.mean_se([]) == (0.0, 0.0)
