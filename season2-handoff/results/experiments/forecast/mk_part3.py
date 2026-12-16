"""Part 3: 30 tables, no hero. 15 random permutations of the 12 qualified forecast bots (random.Random(3003)); each permutation is cut into two tables of six, so every bot plays exactly 15 matches. Table seeds 201-230."""
import json, random
from pathlib import Path
B = ["t01_theory", "t02_adaptive", "t03_rebuild", "t04_counter", "t05_antiaggro", "t06_equity", "t07_survivor", "t08_tables", "t09_pressure", "t10_value", "t11_weekend_a", "t12_weekend_b"]
r = random.Random(3003); tabs = []
for _ in range(15):
    p = B[:]; r.shuffle(p); tabs += [p[:6], p[6:]]
specs = [{"bots": ["pool/forecast/" + n for n in t], "ids": t, "seed": 201 + i, "match_id": "fp3_t%02d" % i, "tag": {"table": i, "seed": 201 + i}} for i, t in enumerate(tabs)]
Path(__file__).with_name("specs_part3.json").write_text(json.dumps(specs)); print(len(specs), tabs[0])
