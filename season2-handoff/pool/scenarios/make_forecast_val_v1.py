"""Builds pool/scenarios/forecast_val_v1.json: Gate 2 validation rival tables.  python3 pool/scenarios/make_forecast_val_v1.py
Table for seed s (1101..1244): the four validation bots t02_adaptive, t04_counter, t07_survivor, t10_value plus ONE develop rival bot cycling through
t01 t03 t05 t06 t08 t09 t11 t12 (rival = DEV[(s - 1101) mod 8], so 8 lineups, each used 6 times in the first 48 seeds and 12 times in 96; seeds 1149-1244 added for Gate 2 attempt 2); the hero is the sixth seat
(all six rotations are run by the runner).  Seat order of the five opponents: random.Random(int(sha256("forecast_val_v1|<s>")[:8], 16)).shuffle.
Uses only the directory NAMES of pool/forecast/ (names from the registry split); no bot source is opened and no bot is run."""
import hashlib, json, random
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
VAL = ["t02_adaptive", "t04_counter", "t07_survivor", "t10_value"]
DEV = ["t01_theory", "t03_rebuild", "t05_antiaggro", "t06_equity", "t08_tables", "t09_pressure", "t11_weekend_a", "t12_weekend_b"]
for n in VAL + DEV:
    assert (S2 / "pool/forecast" / n).is_dir(), n            # directory exists; nothing inside is read
SEEDS = list(range(1101, 1245))
lin = {}
for s in SEEDS:
    t = VAL + [DEV[(s - 1101) % 8]]
    random.Random(int(hashlib.sha256(("forecast_val_v1|%d" % s).encode()).hexdigest()[:8], 16)).shuffle(t)
    lin[str(s)] = t
doc = {"name": "forecast_val_v1", "split": "validation", "validation_bots": VAL, "develop_rivals": DEV, "seeds": SEEDS, "rule": __doc__, "lineups": lin}
(S2 / "pool/scenarios/forecast_val_v1.json").write_text(json.dumps(doc, indent=1))
print(len(lin), lin["1101"], lin["1102"])
