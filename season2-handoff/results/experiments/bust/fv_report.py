"""Future-value curve tables and break-even equity for calling off a 100 BB stack. Reads fvobs.jsonl. Writes fv_tables.md.
F(h, stack, n) = mean(final score - stack at hand start) over hands where the hero has chips; buckets: hand block of 50, stack <50 / 50-150 / 150-300 / >300 BB, players left 5-6 / 3-4 / 2.
Break-even equity for a heads-up all-in call of a covered 100 BB stack into a 100 BB pot (opponent 100 BB): p* = V(100)/V(200), V(x) = x + F(h, x, n), V(0) = 0; chips-only 0.5.  CI = bootstrap over matches."""
import json, sys, random, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
obs = [json.loads(l) for l in open(BUST / "fvobs.jsonl")]
out = []
def P(s=""): out.append(s); print(s)
bymatch = collections.defaultdict(list)
for o in obs: bymatch[o[6]].append(o)
mids = sorted(bymatch)
def cells(ob, keyf):
    t = collections.defaultdict(lambda: [0.0, 0])
    for o in ob:
        e = t[keyf(o)]; e[0] += o[5]; e[1] += 1
    return {k: (v[0] / v[1], v[1]) for k, v in t.items()}
SB = ["<50", "50-150", "150-300", ">300"]; NB = ["5-6", "3-4", "2"]
def fam_obs(fam): return [o for o in obs if fam == "all" or o[0] == fam]
for fam in ("ghost", "house", "all"):
    ob = fam_obs(fam)
    P("\n### F by hand block x hero stack (BB), %s (chips; n in brackets), players pooled\n" % fam)
    c = cells(ob, lambda o: (HB(o[2]), sbucket(o[3])))
    P("| hands | " + " | ".join(SB) + " |"); P("|---|" + "---|" * 4)
    for hb in range(8):
        P("| %d-%d | " % (hb * 50, hb * 50 + 49) + " | ".join(("%.0f [%d]" % c[(hb, s)] if (hb, s) in c else "-") for s in range(4)) + " |")
    P("\n### F by players left x hero stack, %s\n" % fam)
    c = cells(ob, lambda o: (nbucket(o[4]), sbucket(o[3])))
    P("| players | " + " | ".join(SB) + " |"); P("|---|" + "---|" * 4)
    for nb in range(3):
        P("| %s | " % NB[nb] + " | ".join(("%.0f [%d]" % c[(nb, s)] if (nb, s) in c else "-") for s in range(4)) + " |")
def pstar(ob, hb, nb=None):
    def F(x):
        sel = [o for o in ob if HB(o[2]) == hb and sbucket(o[3]) == sbucket(x) and (nb is None or nbucket(o[4]) == nb)]
        return (sum(o[5] for o in sel) / len(sel)) if len(sel) >= 15 else None
    f1, f2 = F(100 * BB), F(200 * BB)
    if f1 is None or f2 is None: return None
    return (100 * BB + f1) / (200 * BB + f2)
P("\n### Equity needed to call off a covered 100 BB stack (heads-up pot of 200 BB at stake; chips-only 0.500). Hands = start of the block (50 = hands 50-99). CI: bootstrap over matches (300 resamples)\n")
P("| table family | players left | h=50 | h=150 | h=250 | h=350 |"); P("|---|---|---|---|---|---|")
rng = random.Random(5)
for fam in ("ghost", "house", "all"):
    for nb in (None, 0, 1, 2):
        ob = fam_obs(fam); row = []
        for hb in (1, 3, 5, 7):
            pt = pstar(ob, hb, nb)
            if pt is None: row.append("n/a"); continue
            bs = []
            ms = sorted({o[6] for o in ob})
            for _ in range(300):
                sm = [rng.choice(ms) for _ in ms]
                b = [o for m in sm for o in bymatch[m]]
                v = pstar(b, hb, nb)
                if v is not None: bs.append(v)
            bs.sort(); row.append("%.3f [%.3f, %.3f]" % (pt, bs[int(.025 * len(bs))], bs[int(.975 * len(bs)) - 1]) if len(bs) > 50 else "%.3f" % pt)
        P("| %s | %s | %s |" % (fam, "all" if nb is None else NB[nb], " | ".join(row)))
open(BUST / "fv_tables.md", "w").write("\n".join(out))
