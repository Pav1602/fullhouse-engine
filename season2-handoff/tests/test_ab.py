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
