"""Builds pool/scenarios/mirror_v0.json: develop_mirror_<x> = five copies of frozen bundle x (results/experiments/mirror/frozen/<x>) plus the hero.
kind "listed": lineups[seed] = five directories (same for every seed). Develop split only. From season2-handoff/:  python3 pool/scenarios/make_mirror_v0.py"""
import json, os
S2 = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TABLES = ["ev2g", "atlas_reraise", "atlas_steal_all", "atlas_fourbet", "defender_call", "defender_raise", "base_flags_off"]
SEEDS = range(1, 41)
sc = []
for x in TABLES:
    d = "results/experiments/mirror/frozen/" + x
    assert os.path.exists(os.path.join(S2, d, "bot.py")), d
    sc.append({"name": "develop_mirror_" + x, "split": "develop", "kind": "listed", "recipe": "five copies of %s, hero in one seat" % x,
               "lineups": {str(s): [d] * 5 for s in SEEDS}})
json.dump({"version": "mirror_v0", "note": "five copies of one frozen bundle plus the hero; develop only; see docs/season2/notes/mirror-test.md", "scenarios": sc},
          open(os.path.join(S2, "pool/scenarios/mirror_v0.json"), "w"), indent=1)
print("wrote", len(sc), "scenarios")
