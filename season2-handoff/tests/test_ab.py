"""bench/ab.py: seed and field parsing, and the table on synthetic records (a self-compare gives difference exactly 0.0)."""
import sys
from pathlib import Path
S2 = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(S2), str(S2.parent)]
from bench import ab


def test_seeds_and_fields():
    assert ab.parse_seeds("weak=3-5,strong=7-8") == {"weak": [3, 4, 5], "strong": [7, 8]}
    assert ab.parse_seeds("10-12") == {"*": [10, 11, 12]}
    assert ab.parse_seeds(3, 100) == {"*": [100, 101, 102]}
    assert ab.parse_fields("weak,S11") == ["house", "cat", "stand", "S11"]
    assert ab.field_of("fx_cat_s14501_r3") == "cat" and ab.field_of("R1_s13801_a") == "R1" and ab.seed_of("fx_S11_s14401_r0") == 14401


def test_self_compare_is_zero():
    recs = {"fx_house_s%d_r%d" % (s, r): {"final": 10000 + 100 * s + r, "hands": 400, "errs": 0, "seed": s} for s in (1, 2, 3) for r in range(6)}
    txt, summ = ab.analyse(recs, dict(recs), ["house"])
    assert all(v == 0 for v in summ["per_match_diff"].values()) and summ["rows"]["house"]["diff"][0] == 0.0


def test_seeds_count_with_start_seed():
    assert ab.seeds_from_count("24", 14801) == "14801-14824"
    s = ab.seeds_from_count("weak=3,strong=2", 100)
    assert s == "weak=100-102,strong=100-101" and ab.parse_seeds(s) == {"weak": [100, 101, 102], "strong": [100, 101]}
    import pytest
    with pytest.raises(SystemExit):
        ab.seeds_from_count("bad=3", 1)


def test_start_seed_flag_reaches_ab(tmp_path):
    import subprocess
    b = str(S2 / "results/experiments/base2/ev12a/bot.py")
    r = subprocess.run([sys.executable, "-m", "harness.cli", "compare", "--protocol", "ab", b, b, "--fields", "weak,strong", "--start-seed", "14901", "--seeds-count", "weak=2,strong=1",
                        "--dry-run", "--out", str(tmp_path / "o")], cwd=str(S2.parent), capture_output=True, text=True, env={**__import__("os").environ, "PYTHONHASHSEED": "0"})
    assert "48 matches per arm" in r.stdout and "fx_house_s14901_r0" in r.stdout, r.stdout[-400:] + r.stderr[-400:]
