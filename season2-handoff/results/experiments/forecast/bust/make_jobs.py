"""Jobs: ev3g_debug x forecast_dev_v1 lineup rule, seeds 401-416, 6 rotations. Writes jobs.json."""
import json, hashlib, random
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]
DEV = ["t01_theory", "t03_rebuild", "t05_antiaggro", "t06_equity", "t08_tables", "t09_pressure", "t11_weekend_a", "t12_weekend_b"]
hero = str(S2 / "results/experiments/ev3/frozen/ev3g_debug"); jobs = []
for s in range(401, 417):
    r = random.Random(int(hashlib.sha256(("forecast_dev_v1|%d" % s).encode()).hexdigest()[:8], 16)); lin = r.sample(sorted(DEV), 5)
    o = [str(S2 / "pool/forecast" / n) for n in lin]
    for rot in range(6):
        spec = {"bots": o[:rot] + [hero] + o[rot:], "ids": lin[:rot] + ["hero"] + lin[rot:], "seed": s, "hands": 400, "match_id": "fb_s%d_r%d" % (s, rot), "tag": {"seed": s, "rot": rot, "hero": "hero", "table": "fdev", "family": "forecast"}}
        jobs.append({"name": spec["match_id"], "spec": spec})
json.dump(jobs, open(Path(__file__).with_name("jobs.json"), "w")); print(len(jobs))
