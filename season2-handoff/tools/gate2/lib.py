"""Gate 2 unit definitions (single source for the runner and the analysis).  Everything is a pure function of (mode, unit): lineups come from files or sha256-seeded draws.
mode "real" = the Gate 2 units; mode "plumbing" = develop-only stand-ins, one seed, 50 hands (never a validation or sealed unit).
Hero id is always "hero"; match id is the same in both arms; tag {unit, scenario, seed, rot, hero, arm}."""
import hashlib, json, os, random
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
FROZEN = S2 / "results/experiments/ev3/frozen"
REF = FROZEN / "ev3g"
MIRROR = S2 / "results/experiments/mirror/frozen"
HANDS = 400
ATTEMPT = int(os.environ.get("G2_ATTEMPT", "1"))          # 2 = second attempt (fresh seeds, run ids g2b_*)
PRE, PRE_REF = ("g2", "g2_ref") if ATTEMPT == 1 else ("g2b", "g2b_ref")
CONTAINER_UNITS = ("g21c", "g22", "g22x")
SUB_UNITS = ("g21h", "g21g", "g24b", "g25")
FAMILY = {"g21h": "house", "g21g": "ghost", "g21c": "container"}
G25_UNITS = {   # name: (engine, seats, start stack per seat or None, hands)
    "H800": ("2026", 6, None, 800), "D50": ("2026", 6, 5000, 400), "D25": ("2026", 6, 2500, 400), "S8": ("2027", 8, None, 400), "S10": ("2027", 10, None, 400)}
HABITS = ["base_flags_off", "atlas_reraise", "atlas_fourbet", "defender_raise"]      # g24b heroes; base_flags_off is the control


def seeds(mode, unit):
    if mode == "plumbing":
        return [101] if unit in ("g22", "g22x") else [1] if unit != "g25" else [1201]
    if ATTEMPT == 2:
        return {"g21h": range(141, 181), "g21g": range(125, 149), "g21c": range(125, 149), "g22": range(1149, 1197), "g22x": range(1197, 1245),
                "g24b": range(1321, 1341), "g25": range(1211, 1221)}[unit]
    return {"g21h": range(101, 141), "g21g": range(101, 125), "g21c": range(101, 125), "g22": range(1101, 1149), "g22x": range(1149, 1197),
            "g24b": range(1301, 1321), "g25": range(1201, 1211)}[unit]


def hands(mode, unit):
    return 50 if mode == "plumbing" else HANDS


def scenarios(mode, unit):
    """list of (scenario name, lineup function seed -> five opponent dirs relative to S2)."""
    from bench.scenarios import lineup, load_registry
    reg = load_registry()
    def from_file(path, names):
        d = json.loads((S2 / path).read_text())
        out = []
        for s in d["scenarios"]:
            if s["name"] in names:
                out.append((s["name"], (lambda seed, s=s: lineup(s, seed, reg)), s["split"]))
        assert len(out) == len(names), names
        return out
    if unit == "g21h":
        names = ["develop_one_neutral"] if mode == "plumbing" else ["validate_one_neutral", "validate_one_tight", "validate_one_loose", "validate_one_aggressive", "validate_one_nit", "validate_one_maniac", "validate_mixed"]
        r = from_file("pool/scenarios/house_v0.json", names)
    elif unit == "g21g":
        r = from_file("pool/scenarios/ghost_v0.json", ["develop_ghost_field"]) if mode == "plumbing" else from_file("pool/scenarios/ghost_validate_v0.json", ["validate_ghost_field", "validate_ghost_loose", "validate_ghost_tight", "validate_ghost_aggressive"])
    elif unit == "g21c":
        r = from_file("results/experiments/realcode/field_gate1_v0.json", ["develop_field"] if mode == "plumbing" else ["validate_field", "validate_clones", "validate_strong_partial"])
    elif unit in ("g22", "g22x"):
        if mode == "plumbing":
            d = json.loads((S2 / "pool/scenarios/forecast_dev_v1.json").read_text()); r = [("forecast_dev_v1", (lambda seed: ["pool/forecast/" + n for n in d["lineups"][str(seed)]]), "develop")]
        else:
            d = json.loads((S2 / "pool/scenarios/forecast_val_v1.json").read_text()); r = [("forecast_val_v1", (lambda seed: ["pool/forecast/" + n for n in d["lineups"][str(seed)]]), "validation")]
    else:
        raise KeyError(unit)
    for name, _, split in r:
        assert mode != "plumbing" or split == "develop", name
        assert not name.startswith("sealed_"), name
    return [(n, f) for n, f, _ in r]


