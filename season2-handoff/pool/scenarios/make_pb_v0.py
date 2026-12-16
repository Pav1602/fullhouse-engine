"""Builds pool/scenarios/pb_v0.json for the postflop rules (docs/season2/notes/ev-postflop-v1.md): develop_mirror_ev3sc_debug (five copies of the frozen ev3sc_debug plus the hero, same recipe as make_mirror_v1.py,
one lineup for all seeds) and develop_nfac (five copies of pool/virtual/meta/never_folds_after_check plus the hero). From season2-handoff/:  python3 pool/scenarios/make_pb_v0.py"""
import json, os
S2 = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
d = "results/experiments/ev3/frozen/ev3sc_debug"
n = "pool/virtual/meta/never_folds_after_check"
for p in (d, n):
    assert os.path.exists(os.path.join(S2, p, "bot.py")), p
sc = [{"name": "develop_mirror_ev3sc_debug", "split": "develop", "kind": "listed", "recipe": "five copies of ev3sc_debug, hero in one seat", "lineups": {"1": [d] * 5}},
      {"name": "develop_nfac", "split": "develop", "kind": "fixed", "recipe": "five copies of never_folds_after_check, hero in one seat", "bots": [n] * 5}]
json.dump({"version": "pb_v0", "note": "postflop rules: see docs/season2/notes/ev-postflop-v1.md", "scenarios": sc}, open(os.path.join(S2, "pool/scenarios/pb_v0.json"), "w"), indent=1)
print("wrote", len(sc), "scenarios")
