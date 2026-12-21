#!/usr/bin/env python3
"""All-in equity of the 169 starting-hand classes vs 1 and vs 3 random hands (Monte Carlo, fixed seeds) and write
the two tables into the marked block of s9/ghost.py.   .venv/bin/python tools/ghost/gen_preflop.py [--trials 60000]"""
import argparse, json, multiprocessing as mp, random, re, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
import eval7
from s9 import ghost as G

def rep_cards():
    seen, out = {}, {}
    for k, (i, j) in enumerate(G._PAIRS):
        c = int(G.PF_CLASS[k])
        if c not in out:
            out[c] = (i, j)
    return out

def eq(args):
    cls, (i, j), trials, nopp = args
    rnd = random.Random(1000 * nopp + cls)
    ec = [eval7.Card(c) for c in G.CARDS]
    rest = [c for c in range(52) if c not in (i, j)]
    hero = [ec[i], ec[j]]
    tot = 0.0
    for _ in range(trials):
        d = rnd.sample(rest, 5 + 2 * nopp)
        board = [ec[c] for c in d[:5]]
        h = eval7.evaluate(board + hero)
        best, ties = -1, 0
        for o in range(nopp):
            v = eval7.evaluate(board + [ec[d[5 + 2 * o]], ec[d[6 + 2 * o]]])
            if v > best:
                best, ties = v, 1
            elif v == best:
                ties += 1
        if h > best:
            tot += 1
        elif h == best:
            tot += 1.0 / (ties + 1)
    return cls, tot / trials

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--trials", type=int, default=60000); a = ap.parse_args()
    reps = rep_cards()
    res = {}
    with mp.Pool(4) as p:
        for nopp in (1, 3):
            r = dict(p.map(eq, [(c, rc, a.trials, nopp) for c, rc in sorted(reps.items())]))
            res[nopp] = [round(r[c], 5) for c in range(G.N_CLASS)]
    json.dump(res, open(S2 / "results/ghost/preflop_tables.json", "w"))
    f = S2 / "s9" / "ghost.py"
    s = f.read_text()
    blk = "# --- BEGIN PF TABLES (written by tools/ghost/gen_preflop.py) ---\n_PF_EQ1 = %r\n_PF_EQ3 = %r\n# --- END PF TABLES ---" % (tuple(res[1]), tuple(res[3]))
    s = re.sub(r"# --- BEGIN PF TABLES.*?# --- END PF TABLES ---", lambda m: blk, s, flags=re.S)
    f.write_text(s)
    print("ok", res[1][:5], res[3][:5])
