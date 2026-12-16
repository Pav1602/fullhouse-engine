"""Match specs for the postflop pricing. Hero = frozen ev3g (results/experiments/ev3/frozen/ev3g), id "hero", six rotations.
Tables: develop ghost (4 scenarios), develop house (5: one-type neutral/tight/loose/aggressive + mixed), reference_bots. No validate/sealed names.
Ghost lineups exist for seeds 1-120 only; for deck seed s the lineup of seed ((s-301) % 120) + 1 is used (decks differ; documented in the note).
Usage: pp_specs.py LO HI  -> specs/<name>.json under results/experiments/postflop_pricing/specs/"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
S2 = HERE.parents[2]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, dedupe_ids          # noqa: E402
from bench.scenarios import lineup, load_registry       # noqa: E402

HERO = S2 / "results/experiments/ev3/frozen/ev3g"
FAMILY = {"ghost": ["develop_ghost_field", "develop_ghost_loose", "develop_ghost_tight", "develop_ghost_aggressive"],
          "house": ["develop_one_neutral", "develop_one_tight", "develop_one_loose", "develop_one_aggressive", "develop_mixed"],
          "ref": ["reference_bots"]}


def scenarios():
    out = {}
    for f in ("ghost_v0", "house_v0"):
        for s in json.load(open(S2 / "pool/scenarios" / (f + ".json")))["scenarios"]:
            out[s["name"]] = s
    return out


def specs(lo, hi, fams=("ghost", "house", "ref"), hands=400):
    scn = scenarios(); reg = load_registry(); out = []
    for fam in fams:
        for n in FAMILY[fam]:
            assert not n.startswith(("validate_", "sealed_")) and scn[n]["split"] in ("develop", "reference"), n
            for seed in range(lo, hi + 1):
                ls = ((seed - 301) % 120) + 1 if n.startswith("develop_ghost") else seed
                opp = [str((S2 / p).resolve()) for p in lineup(scn[n], ls, reg)]
                oids = dedupe_ids([Path(o).name for o in opp])
                for rot in range(6):
                    out.append((fam, MatchSpec(bots=opp[:rot] + [str(HERO)] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=hands,
                                               match_id="pp_%s_s%d_r%d" % (n, seed, rot),
                                               tag={"table": n, "family": fam, "seed": seed, "rot": rot, "hero": "hero"})))
    return out


if __name__ == "__main__":
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    d = HERE / "specs"; d.mkdir(exist_ok=True)
    for fam, sp in specs(lo, hi):
        r = sp.resolved()
        (d / (r.match_id + ".json")).write_text(json.dumps(r.__dict__))
    print(len(list(d.glob("*.json"))), "specs")
