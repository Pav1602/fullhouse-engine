"""Task 2 and 5: what failure-folds faced, lift vs base rate, cluster bootstrap over bots.
Run: FAIL_CACHE=<dir> .venv/bin/python -I tools/real_analysis/fail_features.py  (needs fail_rows.pkl from fail_signatures.py)
Failure-fold = fold with nothing owed.  Base = all decisions by bots that have >=1 failure-fold (same filter).
Writes results/real_analysis/fail_lifts.csv."""
import os, sys, csv, pickle, random
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from collections import defaultdict, Counter
import numpy as np
from tools.real_analysis.fail_common import OUT

rows = pickle.load(open(os.path.join(os.environ.get("FAIL_CACHE", "/tmp"), "fail_rows.pkl"), "rb"))

FEATS = {
    "street=preflop": lambda r: r["street"] == 0,
    "street=flop": lambda r: r["street"] == 1,
    "street=turn": lambda r: r["street"] == 2,
    "street=river": lambda r: r["street"] == 3,
    "n_live=2": lambda r: r["n_live"] == 2,
    "n_live=3": lambda r: r["n_live"] == 3,
    "n_live>=4": lambda r: r["n_live"] >= 4,
    "any other player all-in": lambda r: r["n_oth_allin"] > 0,
    "lone (all other live players all-in)": lambda r: r["lone"],
    "actor already all-in (0 chips)": lambda r: r["actor_allin"],
    "spr<2": lambda r: r["spr"] < 2,
    "spr 2-10": lambda r: 2 <= r["spr"] < 10,
    "spr>=10": lambda r: r["spr"] >= 10,
    "last bet this street = raise": lambda r: r["last_kind"] == "raise",
    "last bet this street = all_in": lambda r: r["last_kind"] == "all_in",
    "last bet this street = short all-in": lambda r: r["last_kind"] == "short_allin",
    "last bet >= 1x pot": lambda r: r["last_kind"] != "none" and r["last_sz"] >= 1.0,
    "hand<50": lambda r: r["hand"] < 50,
    "hand 50-199": lambda r: 50 <= r["hand"] < 200,
    "hand>=200": lambda r: r["hand"] >= 200,
    "pos=BB": lambda r: r["pos"] == "BB",
    "pos=SB": lambda r: r["pos"] == "SB",
    "pos=BTN": lambda r: r["pos"] == "BTN",
    "pos=CO/HJ/UTG": lambda r: r["pos"] in ("CO", "HJ", "UTG"),
    "5 or fewer seated": lambda r: r["n_seated"] <= 5,
    "3 or fewer seated": lambda r: r["n_seated"] <= 3,
}


def table(sel, base_filter, label, nboot=2000, seed=7):
    fails = [r for r in sel if r["free"] and r["action"] == "fold"]
    bots = sorted({r["bot"] for r in fails})
    bset = set(bots)
    base = [r for r in sel if r["bot"] in bset and base_filter(r)]
    names = list(FEATS)
    def cnt(rs):
        c = np.zeros(len(names)); 
        for r in rs:
            for j, n in enumerate(names):
                if FEATS[n](r): c[j] += 1
        return c
    byb_f, byb_b = defaultdict(list), defaultdict(list)
    for r in fails: byb_f[r["bot"]].append(r)
    for r in base: byb_b[r["bot"]].append(r)
    cf = {b: cnt(byb_f[b]) for b in bots}; cb = {b: cnt(byb_b[b]) for b in bots}
    nf = {b: len(byb_f[b]) for b in bots}; nb = {b: len(byb_b[b]) for b in bots}
    F = sum(cf.values()); B = sum(cb.values()); NF = sum(nf.values()); NB = sum(nb.values())
    pf, pb = F / NF, B / NB
    rng = np.random.default_rng(seed); lifts = []
    for _ in range(nboot):
        pick = rng.integers(0, len(bots), len(bots))
        f = sum(cf[bots[i]] for i in pick); b = sum(cb[bots[i]] for i in pick)
        nf_ = sum(nf[bots[i]] for i in pick); nb_ = sum(nb[bots[i]] for i in pick)
        with np.errstate(divide="ignore", invalid="ignore"):
            lifts.append((f / nf_) / (b / nb_))
    lifts = np.array(lifts)
    # bot-weighted: mean over bots of the per-bot share (each bot one vote)
    wf = np.mean([cf[b] / nf[b] for b in bots], axis=0); wb = np.mean([cb[b] / nb[b] for b in bots], axis=0)
    out = []
    print(f"\n== {label}: failure-folds {NF}, by {len(bots)} bots; base decisions {NB}")
    print(f"{'feature':40s} {'share_fail':>10s} {'share_base':>10s} {'lift':>6s} {'95% CI (bot bootstrap)':>24s} {'bot-wtd lift':>12s}")
    for j, n in enumerate(names):
        lo, hi = np.nanpercentile(lifts[:, j], [2.5, 97.5])
        wl = wf[j] / wb[j] if wb[j] > 0 else float("nan")
        print(f"{n:40s} {pf[j]:10.3f} {pb[j]:10.3f} {pf[j]/pb[j] if pb[j] else float('nan'):6.2f} [{lo:6.2f}, {hi:6.2f}] {wl:12.2f}")
        out.append([label, n, NF, len(bots), round(pf[j], 4), round(pb[j], 4), round(pf[j] / pb[j], 3) if pb[j] else "", round(lo, 3), round(hi, 3), round(wl, 3)])
    return out


