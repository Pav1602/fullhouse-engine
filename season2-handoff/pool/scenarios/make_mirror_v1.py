"""Builds pool/scenarios/mirror_v1.json: develop_mirror_<x> = five copies of the frozen bundle results/experiments/ev3/frozen/<x> plus the hero (same recipe as make_mirror_v0.py).
Usage from season2-handoff/:  python3 pool/scenarios/make_mirror_v1.py NAME [NAME ...]   (NAME = bundle folder name under results/experiments/ev3/frozen/; a *_debug name makes a table of debug twins)"""
import json, os, sys
S2 = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SEEDS = range(1, 41)
names = sys.argv[1:]
assert names
sc = []
for x in names:
    d = ("pool/virtual/meta/" + x[5:]) if x.startswith("meta:") else "results/experiments/ev3/frozen/" + x
    assert os.path.exists(os.path.join(S2, d, "bot.py")), d
    sc.append({"name": "develop_mirror_" + x.replace("meta:", ""), "split": "develop", "kind": "listed", "recipe": "five copies of %s, hero in one seat" % x,
               "lineups": {str(s): [d] * 5 for s in SEEDS}})
json.dump({"version": "mirror_v1", "note": "five copies of one frozen ev3 bundle plus the hero; develop only; see docs/season2/notes/ev-engine-v3.md", "scenarios": sc},
          open(os.path.join(S2, "pool/scenarios/mirror_v1.json"), "w"), indent=1)
print("wrote", len(sc), "scenarios")
