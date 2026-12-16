#!/usr/bin/env python3
"""Generate seeded bench matches (develop agents + reference bots) with full hole cards, for the ghost-range study.

One file per match: results/ghost/bench/<match_id>.json.gz with
  {match_id, seed, ids, types{id: label}, cards_check{n_showdown, n_mismatch}, hands:[{rec, hole{bot:[c,c]}, board[5]}]}
rec is the abstract hand record of s9.obs (from_engine_events); hole cards come from bench.decks (seed) and are
checked against the engine's showdown 'revealed' cards. Subprocess mode (USE_DOCKER=false), seeds the bots via
bench.seedshim like bench.runner. At most 4 processes.

Run (no network):  unshare --user --map-root-user --net .venv/bin/python tools/ghost/gen_bench.py [--workers 4]
Develop set only: agents neutral/tight/loose/aggressive at e0,e1 plus the five reference bots.
"""
import argparse, gzip, json, multiprocessing as mp, os, random, re, shutil, sys, tempfile, time
from pathlib import Path

S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
os.environ["USE_DOCKER"] = "false"
os.environ["PYTHONHASHSEED"] = "0"

HOUSE = S2 / "pool" / "house"
OUT = S2 / "results" / "ghost" / "bench"
REFS = ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]
ARCH = ["neutral", "tight", "loose", "aggressive"]


def dev_agents():
    reg = json.load(open(HOUSE / "registry_house.json"))
    reg = reg if isinstance(reg, list) else reg.get("agents", reg)
    return sorted(a["id"] for a in reg if a["archetype"] in ARCH and a["perturbation_level"] in ("e0", "e1")), {a["id"]: a["archetype"] for a in reg}


def label(bot_id, archmap):
    base = bot_id if bot_id in REFS else re.sub(r"_\d+$", "", bot_id)
    if base in REFS:
        return "ref:" + base
    return "house:" + archmap[base]


def jobs():
    dev, archmap = dev_agents()
    rnd = random.Random(9100)
    by = {a: [i for i in dev if archmap[i] == a] for a in ARCH}
    out = []
    t = 0

    def add(kind, ids):
        nonlocal t
        out.append({"mid": "gb%03d_%s" % (t, kind), "seed": 9100000 + t, "ids": ids})
        t += 1
    for _ in range(60):                                   # mixed house tables
        add("mixh", rnd.sample(dev, 6))
    for k in range(32):                                   # one-type tables (4 agents per type: 2 repeated)
        pool = by[ARCH[k % 4]]
        ids = pool + rnd.sample(pool, 2)
        rnd.shuffle(ids)
        add("one_" + ARCH[k % 4], ids)
    for _ in range(30):                                   # five reference bots + one house filler
        ids = list(REFS) + [rnd.choice(dev)]
        rnd.shuffle(ids)
        add("refs", ids)
    for _ in range(28):                                   # three reference bots + three house agents
        ids = rnd.sample(REFS, 3) + rnd.sample(dev, 3)
        rnd.shuffle(ids)
        add("refmix", ids)
    return out


def dedupe(ids):
    seen, res = {}, []
    for i in ids:
        seen[i] = seen.get(i, 0) + 1
        res.append(i if seen[i] == 1 else "%s_%d" % (i, seen[i]))
    return res


def play(job):
    from sandbox.match import run_match
    from bench.seedshim import make_shim
    from bench.decks import reconstruct_match
    from s9.obs import from_engine_events
    f = OUT / (job["mid"] + ".json.gz")
    if f.exists():
        return job["mid"], "cached"
    dev, archmap = dev_agents()
    ids = dedupe(job["ids"])
    src = {}
    for orig, bid in zip(job["ids"], ids):
        src[bid] = str(S2 / "bots" / orig) if orig in REFS else str(HOUSE / orig)
    tmp = Path(tempfile.mkdtemp(prefix="ghost_" + job["mid"] + "_"))
    try:
        paths = {bid: str(make_shim(src[bid], bid, job["seed"], tmp)) for bid in ids}
        res = run_match(job["mid"], paths, n_hands=400, seed=job["seed"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    prev = {b: 10000 for b in ids}
    net = {b: [] for b in ids}
    for h in res["hands"]:
        for b in ids:
            if b in h["final_stacks"]:
                net[b].append(h["final_stacks"][b] - prev[b])
                prev[b] = h["final_stacks"][b]
            else:
                net[b].append(0)
    rec = reconstruct_match(ids, net, job["seed"], len(res["hands"]))
    hands, nsd, nbad = [], 0, 0
    for h, r in zip(res["hands"], rec):
        ab = from_engine_events(h, job["mid"])
        if h.get("showdown"):
            for b, cs in (h.get("revealed_cards") or {}).items():
                nsd += 1
                if sorted(cs) != sorted(r["hole"][b]):
                    nbad += 1
        hands.append({"rec": ab, "hole": r["hole"], "board": r["board"]})
    out = {"match_id": job["mid"], "seed": job["seed"], "ids": ids,
           "types": {b: label(b, archmap) for b in ids}, "cards_check": {"n_revealed": nsd, "n_mismatch": nbad},
           "errors": {k: len(v) for k, v in res["bot_errors"].items()}, "duration_s": res["duration_s"], "hands": hands}
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(str(f) + ".tmp", "wt") as fh:
        json.dump(out, fh)
    os.replace(str(f) + ".tmp", f)
    return job["mid"], "ok nbad=%d/%d %.0fs" % (nbad, nsd, res["duration_s"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    js = jobs()
    if a.limit:
        js = js[:a.limit]
    t0 = time.time()
    with mp.Pool(min(4, a.workers)) as p:
        for i, (mid, st) in enumerate(p.imap_unordered(play, js)):
            print("[%d/%d] %s %s  (%.0fs)" % (i + 1, len(js), mid, st, time.time() - t0), flush=True)