def rng_for(*a):
    return random.Random(int(hashlib.sha256("|".join(map(str, a)).encode()).hexdigest()[:16], 16))


def g25_opponents(table, seed, k, reg, ghosts):
    """k opponent dirs (relative to S2): 'house' = develop_mixed recipe (e0/e1), 'ghost' = k draws from the develop_ghost_field bots (same rule as results/experiments/fmt2/fmt2_run.py)."""
    from bench.scenarios import candidates
    r = rng_for(table, seed, k)
    if table == "house":
        archs, w = ["aggressive", "loose", "neutral", "tight"], [0.2, 0.2, 0.4, 0.2]
        pick = []
        for _ in range(k):
            for _t in range(20):
                a = r.choices(archs, weights=w)[0]
                c = r.choice(candidates(reg, [a], ["e0", "e1"]))
                if c not in pick:
                    break
            pick.append(c)
        return [c["path"] for c in pick]
    return r.sample(ghosts, k)


def build_specs(mode, unit, hero_dir, arm, build_dir=None):
    """List of MatchSpec dicts (bots, ids, seed, hands, match_id, tag, engine, start_stacks) for one arm of one unit."""
    from bench.runner import dedupe_ids
    hero = str(Path(hero_dir).resolve())
    out = []
    H = hands(mode, unit)
    if unit in ("g21h", "g21g", "g21c", "g22", "g22x"):
        for scn, lf in scenarios(mode, unit):
            for seed in seeds(mode, unit):
                opp = [str((S2 / p).resolve()) for p in lf(seed)]
                oids = dedupe_ids([Path(o).name for o in opp])
                for rot in range(6):
                    out.append(dict(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=H, match_id="%s_%s_%s_s%d_r%d" % (PRE, unit, scn, seed, rot),
                                    tag={"unit": unit, "scenario": scn, "seed": seed, "rot": rot, "hero": "hero", "arm": arm}, engine="2026", start_stacks=None))
    elif unit == "g24b":      # arm = habit hero name; table = five copies of the candidate (build_dir, release folder)
        opp = [str(Path(build_dir).resolve())] * 5
        oids = dedupe_ids([Path(o).name for o in opp])
        for seed in seeds(mode, unit):
            for rot in range(6):
                out.append(dict(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=H, match_id="%s_g24b_s%d_r%d" % (PRE, seed, rot),
                                tag={"unit": unit, "scenario": "mirror", "seed": seed, "rot": rot, "hero": "hero", "arm": arm}, engine="2026", start_stacks=None))
    elif unit == "g25":
        reg = load_registry_cached()
        g = json.loads((S2 / "pool/scenarios/ghost_v0.json").read_text())["scenarios"][0]
        ghosts = sorted({p for l in g["lineups"].values() for p in l})
        for uname, (eng, n, stack, hh) in G25_UNITS.items():
            for table in (("ghost",) if mode == "plumbing" else ("ghost", "house")):
                for seed in seeds(mode, unit):
                    opp = [str((S2 / p).resolve()) for p in g25_opponents(table, seed, n - 1, reg, ghosts)]
                    oids = ["o%d_%s" % (i, Path(o).name) for i, o in enumerate(opp)]
                    for rot in range(n):
                        out.append(dict(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=(50 if mode == "plumbing" else hh),
                                        match_id="%s_g25_%s_%s_s%d_r%d" % (PRE, uname, table, seed, rot),
                                        tag={"unit": unit, "scenario": "%s/%s" % (uname, table), "g25": uname, "seats": n, "seed": seed, "rot": rot, "hero": "hero", "arm": arm},
                                        engine=eng, start_stacks=([stack] * n if stack else None)))
    else:
        raise KeyError(unit)
    return out


_REG = []
def load_registry_cached():
    from bench.scenarios import load_registry
    if not _REG:
        _REG.append(load_registry())
    return _REG[0]
