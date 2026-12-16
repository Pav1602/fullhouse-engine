"""Writes pool/scenarios/house_v0.json (run from season2-handoff/). The split rule lives in bench/scenarios.py."""
import json
from pathlib import Path

S = []
def one(split, arch, levels):
    S.append({"name": "%s_one_%s" % (split, arch), "split": split, "kind": "one_type", "archetype": arch, "levels": levels,
              "note": "five agents of one archetype from the allowed levels of the split (distinct where >=5 exist)"})
for a in ("neutral", "tight", "loose", "aggressive"):
    one("develop", a, ["e0", "e1"])
for a in ("neutral", "tight", "loose", "aggressive"):
    one("validate", a, ["e2", "e3"])
for a in ("nit", "maniac"):
    one("validate", a, ["e0", "e1", "e2", "e3"])
W = {"neutral": 0.4, "tight": 0.2, "loose": 0.2, "aggressive": 0.2}
S.append({"name": "develop_mixed", "split": "develop", "kind": "mixed", "weights": W, "levels": ["e0", "e1"],
          "note": "organisers' reference population, each seat drawn independently"})
S.append({"name": "validate_mixed", "split": "validate", "kind": "mixed", "weights": W, "levels": ["e2", "e3"],
          "note": "organisers' reference population, each seat drawn independently"})
S.append({"name": "reference_bots", "split": "reference", "kind": "fixed",
          "bots": ["bots/aggressor", "bots/mathematician", "bots/ref_bot_2", "bots/shark", "bots/template"],
          "note": "the five organiser reference bots"})
for a in ("station", "trapper"):
    one("sealed", a, ["e0", "e1", "e2", "e3"])      # DEFINED ONLY, never run (see SEALED_LOG.md)
Path(__file__).with_name("house_v0.json").write_text(json.dumps({
    "version": "house_v0",
    "split_rule": {"develop": "neutral,tight,loose,aggressive at e0,e1",
                   "validate": "nit,maniac at e0-e3 + neutral,tight,loose,aggressive at e2,e3",
                   "sealed": "station,trapper at e0-e3",
                   "reference": "the five organiser reference bots (not a house split)"},
    "scenarios": S}, indent=1))