res = []
allr = rows
nodead = [r for r in rows if not r["dead"]]
res += table(allr, lambda r: True, "A all failure-folds; base all decisions of those bots")
res += table(nodead, lambda r: True, "B excluding dead-seat spans; base all decisions")
res += table(nodead, lambda r: r["free"], "C excluding dead spans; base = free-check spots only")
with open(os.path.join(OUT, "fail_lifts.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["analysis", "feature", "n_fail", "n_bots", "share_fail", "share_base", "lift", "ci_lo", "ci_hi", "bot_weighted_lift"])
    w.writerows(res)


# ---- Task 5: value of the candidate states --------------------------------------------------------------------
print("\n== VALUE (excluding dead spans)")
HANDS = len({(r["mid"], r["hand"]) for r in rows})
fb = {r["bot"] for r in nodead if r["free"] and r["action"] == "fold"}
fails = [r for r in nodead if r["free"] and r["action"] == "fold" and r["bot"] in fb]
print("hands in sample", HANDS, "failure-folds", len(fails), "-> per 100 hands", round(100 * len(fails) / HANDS, 2))
print("mean chips already invested by folder", round(np.mean([r["invested"] for r in fails])), "mean pot", round(np.mean([r["pot"] for r in fails])),
      "median pot", int(np.median([r["pot"] for r in fails])), "total pot at fold", sum(r["pot"] for r in fails))
def state_stats(name, f):
    allf = [r for r in nodead if r["bot"] in fb and r["free"] and f(r)]
    fl = [r for r in allf if r["action"] == "fold"]
    hands = {(r["mid"], r["hand"]) for r in nodead if f(r) and r["free"]}
    allb = [r for r in nodead if f(r) and r["free"]]
    print(f"{name:34s} free spots(failing bots) {len(allf):6d} folds {len(fl):5d} rate {100*len(fl)/max(1,len(allf)):5.2f}% | share of all failure-folds {100*len(fl)/len(fails):5.1f}% | "
          f"spots by any bot per 100 hands {100*len(allb)/HANDS:5.2f} (hands w/ state {100*len(hands)/HANDS:5.2f}) | mean pot {np.mean([r['pot'] for r in fl]) if fl else 0:7.0f}")
state_stats("all free spots", lambda r: True)
state_stats("lone (others all-in), free", lambda r: r["lone"])
state_stats("any other all-in, free", lambda r: r["n_oth_allin"] > 0)
state_stats("flop, 2 live, free", lambda r: r["street"] == 1 and r["n_live"] == 2)
state_stats("flop, BB, free", lambda r: r["street"] == 1 and r["pos"] == "BB")
state_stats("preflop BB option", lambda r: r["street"] == 0)
state_stats("turn/river, free", lambda r: r["street"] >= 2)
nonlone = [r for r in nodead if r["bot"] in fb and r["free"] and not r["lone"]]
print("failure-fold rate in free spots that are NOT lone:", round(100 * sum(r["action"] == "fold" for r in nonlone) / len(nonlone), 2), "%")
# number of distinct failing bots per state and per-bot concentration
for name, f in (("lone", lambda r: r["lone"]), ("flop", lambda r: r["street"] == 1)):
    c = Counter(r["bot"] for r in fails if f(r))
    print(name, "failure-folds by bot top5", [(k[:8], v) for k, v in c.most_common(5)], "bots", len(c))
