"""Check (b): heads-up solution vs the published Nash chart (PokerStrategy 'Nash Ranges for the Push-or-Fold Play',
https://www.pokerstrategy.com/strategy/sit-and-go/1779/, Table 1 no antes, effective stack ES = S big blinds, NPR = SB push, NCR = BB call).
  .venv/bin/python tools/solver/chart_check.py results/experiments/solver/work/hueq_A_hu_strat.npz"""
import re, sys, json
import numpy as np
sys.path.insert(0, "tools/solver")
from hu import class_combos
R = "23456789TJQKA"
CHART = {  # as quoted from the page
 5:  ("22+, Jx+, T2s+, T5o+, 93s+, 96o+, 84s+, 86o+, 74s+, 76o, 64s+, 53s+", "22+, Qx+, J2s+, J3o+, T2s+, T6o+, 94s+, 96o+, 85s+, 87o, 75s+, 65s", 74.1, 68.6),
 8:  ("22+, Kx+, Q2s+, Q3o+, J2s+, J7o+, T4s+, T7o+, 95s+, 97o+, 85s+, 87o, 74s+, 64s+, 53s+", "22+, Kx+, Q2s+, Q6o+, J6s+, J8o+, T7s+, T9o, 98s", 62.6, 48.4),
 10: ("22+, Kx+, Q2s+, Q7o+, J3s+, J8o+, T5s+, T8o+, 95s+, 97o+, 85s+, 87o, 74s+, 64s+, 53s+", "22+, Ax+, K2s+, K6o+, Q6s+, Q8o+, J8s+, J9o+, T9s", 56.6, 38.5),
 12: ("22+, Ax+, K2s+, K3o+, Q2s+, Q8o+, J5s+, J9o+, T6s+, T8o+, 95s+, 98o, 85s+, 87o, 75s+, 64s+, 54s", "22+, Ax+, K4s+, K8o+, Q8s+, Q9o+, J9s+, JTo", 51.4, 33.0),
}
def cid(hi, lo, suited):  # same ids as pfsolve.c: pair/suited hi*13+lo, offsuit lo*13+hi
    return hi * 13 + lo if (hi == lo or suited) else lo * 13 + hi
def parse(txt):
    out = set()
    for tok in [t.strip() for t in txt.split(",")]:
        if re.fullmatch(r"([2-9TJQKA])\1\+", tok):
            for r in range(R.index(tok[0]), 13): out.add(cid(r, r, False))
        elif re.fullmatch(r"[2-9TJQKA]x\+", tok):
            for h in range(R.index(tok[0]), 13):      # "Jx+" = every non-pair hand whose high card is J or better
                for l in range(h):
                    out.add(cid(h, l, True)); out.add(cid(h, l, False))
        else:
            m = re.fullmatch(r"([2-9TJQKA])([2-9TJQKA])([so])(\+?)", tok); assert m, tok
            h, l = R.index(m[1]), R.index(m[2]); su = m[3] == "s"
            for ll in (range(l, h) if m[4] else [l]): out.add(cid(h, ll, su))
    return out
def name(c):
    a, b = divmod(c, 13)
    if a == b: return R[a] + R[a]
    return R[a] + R[b] + "s" if a > b else R[b] + R[a] + "o"
def main(path, tol=0.02):
    d = np.load(path); n = class_combos(); res = {}
    for S, (npr, ncr, pp, cp) in CHART.items():
        for lab, probs, txt, pub in (("shove", d["x%d" % S], npr, pp), ("call", d["y%d" % S], ncr, cp)):
            cs = parse(txt); chart = np.zeros(169); chart[list(cs)] = 1
            share_chart = (chart * n).sum() / 1326 * 100; share_mine = (probs * n).sum() / 1326 * 100
            dis = [(name(c), round(float(probs[c]), 2), int(chart[c])) for c in range(169) if n[c] and abs(probs[c] - chart[c]) > 0.5 - 1e-9 and abs(probs[c] - chart[c]) >= 0.25]
            res[(S, lab)] = dict(mine=round(share_mine, 2), chart_parsed=round(share_chart, 2), chart_published=pub, diff_pp=round(share_mine - pub, 2),
                                 pass_=bool(abs(share_mine - pub) <= tol * 100), disagree=sorted(dis, key=lambda t: t[0]))
            print("S=%2d %5s mine %.2f%% chart %.2f%% (page %.1f%%) diff %+.2fpp %s | disagree: %s" % (S, lab, share_mine, share_chart, pub, share_mine - pub,
                  "PASS" if res[(S, lab)]["pass_"] else "FAIL", " ".join("%s(mine %.2f,chart %d)" % t for t in res[(S, lab)]["disagree"])))
    json.dump({"%d_%s" % k: v for k, v in res.items()}, open(path.replace(".npz", "_chartcheck.json"), "w"), indent=1)
if __name__ == "__main__": main(sys.argv[1])
