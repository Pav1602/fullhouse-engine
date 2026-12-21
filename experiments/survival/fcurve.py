"""Continuation value F(h) from every stored match of the two arms (results/runs/*/matches.jsonl, deduped by match key; 400-hand official-engine
matches, tables = five develop house tables (table idx 0-4) and reference_bots (idx 5, opponents aggressor/mathematician/...)).
F(h) = mean of sum_{t>h} net_t over matches where the hero still has chips after hand h AND the match runs past hand h (len(per_hand_net) > h... see below).
Splits by players alive after hand h. Intervals: 95% bootstrap over (table, seed) clusters.
Output: results/experiments/survival/F.json  (+ prints table).   Usage: fcurve.py"""
import json, glob, collections, sys
import numpy as np
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
HG = [1, 50, 100, 150, 200, 250, 300, 350]
ARM_OF = {"base_flags_off": "base", "ev2": "ev2", "ev2_debug": "ev2"}
recs = {}                     # key -> record
for f in sorted(glob.glob(str(S2 / "results/runs/*/matches.jsonl"))):
    for l in open(f):
        r = json.loads(l)
        if r["status"] != "ok": continue
        sp = r["spec"]; t = sp["tag"]; h = t.get("hero")
        if h not in ARM_OF or sp["hands"] != 400 or sp.get("engine") != "2026" or sp.get("stable_decks") or sp.get("start_stacks"): continue
        opp = sorted(b.split("/")[-1] for b in sp["bots"] if "variants" not in b)
        if any(o.startswith(("defender", "blind_")) for o in opp): continue
        grp = "house" if all(o.startswith("nlhe6-") for o in opp) else ("ref" if "mathematician" in opp else None)
        if grp is None: continue
        cl = (grp, tuple(opp), sp["seed"])
        recs[(ARM_OF[h], r["key"])] = (grp, cl, r["per_hand_net"], h)
print({a: sum(1 for k in recs if k[0] == a) for a in ("base", "ev2")}, file=sys.stderr)

def players_left(r):
    """alive count after each hand h (1-based list index h-1) from every bot's per-hand nets"""
    arr = np.array(list(r.values()))                       # bots x hands
    cum = 10000 + arr.cumsum(axis=1)
    return (cum > 0).sum(axis=0)

rows = collections.defaultdict(list)    # (arm, grp, h) -> list of (cluster, F, players_left)
for (arm, key), (grp, cl, ph, hero) in recs.items():
    me = np.array(ph[hero] if hero in ph else ph[[k for k in ph if k.startswith(hero.split("_")[0])][0]])
    nh = len(me); cum = 10000 + me.cumsum(); pl = players_left(ph)
    tail = np.concatenate([np.cumsum(me[::-1])[::-1], [0]])      # tail[h] = sum of nets from hand h+1 (index h) onward ... tail[i] = sum me[i:]
    for h in HG:
        if h >= nh: continue                                        # match already over before hand h+1: the hero is not "in" at h
        if cum[h - 1] <= 0: continue                                # busted at or before hand h
        rows[(arm, grp, h)].append((cl, float(tail[h]), int(pl[h - 1])))
rng = np.random.default_rng(1)
def boot(vals, cls, B=2000):
    ucl = sorted(set(cls)); idx = {c: i for i, c in enumerate(ucl)}
    s = np.zeros(len(ucl)); n = np.zeros(len(ucl))
    for v, c in zip(vals, cls): s[idx[c]] += v; n[idx[c]] += 1
    m = s.sum() / n.sum()
    bs = []
    for _ in range(B):
        j = rng.integers(0, len(ucl), len(ucl)); bs.append(s[j].sum() / max(n[j].sum(), 1))
    return m, np.percentile(bs, 2.5), np.percentile(bs, 97.5), int(n.sum())
out = {}
for arm in ("base", "ev2"):
    for grp in ("house", "ref"):
        for h in HG:
            R = rows[(arm, grp, h)]
            if not R: continue
            cls = [x[0] for x in R]; v = [x[1] for x in R]
            out["%s|%s|%d|all" % (arm, grp, h)] = boot(v, cls)
            for name, lo, hi in (("6-5", 5, 6), ("4-3", 3, 4), ("2", 2, 2)):
                sub = [x for x in R if lo <= x[2] <= hi]
                if len(sub) >= 5: out["%s|%s|%d|%s" % (arm, grp, h, name)] = boot([x[1] for x in sub], [x[0] for x in sub])
json.dump(out, open(S2 / "results/experiments/survival/F.json", "w"), indent=1)
for g in ("house", "ref"):
    print("\n== %s: F(h) chips [95%% CI] (n hero-alive matches)" % g)
    for arm in ("base", "ev2"):
        print(arm, " | ".join("h%d %.0f [%.0f,%.0f] n%d" % ((h,) + tuple(out.get("%s|%s|%d|all" % (arm, g, h), (float('nan'),) * 3 + (0,)))) for h in HG))
    for sp in ("6-5", "4-3", "2"):
        for arm in ("base", "ev2"):
            print(" ", sp, arm, " | ".join("h%d %s" % (h, ("%.0f n%d" % (out["%s|%s|%d|%s" % (arm, g, h, sp)][0], out["%s|%s|%d|%s" % (arm, g, h, sp)][3])) if "%s|%s|%d|%s" % (arm, g, h, sp) in out else "-") for h in HG))
