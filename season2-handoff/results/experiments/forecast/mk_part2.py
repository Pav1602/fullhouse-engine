"""Part 2 lineups and specs. Rule: for seed s, rng = random.Random(int(sha256("forecast_dev_v1|<s>")[:8], 16)); lineup = rng.sample(sorted(qualified develop bots), 5) (order = seat order before the hero is inserted)."""
import json, hashlib, random
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
DEV = ["t01_theory", "t03_rebuild", "t05_antiaggro", "t06_equity", "t08_tables", "t09_pressure", "t11_weekend_a", "t12_weekend_b"]   # aurelien_v2 not qualified (see note)
SEEDS = list(range(101, 125))
lin = {}
for s in SEEDS:
    r = random.Random(int(hashlib.sha256(("forecast_dev_v1|%d" % s).encode()).hexdigest()[:8], 16)); lin[str(s)] = r.sample(sorted(DEV), 5)
(S2 / "pool/scenarios/forecast_dev_v1.json").write_text(json.dumps({"name": "forecast_dev_v1", "split": "develop", "pool": sorted(DEV), "seeds": SEEDS, "rule": __doc__, "lineups": lin}, indent=1))
HEROES = {"ev3g": "results/experiments/ev3/frozen/ev3g_debug", "base": "results/gate1/frozen/ev2g_debug"}
specs = []
for s in SEEDS:
    for rot in range(6):
        for h in ("ev3g", "base"):
            o = ["pool/forecast/" + n for n in lin[str(s)]]
            specs.append({"bots": o[:rot] + [HEROES[h]] + o[rot:], "ids": lin[str(s)][:rot] + ["hero"] + lin[str(s)][rot:], "seed": s, "match_id": "fp2_s%d_r%d" % (s, rot), "tag": {"seed": s, "rot": rot, "arm": h}})
Path(__file__).with_name("specs_part2_%s.json" % "ev3g").write_text(json.dumps([x for x in specs if x["tag"]["arm"] == "ev3g"]))
Path(__file__).with_name("specs_part2_base.json").write_text(json.dumps([x for x in specs if x["tag"]["arm"] == "base"]))
print(len(specs), lin["101"])
