#!/usr/bin/env python3
"""Generate seeded house / reference-bot tables with the official engine (sandbox/match.py, subprocess mode)
and store each match as abstract hand records (s9.obs) in results/oppmodel/<name>.jsonl.

  fit   : 90 random 6-agent tables from the DEVELOP agents (neutral,tight,loose,aggressive at e0,e1)
  ref   : 40 tables, the five organiser reference bots + 1 house filler (filler seats are dropped when fitting)
  val   : 60 tables of agents NOT used for fitting: 30 one-type tables (nit/maniac e0-e3, neutral/tight/loose/
          aggressive e2-e3), 30 mixed tables of the same pool.  (sealed station/trapper are never touched.)
Run (no network):  unshare --user --map-root-user --net .venv/bin/python tools/oppmodel/gen_house.py fit
"""
import json, multiprocessing as mp, random, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
from sandbox import match as M            # noqa: E402
from s9.obs import from_engine_events     # noqa: E402

HOUSE = S2 / "pool" / "house"
OUT = S2 / "results" / "oppmodel"
reg = json.load(open(HOUSE / "registry_house.json"))
agents = reg if isinstance(reg, list) else reg.get("agents", reg)
AG = {a["id"]: a for a in agents}
DEV = [i for i, a in AG.items() if a["archetype"] in ("neutral", "tight", "loose", "aggressive") and a["perturbation_level"] in ("e0", "e1")]
VAL_ONE = {"nit": ["e0", "e1", "e2", "e3"], "maniac": ["e0", "e1", "e2", "e3"], "neutral": ["e2", "e3"], "tight": ["e2", "e3"],
           "loose": ["e2", "e3"], "aggressive": ["e2", "e3"]}
VAL = [i for i, a in AG.items() if a["perturbation_level"] in VAL_ONE.get(a["archetype"], [])]
REFS = ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]


def jobs(kind):
    rnd = random.Random({"fit": 11, "ref": 12, "val": 13}[kind])
    out = []
    if kind == "fit":
        for t in range(90):
            out.append(("fit%03d" % t, {b: str(HOUSE / b) for b in rnd.sample(DEV, 6)}, 710000 + t))
    elif kind == "ref":
        for t in range(40):
            tb = {b: str(S2 / "bots" / b) for b in REFS}
            tb["filler_" + "nlhe6-neutral-e0"] = str(HOUSE / "nlhe6-neutral-e0")
            out.append(("ref%03d" % t, tb, 720000 + t))
    else:
        by = {}
        for i in VAL:
            by.setdefault(AG[i]["archetype"], []).append(i)
        for t in range(30):
            arch = sorted(by)[t % len(by)]
            pool = by[arch]
            tb = rnd.sample(pool, 6) if len(pool) >= 6 else (pool + rnd.sample(pool, 6 - len(pool)))
            tb = list(dict.fromkeys(tb))
            while len(tb) < 6:
                tb.append(rnd.choice([x for x in pool if x not in tb]))
            out.append(("valone%03d_%s" % (t, arch), {b: str(HOUSE / b) for b in tb}, 730000 + t))
        for t in range(30):
            out.append(("valmix%03d" % t, {b: str(HOUSE / b) for b in rnd.sample(VAL, 6)}, 740000 + t))
    return out


def play(job):
    mid, tb, seed = job
    r = M.run_match(mid, tb, n_hands=400, seed=seed)
    hands = [from_engine_events(h, mid) for h in r["hands"]]
    return {"match_id": mid, "bots": list(tb), "seed": seed, "errors": {k: len(v) for k, v in r["bot_errors"].items()}, "hands": hands}


if __name__ == "__main__":
    kind = sys.argv[1]
    js = jobs(kind)
    OUT.mkdir(parents=True, exist_ok=True)
    with mp.Pool(10) as p, open(OUT / ("%s.jsonl" % kind), "w") as f:
        for r in p.imap_unordered(play, js):
            f.write(json.dumps(r) + "\n")
    print(kind, len(js), "matches written")
