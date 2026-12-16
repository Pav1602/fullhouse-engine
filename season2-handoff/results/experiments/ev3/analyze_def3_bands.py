"""ev_def3 firings (version 1): realised win share when called against predicted e, by depth and by observations behind x. Arms given on the command line (default f7_ev7). From season2-handoff/:
 .venv/bin/python results/experiments/ev3/analyze_def3_bands.py [arm ...]"""
import sys, collections, statistics
sys.path.insert(0, "results/experiments/ev3")
from lib3 import *
import eval7
def win(p):
    if not (p.get("x_cards") and p.get("board") and p.get("cards")): return None
    h = [eval7.Card(c) for c in p["cards"]]; v = [eval7.Card(c) for c in p["x_cards"]]; bd = [eval7.Card(c) for c in p["board"]]
    a, b = eval7.evaluate(h + bd), eval7.evaluate(v + bd)
    return 1.0 if a > b else (0.5 if a == b else 0.0)
arms = sys.argv[1:] or ["f7_ev7"]
rows = []
for n in arms:
    R = load(n)
    for r in R:
        for p in r["probe"]:
            if p.get("kind") == "def3" and p["bot"] == "hero" and p["fired"]: rows.append(p)
def depth(p): return (p["hero_stack"] + p["bet"]) / 100.0
def band_d(p): d = depth(p); return "<=40 BB" if d <= 40 else ("40-100 BB" if d <= 100 else ">100 BB")
def band_n(p): n = p["dx"]["def3.fired.n_obs_x"]; return "<6" if n < 6 else ("6-15" if n <= 15 else ">15")
def table(keyf, order, title):
    print("\n%s\n| band | firings | Y folded | called with showdown | realised win share | predicted e (same rows) | gap |\n|---|---|---|---|---|---|---|" % title)
    for b in order:
        rs = [p for p in rows if keyf(p) == b]
        cw = [(win(p), p["dx"]["def3.fired.e_milli"] / 1000.0) for p in rs if (p["case"] in ("A", "C") or (p["case"] == "B" and p.get("x_resp") in ("call", "all_in")))]
        cw = [(w, e) for w, e in cw if w is not None]
        fo = sum(1 for p in rs if p["case"] == "B" and p.get("x_resp") == "fold")
        if cw: w, e = statistics.fmean(x for x, _ in cw), statistics.fmean(y for _, y in cw)
        print("| %s | %d | %d | %d | %s | %s | %s |" % (b, len(rs), fo, len(cw), "%.3f" % w if cw else "-", "%.3f" % e if cw else "-", "%+.3f" % (w - e) if cw else "-"))
print("arms", arms, "firings", len(rows), "cases", dict(collections.Counter(p["case"] for p in rows)))
table(band_d, ["<=40 BB", "40-100 BB", ">100 BB"], "by depth (our total chips at the decision / 100; Y's stack is not in the row, so this is the hero's depth)")
table(band_n, ["<6", "6-15", ">15"], "by observations behind x (answers of Y at the key)")
cw = [(win(p), p["dx"]["def3.fired.e_milli"] / 1000.0) for p in rows if (p["case"] in ("A", "C") or (p["case"] == "B" and p.get("x_resp") in ("call", "all_in")))]
cw = [(w, e) for w, e in cw if w is not None]
import random
gaps = [w - e for w, e in cw]
rr = random.Random(5); bs = sorted(statistics.fmean(gaps[rr.randrange(len(gaps))] for _ in gaps) for _ in range(5000))
print("\npooled: called with showdown %d, realised %.3f, predicted %.3f, gap %+.3f [95%% bootstrap over firings %+.3f, %+.3f]; firings by case %s" % (len(cw), statistics.fmean(w for w, _ in cw), statistics.fmean(e for _, e in cw), statistics.fmean(gaps), bs[125], bs[4875], dict(collections.Counter(p["case"] for p in rows))))
