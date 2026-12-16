"""Mixed ghost tables for V1/V2: every profiled ghost (index.json) in random six-seat tables, balanced appearances, 400 hands.

  .venv/bin/python -m tools.ghostfield.make_v1_specs --tables 700 --out results/experiments/ghostfield/v1_specs.json
"""
import argparse, json, os, random, sys
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from tools.ghostfield.common import GHOSTS, OUT


def main(a):
    idx = json.load(open(os.path.join(GHOSTS, a.profiles, "index.json")))
    ids = [os.path.basename(r["dir"]) for r in idx]
    dirs = {os.path.basename(r["dir"]): r["dir"] for r in idx}
    rnd = random.Random(a.seed)
    pool, specs = [], []
    while len(specs) < a.tables:
        while len(pool) < 6:
            blk = ids[:]
            rnd.shuffle(blk)
            pool += blk
        table, rest = [], []
        for g in pool:
            (table if len(table) < 6 and g not in table else rest).append(g)
            if len(table) == 6:
                break
        pool = rest + pool[len(table) + len(rest):] if False else [g for g in pool if g not in table or False]
        if len(table) < 6:
            continue
        # remove exactly one copy of each table member from the pool
        for g in table:
            pool.remove(g) if g in pool else None
        rnd.shuffle(table)
        i = len(specs)
        specs.append({"name": "v1_%04d" % i, "bots": [dirs[g] for g in table], "ids": table, "seed": a.seed0 + i, "hands": a.hands,
                      "match_id": "v1_%04d" % i})
    json.dump(specs, open(a.out, "w"))
    from collections import Counter
    c = Counter(g for s in specs for g in s["ids"])
    print(len(specs), "tables; appearances per ghost min/median/max", min(c.values()), sorted(c.values())[len(c) // 2], max(c.values()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--profiles", default="profiles")
    ap.add_argument("--tables", type=int, default=700)
    ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--seed0", type=int, default=50001)
    ap.add_argument("--out", default=os.path.join(OUT, "v1_specs.json"))
    main(ap.parse_args())
