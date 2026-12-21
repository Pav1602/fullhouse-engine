"""Scenario recipes for the five opponent seats (pool/scenarios/*.json) and the fixed split rule.

Split rule (fixed, never changed):
  DEVELOP  = archetypes neutral, tight, loose, aggressive at levels e0, e1
  VALIDATE = archetypes nit, maniac at all levels + neutral, tight, loose, aggressive at e2, e3
  SEALED   = archetypes station, trapper at all levels
Lineups are drawn deterministically from (scenario name, seed).
"""
import hashlib
import json
import random
from pathlib import Path

from . import S2_ROOT

REGISTRY = S2_ROOT / "pool" / "house" / "registry_house.json"
SEALED_LOG = S2_ROOT / "SEALED_LOG.md"
CORE4 = ("neutral", "tight", "loose", "aggressive")
REFERENCE_WEIGHTS = {"neutral": 0.4, "tight": 0.2, "loose": 0.2, "aggressive": 0.2}


def split_of(archetype, level):
    if archetype in ("station", "trapper"):
        return "sealed"
    if archetype in ("nit", "maniac"):
        return "validate"
    if archetype in CORE4:
        return "develop" if level in ("e0", "e1") else "validate"
    raise ValueError(archetype)


def load_registry():
    return json.loads(REGISTRY.read_text())


def candidates(reg, archetypes, levels):
    return sorted((r for r in reg if r["archetype"] in archetypes and (levels is None or r["perturbation_level"] in levels)),
                  key=lambda r: r["id"])


def _rng(name, seed):
    return random.Random(int(hashlib.sha256(("%s|%d" % (name, seed)).encode()).hexdigest()[:16], 16))


def lineup(scn, seed, reg=None):
    """Five opponent bot directories (relative to S2), in seat order, a pure function of (scenario, seed)."""
    if scn["kind"] == "listed":                   # field_v0.json: lineups precomputed from (scenario, seed) by pool/scenarios/make_field_v0.py
        if str(seed) not in scn["lineups"]:
            raise KeyError("scenario %s has no precomputed lineup for seed %s (rebuild with --seeds)" % (scn["name"], seed))
        return list(scn["lineups"][str(seed)])
    reg = reg or load_registry()
    rng = _rng(scn["name"], seed)
    if scn["kind"] == "fixed":
        return list(scn["bots"])
    if scn["kind"] == "one_type":
        pool = candidates(reg, [scn["archetype"]], scn.get("levels"))
        order = pool[:]
        rng.shuffle(order)
        pick = order[:5]
        while len(pick) < 5:                      # fewer than five distinct agents: repeat (with fresh draws)
            pick.append(rng.choice(pool))
        rng.shuffle(pick)
    elif scn["kind"] == "mixed":
        archs, w = zip(*sorted(scn["weights"].items()))
        pick = []
        for _ in range(5):
            for _try in range(20):                # avoid repeating the same agent when an alternative exists
                a = rng.choices(archs, weights=w)[0]
                c = rng.choice(candidates(reg, [a], scn["levels"]))
                if c not in pick:
                    break
            pick.append(c)
    else:
        raise ValueError(scn["kind"])
    if scn["split"] in ("develop", "validate", "sealed"):
        for c in pick:                            # guard: the recipe must stay inside its split
            assert split_of(c["archetype"], c["perturbation_level"]) == scn["split"], (scn["name"], c["id"])
    return [c["path"] for c in pick]


def load_scenarios(path):
    d = json.loads(Path(path).read_text())
    return d["scenarios"]


def sealed_log(line):
    with open(SEALED_LOG, "a") as f:
        f.write(line.rstrip("\n") + "\n")
