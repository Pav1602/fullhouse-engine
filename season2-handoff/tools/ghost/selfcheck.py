#!/usr/bin/env python3
"""Self-consistency check of the range machinery: players that really follow the generative policy (hole cards drawn
at random, actions sampled with ghost.sample_action from fixed frequencies) must be recovered by the Bayes update.
Prints mean log-prob gain over uniform per street.  .venv/bin/python tools/ghost/selfcheck.py"""
import json, math, os, random, sys
import numpy as np
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from s9 import ghost as G

def run(n=1500, beta=0.2, tau=0.1, seed=3):
    p = G.Params(beta=beta, tau=tau)
    rnd = random.Random(seed)
    F = {0: ("fcr", (0.60, 0.25, 0.15)), 1: ("cb", (0.55, 0.45)), 2: ("cb", (0.6, 0.4)), 3: ("cb", (0.65, 0.35))}
    gains = {s: [] for s in range(4)}
    for _ in range(n):
        d = rnd.sample(range(52), 7)
        hole = [G.CARDS[c] for c in d[:2]]
        board = [G.CARDS[c] for c in d[2:]]
        r = G.Range(params=p)
        for st in range(4):
            b = board[:st + 2] if st else []
            kind, f = F[st]
            r.add_known(b)
            a = G.sample_action(hole, b, f, kind, rnd, range_=r, params=p, floor=0.0, street=st)
            r.update(a, f, kind, board=b, street=st)
            lp = r.logprob(hole[0], hole[1], b)
            gains[st].append(lp + math.log(math.comb(52 - len(b), 2)))
    return {G and ["preflop", "flop", "turn", "river"][s]: (float(np.mean(v)), float(np.std(v) / math.sqrt(len(v)))) for s, v in gains.items()}

if __name__ == "__main__":
    out = {}
    for beta, tau in [(0.0, 0.05), (0.2, 0.1), (0.3, 0.3)]:
        out["beta=%g tau=%g" % (beta, tau)] = run(beta=beta, tau=tau)
    json.dump(out, open(os.path.join(S2, "results", "ghost", "selfcheck.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))
