"""D1: hold firings of ev5b at the five-crude-re-raisers table (h_ev5b_crude, seeds 101-120), by node. From season2-handoff/: .venv/bin/python results/experiments/ev3/analyze_d1.py"""
import sys, statistics, collections
sys.path.insert(0, "/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/results/experiments/ev3")
from lib3 import *
recs = load("h_ev5b_crude")
assert check(recs) == 0
nominal = 400.0 * len(recs)
hand = {}
for r in recs:
    t = r["spec"]["tag"]
    for p in r["probe"]:
        if p.get("kind") == "hand":
            hand[(t["seed"], t["rot"], p["hand_id"])] = p


def node(p, t):
    h = hand.get((t["seed"], t["rot"], p["hand_id"]))
    if h is None:
        return "iii"
    acts = [(b, a) for b, a, _ in h["pf"] if a not in ("small_blind", "big_blind")]
    raises = [i for i, (b, a) in enumerate(acts) if a in ("raise", "all_in")]
    hero_r = [i for i in raises if acts[i][0] == "hero"]
    if not hero_r:
        return "iii"
    first_hero_raise_rank = raises.index(hero_r[0])
    last_before = raises[:raises.index(hero_r[-1])]
    # the decision comes after the opponent raised over our LAST raise
    k = raises.index(hero_r[-1])
    if k == 1 and acts[raises[0]][0] != "hero":
        return "i"        # we re-raised an open and the opener raised again
    if k >= 2:
        return "ii"       # our raise was itself a later raise (a re-raise-back or fourth raise)
    return "iii"


rows = collections.defaultdict(list)
for r in recs:
    t = r["spec"]["tag"]
    for p in r["probe"]:
        if p.get("kind") == "hold" and p["bot"] == "hero" and p.get("fired"):
            rows[node(p, t)].append(p)
print("hold firings of ev5b at the crude re-raisers table: %d (hero hands alive %d)" % (sum(len(v) for v in rows.values()), sum(sum(alive(r)) for r in recs)))
print("| node | firings | mean f used | mean real observations behind f | opp. answer to the shove: fold / call / other | mean e (predicted) | realised win share when called | net per firing | contribution BB/100 |\n|---|---|---|---|---|---|---|---|---|")
for nd, name in (("i", "(i) we re-raised an open, opener raised again"), ("ii", "(ii) our fourth-raise level / re-raise-back, opponent raised again"), ("iii", "(iii) anything else")):
    v = rows.get(nd, [])
    if not v:
        print("| %s | 0 | - | - | - | - | - | - | - |" % name); continue
    f = [p["dx"].get("hold.fired.f_milli", 0) / 1000.0 for p in v]
    n = [p["dx"].get("hold.fired.n_obs", 0) for p in v]
    e = [p["dx"].get("hold.fired.e_milli", 0) / 1000.0 for p in v]
    ans = collections.Counter(p.get("x_resp") for p in v)
    called = [p for p in v if p.get("x_resp") in ("call", "all_in")]
    win = statistics.fmean(1.0 if p["net"] > 0 else 0.0 for p in called) if called else float("nan")
    ec = statistics.fmean(p["dx"].get("hold.fired.e_milli", 0) / 1000.0 for p in called) if called else float("nan")
    rel = [p["net"] + p["bet"] for p in v]
    print("| %s | %d | %.3f | %.1f | %.3f / %.3f / %.3f | %.3f (called only: %.3f) | %.3f (n %d) | %.0f | %.2f |" % (name, len(v), statistics.fmean(f), statistics.fmean(n),
          ans["fold"] / len(v), (ans["call"] + ans["all_in"]) / len(v), (len(v) - ans["fold"] - ans["call"] - ans["all_in"]) / len(v), statistics.fmean(e), ec, win, len(called),
          statistics.fmean(p["net"] for p in v), sum(rel) / nominal))
allf = [p for v in rows.values() for p in v]
print("all firings: contribution %.2f BB/100 (net + bet over firings / nominal hands)" % (sum(p["net"] + p["bet"] for p in allf) / nominal))
# by observations behind f
print("\nby real observations behind f (n_obs):")
for lo, hi in ((0, 1), (1, 5), (5, 20), (20, 10000)):
    v = [p for p in allf if lo <= p["dx"].get("hold.fired.n_obs", 0) < hi]
    if v:
        called = [p for p in v if p.get("x_resp") in ("call", "all_in")]
        print("n_obs in [%d,%d): firings %d, mean f %.3f, opp. folded %.3f, called %d, net per firing %.0f, rel-to-fold %.0f" % (lo, hi, len(v), statistics.fmean(p["dx"]["hold.fired.f_milli"] / 1000.0 for p in v),
              sum(1 for p in v if p.get("x_resp") == "fold") / len(v), len(called), statistics.fmean(p["net"] for p in v), statistics.fmean(p["net"] + p["bet"] for p in v)))
# the opponents' real raise share at this node, from the hero's hold trigger rows (all triggers, fired or not)
trig = [p for r in recs for p in r["probe"] if p.get("kind") == "hold" and p["bot"] == "hero"]
print("triggers %d, base %s, held by rule %d, fired %d" % (len(trig), dict(collections.Counter(p["base"] for p in trig)), sum(1 for p in trig if not p["fired"]), sum(1 for p in trig if p["fired"])))
