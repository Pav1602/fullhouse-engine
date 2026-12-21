"""A/B batch: a match in which the hero had errors is re-run once; the record keeps both counts and the first error text. No match is played (subprocess.run is faked).
S2_AB_PATH (default bench/ab.py) lets the change be tested on a copy before it is applied."""
import gzip, importlib.util, json, os, subprocess, sys, types
from pathlib import Path
import pytest
S2 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(S2), str(S2.parent)]
AB = Path(os.environ.get("S2_AB_PATH", S2 / "bench" / "ab.py"))


def load():
    spec = importlib.util.spec_from_file_location("bench.ab_t", AB); m = importlib.util.module_from_spec(spec); m.__package__ = "bench"; spec.loader.exec_module(m); return m


def write(out, hero_errs, text, first_run=None):
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rec = {"match_id": "m", "ids": ["hero", "x"], "seed": 1, "n_hands": 10, "final_stacks": {"hero": 10000, "x": 10000}, "bot_errors": {"hero": hero_errs, "x": 0},
           "bot_error_first": {"hero": text} if hero_errs else {}, "hero": "hero", "first_run": first_run, "hero_fs": [10000] * 10}
    with gzip.open(out + ".json.gz", "wt") as f:
        json.dump(rec, f)


def test_rerun_once_and_both_counts(tmp_path, capsys):
    ab = load()
    if not hasattr(ab, "hero_errors_of"):
        pytest.skip("hero-error change not applied to " + str(AB))
    calls = []

    def fake(cmd, **kw):
        j = json.loads(cmd[-1]); calls.append(j.get("first_run"))
        write(j["out"], 389 if not j.get("first_run") else 0, "EOFError: Bot process died", j.get("first_run"))
        return types.SimpleNamespace(returncode=0, stdout="done m\n", stderr="")
    ab.subprocess = types.SimpleNamespace(run=fake, DEVNULL=subprocess.DEVNULL)
    ab.load1 = lambda: 0.0
    job = {"bots": [], "ids": [], "seed": 1, "hands": 10, "match_id": "m", "arm": "A", "field": "house", "hero": "hero", "out": str(tmp_path / "runs/A/m"), "log": None}
    assert ab.run_batch([job], 1, use_cache=False) == []
    assert calls == [None, {"hero_errors": 389, "first_error": "EOFError: Bot process died"}]          # exactly one re-run
    d = json.load(gzip.open(job["out"] + ".json.gz", "rt"))
    assert d["bot_errors"]["hero"] == 0 and d["first_run"]["hero_errors"] == 389
    n = ab._norm(d, "hero")
    assert n["errs"] == 0 and n["first_errs"] == 389


def test_clean_match_is_not_rerun(tmp_path):
    ab = load()
    if not hasattr(ab, "hero_errors_of"):
        pytest.skip("hero-error change not applied to " + str(AB))
    calls = []

    def fake(cmd, **kw):
        j = json.loads(cmd[-1]); calls.append(1); write(j["out"], 0, "")
        return types.SimpleNamespace(returncode=0, stdout="done m\n", stderr="")
    ab.subprocess = types.SimpleNamespace(run=fake, DEVNULL=subprocess.DEVNULL)
    ab.load1 = lambda: 0.0
    job = {"bots": [], "ids": [], "seed": 1, "hands": 10, "match_id": "m", "arm": "A", "field": "house", "hero": "hero", "out": str(tmp_path / "runs/A/m"), "log": None}
    ab.run_batch([job], 1, use_cache=False)
    assert len(calls) == 1


def test_exploiter_driver_reruns_once(tmp_path):
    real = S2 / "results/experiments/v3/cand1/exploiters/drive3.py"       # S2_DRIVE3 = a patched copy, run as if it sat at the real path (it finds the repo from __file__)
    src = Path(os.environ.get("S2_DRIVE3", real)).read_text()
    d3 = types.ModuleType("drive3_t"); d3.__file__ = str(real); exec(compile(src, str(real), "exec"), d3.__dict__)
    if "first_run" not in src:
        pytest.skip("hero-error change not applied to drive3.py")
    calls = []

    def fake(cmd, **kw):
        j = json.loads(cmd[cmd.index("--job") + 1]); calls.append(j.get("first_run"))
        res = {"key": d3.key(j), "errors": {"ev12a": 0 if j.get("first_run") else 389}, "error_first": {"ev12a": "EOFError: Bot process died"}, "first_run": j.get("first_run")}
        return types.SimpleNamespace(returncode=0, stdout="RESULT " + json.dumps(res) + "\n", stderr="")
    d3.subprocess = types.SimpleNamespace(run=fake)
    d3.load1 = lambda: 0.0
    job = {"arm": "base", "phase": "six", "member": "R1", "seed": 1, "tag": "0", "ids": [], "mid": "six_R1_s1_r0"}
    out = tmp_path / "res.jsonl"
    d3.run([job], str(out), 1, str(tmp_path))
    rec = [json.loads(l) for l in open(out)]
    assert len(rec) == 1 and calls == [None, {"hero_errors": 389, "first_error": "EOFError: Bot process died"}]
    assert rec[0]["errors"]["ev12a"] == 0 and rec[0]["first_run"]["hero_errors"] == 389
