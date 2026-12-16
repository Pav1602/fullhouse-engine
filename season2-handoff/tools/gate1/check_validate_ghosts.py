"""Check pool/scenarios/ghost_validate_v0.json: every lineup dir is a TEST ghost (per profiles/index.json), none is FIT or field_avg. Exit 1 on any leak."""
import json, os, sys
S2 = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
idx = json.load(open(os.path.join(S2, "pool/virtual/ghosts/profiles/index.json")))
grp = {r["dir"]: r["group"] for r in idx}
d = json.load(open(os.path.join(S2, "pool/scenarios/ghost_validate_v0.json")))
used, bad, n = set(), [], 0
for s in d["scenarios"]:
    assert s["name"].startswith("validate_ghost_") and s["split"] == "validate"
    for seed, dirs in s["lineups"].items():
        assert len(dirs) == 5 and len(set(dirs)) == 5, (s["name"], seed)
        for p in dirs:
            n += 1
            used.add(p)
            if grp.get(p) != "test":
                bad.append((s["name"], seed, p, grp.get(p)))
fit_dirs = {p for p, g in grp.items() if g == "fit"}
print("scenarios", [s["name"] for s in d["scenarios"]], "lineup seats checked", n, "distinct TEST ghosts used", len(used), "of", sum(1 for g in grp.values() if g == "test"))
print("FIT ghost seats:", len([1 for p in used if p in fit_dirs]), " non-TEST seats:", len(bad), bad[:3])
sys.exit(1 if bad else 0)
