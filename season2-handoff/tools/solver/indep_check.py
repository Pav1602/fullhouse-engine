"""Independent check of the heads-up model with eval7 (does not use the C evaluator or the equity matrix):
equity of a BB hand vs the SB shove range (mine / published), then the call EV at stack S."""
import sys, itertools, random, numpy as np, eval7
sys.path.insert(0, "tools/solver")
from chart_check import parse, CHART
R = "23456789TJQKA"
def combos(c):
    a, b = divmod(c, 13); out = []
    if a == b: ranks = [(a, a, None)]
    elif a > b: ranks = [(a, b, True)]
    else: ranks = [(b, a, False)]
    hi, lo, su = ranks[0]
    for s1 in "shdc":
        for s2 in "shdc":
            if hi == lo and s1 >= s2: continue
            if hi != lo and ((s1 == s2) != su): continue
            out.append((R[hi] + s1, R[lo] + s2))
    return out
def equity(h, rng_ids, n=300, seed=1):
    rnd = random.Random(seed); hc = [eval7.Card(c) for c in h]; tot = 0.0; cnt = 0
    for c in rng_ids:
        for v in combos(c):
            if set(v) & set(h): continue
            vc = [eval7.Card(x) for x in v]; dead = set(h) | set(v)
            deck = [eval7.Card(r + s) for r in R for s in "shdc" if r + s not in dead]
            for _ in range(n // 20):          # weight each combo equally; boards sampled
                bd = rnd.sample(deck, 5); a = eval7.evaluate(hc + bd); b = eval7.evaluate(vc + bd)
                tot += 1.0 if a > b else 0.5 if a == b else 0.0; cnt += 1
    return tot / cnt
d = np.load("results/experiments/solver/work/hueq_A_hu_strat.npz")
for S in (5, 8):
    mine = [c for c in range(169) if d["x%d" % S][c] > 0.5]; pub = sorted(parse(CHART[S][0]))
    be = (S - 1) / (2.0 * S)        # call iff equity*2S - S > -1  <=>  equity > (S-1)/(2S)
    print("S=%d break-even equity for a BB call %.4f" % (S, be))
    for h, hname in ((("6s", "5s"), "65s"), (("8h", "7d"), "87o"), (("Th", "6d"), "T6o"), (("Jh", "4d"), "J4o"), (("Ah", "2d"), "A2o")):
        print("  %s vs my range %.4f | vs published range %.4f" % (hname, equity(h, mine), equity(h, pub)), flush=True)
