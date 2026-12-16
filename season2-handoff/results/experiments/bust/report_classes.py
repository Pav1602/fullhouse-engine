"""Class tables from fatal.jsonl / matches.jsonl.  Usage: report_classes.py  -> prints markdown, writes classes.md"""
import json, sys, math, collections, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
rows = [json.loads(l) for l in open(BUST / "fatal.jsonl")]; ms = [json.loads(l) for l in open(BUST / "matches.jsonl")]
N = len(ms); out = []
def P(s=""): out.append(s); print(s)
def mean(x): x = [v for v in x if v is not None]; return sum(x) / len(x) if x else float("nan")
def fmt(v, d=2): return "-" if v is None or (isinstance(v, float) and math.isnan(v)) else ("%.*f" % (d, v))
nb = sum(m["bust"] for m in ms)
P("Matches %d (ghost %d, house %d); hero busts %d (%.1f%%); fatal hands %d (busts %d); no crossing decision %d" % (N, sum(m["family"] == "ghost" for m in ms), sum(m["family"] == "house" for m in ms), nb, 100 * nb / N, len(rows), sum(r["bust"] for r in rows), sum(r["cls"] == "no_decision" for r in rows)))
def table(key, title):
    g = collections.defaultdict(list)
    for r in rows: g[key(r)].append(r)
    P("\n**%s**\n" % title)
    P("| class | fatal /100 matches | busts /100 matches | share of busts | mean S0 BB | mean true eq | mean bot eq (n) | mean eq needed (price) | share eq<needed |")
    P("|---|---|---|---|---|---|---|---|---|")
    for k, v in sorted(g.items(), key=lambda kv: -sum(r["bust"] for r in kv[1])):
        b = [r for r in v if r["bust"]]
        be = [r["bot_eq"] for r in v if r.get("bot_eq") is not None]
        pt = [r for r in v if r.get("p_true") is not None]
        P("| %s | %.1f | %.1f | %.0f%% | %.0f | %s | %s (%d) | %s | %s |" % (k, 100 * len(v) / N, 100 * len(b) / N, 100 * len(b) / max(1, nb), mean([r["S0_bb"] for r in v]), fmt(mean([r.get("p_true") for r in v])),
              fmt(mean(be)), len(be), fmt(mean([r.get("need") for r in v])), fmt(mean([1.0 if r["p_true"] < r["need"] else 0.0 for r in pt])) if pt else "-"))
table(lambda r: r["cls"], "By class (crossing decision: street, own bet / call / raise over a bet)")
table(lambda r: (r["typ"] if r["cls"] != "no_decision" else "none") , "By decision type")
table(lambda r: ("short <20BB " if r["S0_bb"] < 20 else "deep >=20BB ") + r["cls"], "Class x stack depth")
table(lambda r: r.get("module", "none")[:60], "By module / base line")
table(lambda r: r["family"] + " " + r["typ"] if r["cls"] != "no_decision" else "none", "Family x type")
open(BUST / "classes.md", "w").write("\n".join(out))
