"""Q7: calling-EV of each starting hand vs the field's observed (shown) preflop shoving range, at 100 BB and 30 BB effective;
plus link between a bot's shove frequency and the width of the hands it shows.
Run: .venv/bin/python -m tools.real_analysis.bigpot_q7"""
import csv, os, random, statistics as st
from collections import Counter, defaultdict
from tools.real_analysis.bigpot_common import *
from tools.real_analysis import bigpot_q2

RK = preflop_rank()
RNG = random.Random(9)
NS = 6000
ALLC = [C(x + y) for x in RANKS for y in "shdc"]
STR = {str(c): c for c in ALLC}
ev = [e for e in bigpot_q2.events() if not e["ours"]]


def combos(cl, dead):
    out = []
    if len(cl) == 2:
        for i, s1 in enumerate("shdc"):
            for s2 in "shdc"[i + 1:]:
                out.append((cl[0] + s1, cl[0] + s2))
    elif cl[2] == "s":
        out = [(cl[0] + s, cl[1] + s) for s in "shdc"]
    else:
        out = [(cl[0] + a, cl[1] + b) for a in "shdc" for b in "shdc" if a != b]
    return [c for c in out if c[0] not in dead and c[1] not in dead]


def eq_class_vs(cl, counter, ns=NS):
    hero = class_cards(cl)
    dead = set(hero)
    by = {k: combos(k, dead) for k in counter}
    ks = [k for k in counter if by[k]]
    ws = [counter[k] for k in ks]
    h = [STR[x] for x in hero]
    w = 0.0
    for _ in range(ns):
        k = RNG.choices(ks, ws)[0]
        v = RNG.choice(by[k])
        used = dead | set(v)
        deck = [x for x in ALLC if str(x) not in used]
        bd = RNG.sample(deck, 5)
        hv = eval7.evaluate(h + bd); ov = eval7.evaluate([STR[v[0]], STR[v[1]]] + bd)
        w += 1.0 if hv > ov else (0.5 if hv == ov else 0.0)
    return w / ns


def be(E):   # break-even equity calling a shove of E bb from a seat with no blind posted (1.5 bb dead)
    return E / (2 * E + 1.5)


