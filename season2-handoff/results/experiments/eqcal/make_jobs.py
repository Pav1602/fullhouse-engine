"""Job lists for the eq_cal runs (run by results/experiments/forecast/bust/driver.py, which records every card, action and hero debug row).

  make_jobs.py ARM HERO_DIR FAMILY LO HI OUT.json
  FAMILY: rival  (pool/scenarios/forecast_dev_v1.json rule; bots t01 t03 t05 t06 t08 t09 t11 t12 only)
          ghost  (one develop ghost table per seed: develop ghost tables in turn, lineup seed s-400)
          house  (one develop house table per seed, in turn; lineup seed = deck seed)
          ref    (reference_bots)
Match id: <ARM>_<family>_s<seed>_r<rot>; six rotations per seed; hero id "hero".
"""
import hashlib, json, random, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))

DEV = ["t01_theory", "t03_rebuild", "t05_antiaggro", "t06_equity", "t08_tables", "t09_pressure", "t11_weekend_a", "t12_weekend_b"]
GHOST = ["develop_ghost_field", "develop_ghost_loose", "develop_ghost_tight", "develop_ghost_aggressive"]
HOUSE = ["develop_one_neutral", "develop_one_tight", "develop_one_loose", "develop_one_aggressive", "develop_mixed"]


def scenarios():
    out = {}
    for f in ("ghost_v0", "house_v0"):
        for s in json.load(open(S2 / "pool/scenarios" / (f + ".json")))["scenarios"]:
            out[s["name"]] = s
    return out


def opponents(fam, seed):
    if fam == "rival":
        r = random.Random(int(hashlib.sha256(("forecast_dev_v1|%d" % seed).encode()).hexdigest()[:8], 16))
        lin = r.sample(sorted(DEV), 5)
        assert not set(lin) - set(DEV)
        return [str(S2 / "pool/forecast" / n) for n in lin], lin, "fdev"
    from bench.runner import dedupe_ids
    from bench.scenarios import lineup, load_registry
    scn, reg = scenarios(), load_registry()
    if fam == "ghost":
        n = GHOST[seed % len(GHOST)]
        ls = seed - 400 if seed > 400 else seed
    elif fam == "house":
        n, ls = HOUSE[seed % len(HOUSE)], seed
    else:
        n, ls = "reference_bots", seed
    assert not n.startswith(("validate_", "sealed_")) and scn[n]["split"] in ("develop", "reference"), n
    opp = [str((S2 / p).resolve()) for p in lineup(scn[n], ls, reg)]
    return opp, dedupe_ids([Path(o).name for o in opp]), n


def main():
    arm, hero, fam, lo, hi, out = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
    hero = str((S2 / hero).resolve())
    jobs = []
    for s in range(lo, hi + 1):
        o, ids, table = opponents(fam, s)
        for rot in range(6):
            mid = "%s_%s_s%d_r%d" % (arm, fam, s, rot)
            spec = {"bots": o[:rot] + [hero] + o[rot:], "ids": ids[:rot] + ["hero"] + ids[rot:], "seed": s, "hands": 400, "match_id": mid,
                    "tag": {"seed": s, "rot": rot, "hero": "hero", "table": table, "family": "forecast" if fam == "rival" else fam, "arm": arm}}
            jobs.append({"name": mid, "spec": spec})
    json.dump(jobs, open(out, "w"))
    print(len(jobs), "jobs ->", out)


if __name__ == "__main__":
    main()
