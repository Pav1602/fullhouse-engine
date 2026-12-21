"""bench/runs.py is the one loader of stored match records: same rows and sums as a plain json.loads loop on 5 stored runs; routed callers agree."""
import json, sys
from pathlib import Path
import pytest
S2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(S2))
from bench.runs import read_records, load_runs, RUNS_ROOT

IDS = ["base400", "atlas_base", "ev1_T1", "cm_docker", "eq_sub"]


def naive(p):
    return [json.loads(l) for l in open(p) if l.strip()]


@pytest.mark.parametrize("rid", IDS)
def test_rows_and_sums(rid):
    p = RUNS_ROOT / rid / "matches.jsonl"
    if not p.exists():
        pytest.skip("stored run absent")
    a, b = naive(p), read_records(rid)
    assert a == b and len(a) > 0
    assert sum(r.get("n_hands_played") or 0 for r in a) == sum(r.get("n_hands_played") or 0 for r in b)
    assert [r for r in a if r["status"] == "ok"] == read_records(str(p), ok_only=True)
    assert load_runs([rid]) == a


def test_key_last_wins_and_gz(tmp_path):
    import gzip
    rows = [{"k": 1, "status": "failed"}, {"k": 2, "status": "ok"}, {"k": 1, "status": "ok"}]
    p = tmp_path / "matches.jsonl.gz"
    with gzip.open(p, "wt") as f:
        f.write("\n".join(json.dumps(r) for r in rows) + "\n\n")
    out = read_records(p, key=lambda r: r["k"])
    assert [r["k"] for r in out] == [1, 2] and out[0]["status"] == "ok"
    assert read_records(tmp_path) == rows          # folder with only .gz resolves
    assert read_records(tmp_path / "nope") == []


def test_ev11_common_routes():
    import importlib.util
    spec = importlib.util.spec_from_file_location("ev11_common", S2 / "results/experiments/ev11/common.py")   # by path: other tests import a different `common`
    common = importlib.util.module_from_spec(spec); spec.loader.exec_module(common)
    p = RUNS_ROOT / "base400" / "matches.jsonl"
    if p.exists():
        assert common.load_matches(p) == naive(p)
