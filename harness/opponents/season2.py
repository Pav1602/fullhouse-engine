"""
Season 2 opponent splits for last season's load_pool: names and bot paths, read from season2-handoff.

    load_split(split, gate=False) -> {bot_id: absolute bot.py path}   house bots (registry_house.json, split by the bench's
                                                                      own split_of) + pool/registry.json bots of that split
    scenario_names(split, gate=False) -> [scenario name]              table scenarios of that split
    pool_hash(pool) -> str                                            sha256 over names, paths and bot.py bytes

validate and sealed are refused unless gate=True (the cli's --i-know-this-is-a-gate). A sealed request is written to
SEALED_LOG.md through the bench's own bench.scenarios.sealed_log; nothing here re-implements or bypasses it.
"""
import datetime
import hashlib
import json
from pathlib import Path

from harness import official as off


def _bench_scenarios():
    return off.import_bench()[2]


def _gate(split, gate, what):
    if split not in ("develop", "validate", "sealed"):
        raise ValueError("split must be develop, validate or sealed, got %r" % (split,))
    off.check_split([split], gate, what)
    if split == "sealed":
        _bench_scenarios().sealed_log("%s | %s | harness.opponents.season2 | reason: --i-know-this-is-a-gate" % (
            datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%SZ"), what))


def load_split(split="develop", gate=False):
    bs = _bench_scenarios()
    _gate(split, gate, "season 2 pool split %r" % split)
    pool = {}
    for r in bs.load_registry():
        if bs.split_of(r["archetype"], r["perturbation_level"]) == split:
            pool[r["id"]] = str((off.S2_ROOT / r["path"] / "bot.py").resolve())
    for r in json.loads((off.S2_ROOT / "pool" / "registry.json").read_text()):
        if r.get("split") == split and r.get("kind") == "bot" and r.get("scenario_eligible"):
            pool[r["id"]] = str((off.S2_ROOT / r["path"]).resolve())
    return pool


def scenario_names(split="develop", gate=False):
    _gate(split, gate, "season 2 scenarios of split %r" % split)
    names = []
    for f in sorted(off.SCENARIO_DIR.glob("*.json")):
        d = json.loads(f.read_text())
        if isinstance(d, dict):
            names += [s["name"] for s in d.get("scenarios", []) if isinstance(s, dict) and s.get("split") == split]
    return names


def pool_hash(pool):
    h = hashlib.sha256()
    for name, path in sorted(pool.items()):
        h.update(("%s\0%s\0" % (name, path)).encode())
        h.update(hashlib.sha256(Path(path).read_bytes()).digest())
    return h.hexdigest()[:16]
