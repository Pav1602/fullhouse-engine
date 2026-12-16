"""House-bot adapter tests. Run: .venv/bin/python -m pytest tests/test_house_adapter.py
Fidelity: >= 5,000 decisions from official-engine matches, adapter vs the organisers' original agent
(git export of the pinned commit, run in a separate process so the two `fhr3` copies never meet).
Everything that touches the organisers' code runs with no network (unshare --net) when available."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parent.parent
ADAPTER = S2 / "pool" / "adapters" / "fhr3_house"
HOUSE = S2 / "pool" / "house"
CHECKOUT = S2 / "pool" / "src" / "organisers__fullhouse-research-03"
SRC = json.loads((ADAPTER / "fhr3_house_source.json").read_text())
PY = str(S2 / ".venv" / "bin" / "python")
NONET = ["unshare", "--user", "--map-root-user", "--net"] if shutil.which("unshare") else []
MIN_DECISIONS = 5000


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def export(tmp_path_factory):
    d = tmp_path_factory.mktemp("fhr3_export")
    arch = subprocess.run(["git", "-C", str(CHECKOUT), "archive", SRC["commit"]], capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", str(d)], input=arch.stdout, check=True)
    return d


def test_vendored_files_are_byte_identical_to_the_organisers(export):
    for rel, h in SRC["files_sha256"].items():
        assert sha(export / "src" / "fhr3" / rel) == h, rel
    assert sha(export / "configs/fhr3b/fields/nlhe6/pool.json") == SRC["pool_sha256"]


def test_every_house_folder_carries_the_same_untouched_code():
    ids = sorted(p.name for p in HOUSE.iterdir() if (p / "bot.py").exists())
    assert len(ids) == 96
    bot_hash = sha(ADAPTER / "bot_template.py")
    for i in ids:
        assert sha(HOUSE / i / "bot.py") == bot_hash
        for rel, h in SRC["files_sha256"].items():
            assert sha(HOUSE / i / "fhr3" / rel) == h, (i, rel)
        cfg = json.loads((HOUSE / i / "config.json").read_text())
        assert cfg["agent_id"] == i and isinstance(cfg["seed"], int)


def test_fidelity_adapter_vs_original(export, tmp_path):
    rec, res = tmp_path / "rec.jsonl", tmp_path / "res.json"
    # 40 tables x 220 hands, 6 of the 96 agents drawn at random per table; busts give 2- to 6-handed play
    a = subprocess.run(NONET + [PY, str(S2 / "tests/house_support/record_decisions.py"), str(rec), "40", "220", "11"],
                       capture_output=True, text=True, cwd=S2)
    assert a.returncode == 0, a.stderr[-2000:]
    b = subprocess.run(NONET + [PY, str(S2 / "tests/house_support/check_original.py"), str(export / "src"),
                                str(export / "configs/fhr3b/fields/nlhe6/pool.json"), str(rec), str(res)],
                       capture_output=True, text=True, cwd=S2)
    assert b.returncode == 0, b.stderr[-2000:]
    s = json.loads(res.read_text())
    print(json.dumps({k: v for k, v in s.items() if k != "first_mismatches"}))
    Path(S2 / "pool/house_family").mkdir(exist_ok=True)
    (S2 / "pool/house_family/fidelity_result.json").write_text(json.dumps(s, indent=1))
    assert s["decisions"] >= MIN_DECISIONS
    assert s["mismatches"] == 0, s["first_mismatches"][:3]
    assert {"2", "3", "6"} <= set(s["by_players"]), s["by_players"]


@pytest.mark.parametrize("mutation", ["hu_roles_swapped", "limp_counted_as_raise"])
def test_comparison_detects_a_broken_adapter(export, tmp_path, mutation):
    """The fidelity check must fail if the state mapping is wrong (proves it is sensitive)."""
    import os
    rec, res = tmp_path / "rec.jsonl", tmp_path / "res.json"
    env = dict(os.environ, HOUSE_MUTATE=mutation)
    a = subprocess.run(NONET + [PY, str(S2 / "tests/house_support/record_decisions.py"), str(rec), "12", "150", "5"],
                       capture_output=True, text=True, cwd=S2, env=env)
    assert a.returncode == 0, a.stderr[-2000:]
    b = subprocess.run(NONET + [PY, str(S2 / "tests/house_support/check_original.py"), str(export / "src"),
                                str(export / "configs/fhr3b/fields/nlhe6/pool.json"), str(rec), str(res)],
                       capture_output=True, text=True, cwd=S2)
    assert b.returncode == 0, b.stderr[-2000:]
    assert json.loads(res.read_text())["mismatches"] > 0


def test_smoke_six_archetypes_400_hands_official_subprocess_mode():
    """Six different archetypes, 400 hands, sandbox/match.py subprocess mode: no errors, no timeouts."""
    sys.path.insert(0, str(S2))
    code = (
        "import sys, json; sys.path.insert(0, %r); sys.path.insert(0, %r)\n"
        "import run_tables as R\n"
        "res = R.play(('smoke_t', R.SMOKE_TABLE, 400, 3))\n"
        "print(json.dumps({'hands': res['hands'], 'errors': res['errors'],"
        " 'worst_ms': max(max(v) for k, v in res['times_ms'].items() if '#' not in k)}))\n"
    ) % (str(S2), str(ADAPTER))
    r = subprocess.run(NONET + [PY, "-c", code], capture_output=True, text=True, cwd=S2)
    assert r.returncode == 0, r.stderr[-2000:]
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["hands"] == 400
    assert all(v == [] for v in out["errors"].values()), out["errors"]
    assert out["worst_ms"] < 2000
