"""Writes pool/scenarios/short_v0.json: short-handed start scenarios (develop only). Run from S2: .venv/bin/python pool/scenarios/make_short_v0.py
Stacks in big blinds (hero first). Heads-up: 300/300, 450/150, 150/450. Three-handed: 200/200/200, 300/150/150, 100/180/320.
(100/250/250 of the brief was replaced by 100/180/320: the base's real three-player entry stacks are a ladder, median 319/180/95 BB,
smallest stack under 100 BB in 54% of entries; see docs/season2/notes/short-handed-bench.md.) Total is always 600 BB = 60,000 chips."""
import json
from pathlib import Path

FAMILIES = ["neutral", "tight", "loose", "aggressive"]
HU = [(300, [300]), (450, [150]), (150, [450])]
H3 = [(200, [200, 200]), (300, [150, 150]), (100, [180, 320])]
out = []
for kind, tag, stacks in (("hu", "hu", HU), ("3h", "3h", H3)):
    for fam in FAMILIES + ["reference"]:
        for hero, opps in stacks:
            opp = {"reference": True} if fam == "reference" else {"archetype": fam, "levels": ["e0", "e1"]}
            out.append({"name": "develop_short_%s_%s_%s" % (tag, fam, "_".join(str(x) for x in [hero] + opps)),
                        "split": "develop", "kind": "short", "mode": kind, "family": fam, "opp": opp,
                        "hero_bb": hero, "opp_bb": opps, "hands": 200})
Path(__file__).with_name("short_v0.json").write_text(json.dumps({"version": "short_v0", "note": "short-handed starts, develop split and the reference bots only; kind short is read by bench/short_start.py", "scenarios": out}, indent=1))
print(len(out), "scenarios")
