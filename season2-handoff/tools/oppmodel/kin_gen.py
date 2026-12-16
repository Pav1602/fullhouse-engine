#!/usr/bin/env python3
"""Extra bench matches for the kin-pooling tests (DEVELOP house agents only; e0/e1).
  one : 4 archetypes x 12 seeds. Table = the five agents of results/experiments/probe_reraise/tables.json for that archetype
        + a sixth seat 'hero_standin' (copy of the archetype's e0 agent).   -> results/oppmodel/kin_one.jsonl
  mix : 24 tables of the develop_mixed scenario (weights neutral .4, tight/loose/aggressive .2 each, each seat drawn
        independently from the e0/e1 agents of its archetype).             -> results/oppmodel/kin_mix.jsonl
72 matches x 400 hands, subprocess mode, 4 processes, no network (run inside unshare --net).
Each line also stores 'kin_meta': bot id -> archetype label."""
import json, multiprocessing as mp, random, re, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
from sandbox import match as M            # noqa: E402
from s9.obs import from_engine_events     # noqa: E402
OUT = S2 / "results" / "oppmodel"
HOUSE = S2 / "pool" / "house"
T = json.load(open(S2 / "results/experiments/probe_reraise/tables.json"))
ARCH = ["neutral", "tight", "loose", "aggressive"]
DEV = {a: [p.name for p in sorted(HOUSE.iterdir()) if re.match(r"nlhe6-%s-e[01]" % a, p.name)] for a in ARCH}


def dedupe(paths):
    seen, out = {}, {}
    for p in paths:
        n = Path(p).name
        seen[n] = seen.get(n, 0) + 1
        out[n if seen[n] == 1 else "%s_%d" % (n, seen[n])] = str(S2 / p) if not str(p).startswith("/") else p
    return out


def jobs():
    js = []
    for ai, a in enumerate(ARCH):
        five = dedupe(T[ai])
        for sd in range(12):
            tb = dict(five)
            tb["hero_standin"] = str(HOUSE / ("nlhe6-%s-e0" % a))
            js.append(("kone_%s_%02d" % (a, sd), tb, 760000 + ai * 100 + sd))
    rnd = random.Random(99)
    for t in range(24):
        picks = [rnd.choices(ARCH, [.4, .2, .2, .2])[0] for _ in range(6)]
        paths = [str(HOUSE / rnd.choice(DEV[a])) for a in picks]
        js.append(("kmix_%02d" % t, dedupe(paths), 770000 + t))
    return js


def meta(tb):
    out = {}
    for b, p in tb.items():
        n = Path(p).name
        out[b] = n.split("-")[1]
    return out


def play(job):
    mid, tb, seed = job
    r = M.run_match(mid, tb, n_hands=400, seed=seed)
    return {"match_id": mid, "bots": list(tb), "kin_meta": meta(tb), "seed": seed,
            "errors": {k: len(v) for k, v in r["bot_errors"].items()},
            "hands": [from_engine_events(h, mid) for h in r["hands"]]}


if __name__ == "__main__":
    js = jobs()
    with mp.Pool(4) as p, open(OUT / "kin_bench.jsonl", "w") as f:
        for r in p.imap_unordered(play, js):
            f.write(json.dumps(r) + "\n")
    print(len(js), "matches written")
