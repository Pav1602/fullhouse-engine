"""Seeded matches: hero (instrumented base | callflop variant | uninstrumented control) vs develop tables.
Tables (hero is seat-rotated through all 6 seats): neutral/tight/loose/aggressive house agents at e0,e1 (5 opponents:
e0, e1-s0, e1-s1, e1-s2, e0 again), plus the reference-bot table. subprocess mode, 8 workers. Usage: run_matches.py SEEDS HANDS [arms]"""
import sys
from pathlib import Path
S = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S))
from bench.runner import MatchSpec, run_specs
H = S / "pool/house"
def house(a):
    return [str(H / ("nlhe6-%s-%s" % (a, l))) for l in ("e0", "e1-s0", "e1-s1", "e1-s2", "e0")]
TABLES = {a: house(a) for a in ("neutral", "tight", "loose", "aggressive")}
TABLES["ref"] = [str(S / "bots" / b) for b in ("aggressor", "mathematician", "ref_bot_2", "shark", "template")]
def specs(seeds, hands, arms):
    out = []
    for t, opp in TABLES.items():
        ids = [Path(o).name for o in opp]
        ids = [n if ids[:i].count(n) == 0 else n + "_2" for i, n in enumerate(ids)]
        for seed in seeds:
            for rot in range(6):
                for arm in arms:
                    d = str(S / "experiments/flopfold" / arm)
                    out.append(MatchSpec(bots=opp[:rot] + [d] + opp[rot:], ids=ids[:rot] + ["hero"] + ids[rot:], seed=seed, hands=hands,
                                         match_id="ff_%s_s%d_r%d" % (t, seed, rot), tag={"arm": arm, "table": t, "rot": rot, "seed": seed}))
    return out
if __name__ == "__main__":
    n = int(sys.argv[1]); hands = int(sys.argv[2]); arms = sys.argv[3].split(",") if len(sys.argv) > 3 else ["base", "callflop"]
    run_specs(specs(range(1, n + 1), hands, arms), run_id=sys.argv[4] if len(sys.argv) > 4 else "flopfold_main", workers=8, progress=False)
