#!/usr/bin/env python3
"""Develop-only mixed tables for the structural-prior test (d): three develop house agents (e0/e1 of neutral/tight/loose/
aggressive) + two reference bots (rotating pair from aggressor/shark/template) + 'hero_standin' (house neutral-e0 copy).
24 matches x 400 hands, subprocess mode, 3 processes.  -> results/oppmodel/sp_mixed.jsonl
Run:  unshare --user --map-root-user --net .venv/bin/python tools/oppmodel/sp_gen_mixed.py"""
import json, multiprocessing as mp, random, re, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
from sandbox import match as M            # noqa: E402
from s9.obs import from_engine_events     # noqa: E402
HOUSE = S2 / "pool" / "house"
OUT = S2 / "results" / "oppmodel"
DEV = [p.name for p in sorted(HOUSE.iterdir()) if re.match(r"nlhe6-(neutral|tight|loose|aggressive)-e[01]", p.name)]
PAIRS = [("aggressor", "shark"), ("aggressor", "template"), ("shark", "template")]


def jobs():
    rnd = random.Random(2027)
    out = []
    for t in range(24):
        hs = rnd.sample(DEV, 3)
        tb = {h: str(HOUSE / h) for h in hs}
        for r in PAIRS[t % 3]:
            tb[r] = str(S2 / "bots" / r)
        tb["hero_standin"] = str(HOUSE / "nlhe6-neutral-e0")
        out.append(("spmix%02d" % t, tb, 780000 + t))
    return out


def play(job):
    mid, tb, seed = job
    r = M.run_match(mid, tb, n_hands=400, seed=seed)
    return {"match_id": mid, "bots": list(tb), "seed": seed, "errors": {k: len(v) for k, v in r["bot_errors"].items()},
            "hands": [from_engine_events(h, mid) for h in r["hands"]]}


if __name__ == "__main__":
    js = jobs()
    with mp.Pool(3) as p, open(OUT / "sp_mixed.jsonl", "w") as f:
        for r in p.imap_unordered(play, js):
            f.write(json.dumps(r) + "\n"); f.flush()
    print(len(js), "matches written")