shovers = [e for e in ev if e["role"] in ("first_shove", "re_shove") and e["tracked"]]
RNG_DEF = {
    "100bb": Counter(e["cls"] for e in shovers if e["shover_stack_bb"] > 40),
    "30bb": Counter(e["cls"] for e in shovers if e["shover_stack_bb"] <= 40),
    "30bb_15to40": Counter(e["cls"] for e in shovers if 15 <= e["shover_stack_bb"] <= 40),
    "all": Counter(e["cls"] for e in shovers),
}
for k, v in RNG_DEF.items():
    n = sum(v.values())
    pcts = sorted(RK[c][1] for c in v.elements())
    print("shown shove range", k, "n =", n, "distinct classes", len(v), "median top-%% %.1f p90 %.1f" % (pcts[n // 2], pcts[int(.9 * n)]), "mean equity vs random %.3f" % st.mean(RK[c][0] for c in v.elements()))
rows = []
cls_all = all_classes()
res = {}
for key in ("100bb", "30bb", "30bb_15to40"):
    res[key] = {cl: eq_class_vs(cl, RNG_DEF[key]) for cl in cls_all}
for cl in cls_all:
    E1, E2 = 100, 30
    row = dict(cls=cl, rank=RK[cl][2], top_pct=round(RK[cl][1], 1), combos=class_combos(cl))
    for key, E in (("100bb", 100), ("30bb", 30), ("30bb_15to40", 30)):
        q = res[key][cl]
        row["eq_" + key] = round(q, 3)
        row["ev_" + key] = round(q * (2 * E + 1.5) - E, 2)
    rows.append(row)
with open(os.path.join(AN, "bigpot_q7_call_ev.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("\nbreak-even equity: 100bb %.4f, 30bb %.4f" % (be(100), be(30)))
for key in ("100bb", "30bb", "30bb_15to40"):
    plus = [r for r in rows if r["ev_" + key] > 0]
    cmb = sum(r["combos"] for r in plus)
    marginal = [r["cls"] for r in rows if abs(r["eq_" + key] - be(100 if key == "100bb" else 30)) < 0.025]
    print("%-12s +EV classes %d = %.1f%% of combos; classes within 2.5 pts of break-even: %d" % (key, len(plus), 100 * cmb / 1326, len(marginal)))
    print("   +EV pairs:", " ".join(r["cls"] for r in rows if len(r["cls"]) == 2 and r["ev_" + key] > 0))
    print("   +EV suited:", " ".join(r["cls"] for r in rows if r["cls"].endswith("s") and r["ev_" + key] > 0))
    print("   +EV offsuit:", " ".join(r["cls"] for r in rows if r["cls"].endswith("o") and r["ev_" + key] > 0))
    # margin hands
    print("   closest to break-even (+): ", [(r["cls"], r["eq_" + key]) for r in sorted(plus, key=lambda r: r["ev_" + key])[:6]])
# top-X% cutoff by ranking: EV by ranking decile
print("\nEV by hand-ranking band (mean over combos), bb")
for lo, hi in ((0, 5), (5, 10), (10, 15), (15, 20), (20, 30), (30, 40)):
    S = [r for r in rows if lo < r["top_pct"] - 0.0001 * 0 <= hi + 1.5]
    S = [r for r in rows if lo <= r["top_pct"] - class_combos(r["cls"]) / 1326 * 100 / 2 < hi]
    if S:
        print("  top %2d-%2d%%: %2d classes  ev100 %+.2f  ev30 %+.2f  (30bb 15-40 only %+.2f)" % (lo, hi, len(S), st.mean(r["ev_100bb"] for r in S), st.mean(r["ev_30bb"] for r in S), st.mean(r["ev_30bb_15to40"] for r in S)))
# bootstrap noise of the +EV set size at 100bb: resample shown shove hands
print("\nbootstrap of the shown range (resample shove events) -> +EV share of combos")
for key, sel in (("100bb", lambda e: e["shover_stack_bb"] > 40), ("30bb", lambda e: e["shover_stack_bb"] <= 40)):
    pool = [e["cls"] for e in shovers if sel(e)]
    E = 100 if key == "100bb" else 30
    vals = []
    for b in range(12):
        c = Counter(RNG.choice(pool) for _ in pool)
        shares = 0
        for cl in cls_all:
            q = eq_class_vs(cl, c, ns=700)
            if q > be(E):
                shares += class_combos(cl)
        vals.append(shares / 1326 * 100)
    vals.sort()
    print("  %s: +EV share median %.1f%% (range of 12 resamples %.1f-%.1f%%), noisy (700 samples per class)" % (key, st.median(vals), vals[0], vals[-1]))

# ------- behaviours: does shove frequency predict how wide the shown range is?
bots = {r["full_id"]: r for r in csv.DictReader(open(os.path.join(AN, "bigpot_q5_bots.csv")))}
print("\nShown first-shove hands by the shover's overall preflop-shove rate (per 100 hands), shover stack >40bb vs <=40bb")
for lab, f in (("<=40bb", lambda e: e["shover_stack_bb"] <= 40), (">40bb", lambda e: e["shover_stack_bb"] > 40)):
    for rl, lo, hi in (("rate<0.3", 0, 0.3), ("0.3-1", 0.3, 1.0), (">=1", 1.0, 99)):
        S = [e for e in shovers if f(e) and e["bot"] in bots and lo <= float(bots[e["bot"]]["pre_shove_per100"]) < hi]
        if S:
            p = sorted(RK[e["cls"]][1] for e in S)
            print("  %-7s %-9s n=%3d median top-%% %.1f p75 %.1f p90 %.1f  share outside top 20%%: %.0f%%" % (lab, rl, len(S), p[len(p) // 2], p[int(.75 * len(p))], p[int(.9 * len(p))], 100 * sum(x > 20 for x in p) / len(p)))
# callers: link between the caller's overall continue-rate vs all-ins and what it shows
print("\nShown calling hands by caller's own continue rate vs all-ins (bots with >=5 faced)")
for rl, lo, hi in (("cont<0.2", 0, 0.2), ("0.2-0.4", 0.2, 0.4), (">=0.4", 0.4, 2)):
    S = []
    for e in ev:
        if e["role"] != "caller" or e["bot"] not in bots:
            continue
        r = bots[e["bot"]]
        if r["cont_rate_all"] == "" or int(r["faced_all"]) < 5:
            continue
        if lo <= float(r["cont_rate_all"]) < hi:
            S.append(e)
    if S:
        p = sorted(RK[e["cls"]][1] for e in S)
        print("  %-9s n=%3d median top-%% %.1f p75 %.1f p90 %.1f  share outside top 20%%: %.0f%%" % (rl, len(S), p[len(p) // 2], p[int(.75 * len(p))], p[int(.9 * len(p))], 100 * sum(x > 20 for x in p) / len(p)))
# preflop shove called: how often is a preflop shove called (per shove) by stack bucket - from all hands (not only showdown)
print("\ncall rate of preflop shoves (all hands): share of first shoves that got >=1 caller, by shover stack")
sh = defaultdict(lambda: [0, 0])
D, META = load()
for d in D:
    if not d["tracked"]:
        continue
    h = d["h"]
    pre = [a for a in h.acts if a.street == 0 and a.action not in ("small_blind", "big_blind")]
    s1 = [a for a in pre if a.all_in_after and a.put > 0 and is_aggr(a)]
    if not s1:
        continue
    a = s1[0]
    called = any(x.idx > a.idx and x.action in ("call", "all_in") and x.put > 0 and x.bot_id != a.bot_id for x in pre)
    bb = a.stack_before / BB
    k = "<15" if bb < 15 else ("15-40" if bb < 40 else ("40-100" if bb <= 100 else ">100"))
    sh[k][0] += 1; sh[k][1] += called
for k in ("<15", "15-40", "40-100", ">100"):
    print("  %-7s shoves %4d called %4d = %.0f%%" % (k, sh[k][0], sh[k][1], 100 * sh[k][1] / max(1, sh[k][0])))
