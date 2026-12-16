"""Signed error (estimate - true equity) in five bands of estimated equity, at the priced decisions of the original paths (raw3/). E1/E4/E5 fitted on the other family."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_jobs3 as MJ3, rules2, rules3, est
EDG = (.2, .4, .6, .8)
def b(x):
    for i, e in enumerate(EDG):
        if x < e: return i
    return 4
def rows(which):
    for m in MJ3.ms:
        f = m["tag"]["family"]
        for h in m["hands"]:
            for d in h["dec"]:
                if rules3.in_scope(d, which): yield f, d
out = []
def P(s): out.append(s); print(s)
def show(title, pairs):
    P("\n%s (n=%d)" % (title, len(pairs)))
    P("| est band | n | mean est | mean true | signed err (est-true) |"); P("|---|---|---|---|---|")
    for i, nm in enumerate(("<.2", ".2-.4", ".4-.6", ".6-.8", ">=.8")):
        s = [(e, t) for e, t in pairs if b(e) == i]
        if s: P("| %s | %d | %.3f | %.3f | %+.3f |" % (nm, len(s), sum(e for e, t in s) / len(s), sum(t for e, t in s) / len(s), sum(e - t for e, t in s) / len(s)))
    if pairs: P("overall signed %+.3f" % (sum(e - t for e, t in pairs) / len(pairs)))
for which in ("a", "b", "d"):
    R = list(rows(which))
    show("(%s) bot" % which, [(rules2.bot_eq(d), d["p_true"]) for f, d in R if rules2.bot_eq(d) is not None])
    show("(%s) E1" % which, [(est.e1_lookup(MJ3.arr[f], d["e1key"]), d["p_true"]) for f, d in R if d.get("e1key")])
    show("(%s) E5 (only first-bet-faced spots)" % which, [(float(MJ3.arr5[f][tuple(d["e5"])]), d["p_true"]) for f, d in R if d.get("e5")])
    show("(%s) E1 on the E5 subset" % which, [(est.e1_lookup(MJ3.arr[f], d["e1key"]), d["p_true"]) for f, d in R if d.get("e5") and d.get("e1key")])
R = list(rows("c"))
show("(c) bot", [(rules2.bot_eq(d), d["p_true"]) for f, d in R if rules2.bot_eq(d) is not None])
show("(c) E4", [(v, d["p_true"]) for f, d in R for v in [rules2.estimate(d, "E4", MJ3.arr[f], MJ3.RT[MJ3.OTHER[f]])] if v is not None])
open(MJ3.BUST / "bands.md", "w").write("\n".join(out))
