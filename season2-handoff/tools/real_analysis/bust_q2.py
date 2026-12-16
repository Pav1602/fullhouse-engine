"""Q2 who collects. Collected = sum of a bot's net chips (payout - contribution) over hands in which ANOTHER player busted
(the bot not busting itself in that hand). Per 100 hands dealt in; share = collected / bot's total net over the same
hands_ok hands. Habits: bot_stats.csv columns plus all-in call rate and large-bet call rate computed here.
Unit for correlations = bot (>=300 hands dealt in within hands_ok hands), 95% bootstrap over bots (B=2000, seed 11).
Run: .venv/bin/python -m tools.real_analysis.bust_q2"""
import csv, os, random
from collections import Counter, defaultdict
from tools.real_analysis.bust_common import *

hands, meta = load()
coll = Counter(); tot = Counter(); nh = Counter(); coll_h = Counter(); names = {}
facing = defaultdict(Counter)
for h in hands:
    mt = meta[h["mid"]]
    for b, n in mt["names"].items():
        names.setdefault(b, n)
    busted = [b for b in h["start"] if h["start"][b] > 0 and h["end"][b] == 0]
    for b in h["start"]:
        nh[b] += 1
        tot[b] += h["net"][b]
        if any(x != b for x in busted) and b not in busted:
            coll[b] += h["net"][b]
            coll_h[b] += 1
    for r in h["rows"]:
        b = r["bot"]
        if r["stack"] <= 0 or r["to_call"] <= 0: continue
        if r["face_allin"]:
            facing[b]["ai_n"] += 1; facing[b]["ai_call"] += r["action"] == "call"; facing[b]["ai_cont"] += r["action"] != "fold"
        if r["big_face"]:
            facing[b]["lg_n"] += 1; facing[b]["lg_call"] += r["action"] == "call"; facing[b]["lg_cont"] += r["action"] != "fold"
        facing[b]["all_n"] += 1
        # own shoves
    for r in h["rows"]:
        if r["aggr"] and r["allin"]:
            facing[r["bot"]]["shoves"] += 1
st = {}
for r in csv.DictReader(open(os.path.join(ROOT, "data/real_s1/bot_stats.csv"))):
    st[r["bot_id"]] = r
rows = []
for b in nh:
    if nh[b] < 1: continue
    f = facing[b]
    rows.append(dict(bot=b, name=(st.get(b, {}).get("name") or names.get(b) or ""), ours=is_ours(b), hands=nh[b],
                     collected=coll[b], coll_hands=coll_h[b], coll_per100=100 * coll[b] / nh[b], total=tot[b],
                     coll_bb100=coll[b] / BB * 100 / nh[b],
                     share=(coll[b] / tot[b] if tot[b] > 0 else None),
                     ai_n=f["ai_n"], ai_call_rate=(f["ai_call"] / f["ai_n"] if f["ai_n"] >= 10 else None),
                     lg_n=f["lg_n"], lg_call_rate=(f["lg_call"] / f["lg_n"] if f["lg_n"] >= 20 else None),
                     shoves_per100=100 * f["shoves"] / nh[b],
                     **{k: (float(st[b][k]) if b in st and st[b].get(k) not in (None, "") else None)
                        for k in ("vpip", "pfr", "threebet", "fold_to_3bet", "fold_to_cbet", "cbet", "wtsd", "wsd", "bb100")}))
with open(os.path.join(OUT, "bust_collectors.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
tot_all = sum(r["total"] for r in rows)
print("bots:", len(rows), " hands with a bust by someone else, bots dealt-in:", sum(r["coll_hands"] for r in rows))
print("sum collected over all bots (should be ~ minus the busted bots' losses?) %d ; all hands net sum %d" % (sum(r["collected"] for r in rows), tot_all))
E=[r for r in rows if r["hands"] >= 300]
print("bots with >=300 hands:", len(E))
print("\ntop 12 collectors (>=300 hands), collected chips per 100 hands:")
for r in sorted(E, key=lambda r: -r["coll_per100"])[:12]:
    print("  %-22s hands %5d  coll/100h %+8.0f  total %+8d  share %s  ai_call %s lg_call %s" % (
        r["name"][:22], r["hands"], r["coll_per100"], r["total"], ("%.2f" % r["share"]) if r["share"] is not None else "n/a",
        ("%.2f" % r["ai_call_rate"]) if r["ai_call_rate"] is not None else "n/a", ("%.2f" % r["lg_call_rate"]) if r["lg_call_rate"] is not None else "n/a"))
print("\nours:")
rk = sorted(E, key=lambda r: -r["coll_per100"])
for r in rows:
    if r["ours"]:
        pos = [i for i, x in enumerate(rk, 1) if x["bot"] == r["bot"]]
        print("  %-10s hands %5d  coll chips %+d (%.1f BB/100)  total %+d  share %s  rank %s of %d (by per-100)  matches-level in note" % (
            r["name"], r["hands"], r["collected"], r["coll_bb100"], r["total"], ("%.2f" % r["share"]) if r["share"] is not None else "n/a",
            pos[0] if pos else "n/a", len(E)))
E2 = sorted([r for r in rows if r["hands"] >= 1000], key=lambda r: -r["coll_per100"])
print("\nbots with >=1000 hands: %d" % len(E2))
for r in rows:
    if r["ours"]:
        print("  %s rank by collected/100h among >=1000-hand bots: %d of %d; by share-of-total: see csv" % (r["name"], [x["bot"] for x in E2].index(r["bot"]) + 1, len(E2)))
for i, r in enumerate(E2[:8], 1):
    print("   %d %-20s hands %d coll BB/100 %.1f" % (i, r["name"][:20], r["hands"], r["coll_bb100"]))
# pooled share for positive-total bots
pos = [r for r in E if r["total"] > 0]
print("\nbots with total>0 (>=300h): %d, median share %.2f; pooled sum(coll)/sum(total) = %.2f" % (
    len(pos), sorted(r["share"] for r in pos)[len(pos) // 2], sum(r["collected"] for r in pos) / sum(r["total"] for r in pos)))
# Spearman
def rank(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); rk = [0] * len(v); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
        for k in range(i, j + 1): rk[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return rk
def sp(x, y):
    a, b = rank(x), rank(y); n = len(a); ma, mb = sum(a) / n, sum(b) / n
    c = sum((p - ma) * (q - mb) for p, q in zip(a, b)); d = (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** .5
    return c / d if d else 0.0
print("\nSpearman: collected per 100 hands vs habit (bots >=300 hands), 95%% bootstrap over bots")
rng = random.Random(11); out = []
for k in ("vpip", "pfr", "threebet", "fold_to_3bet", "fold_to_cbet", "cbet", "wtsd", "wsd", "ai_call_rate", "lg_call_rate", "shoves_per100", "bb100"):
    S = [r for r in E if r.get(k) is not None]
    x = [r[k] for r in S]; y = [r["coll_per100"] for r in S]
    rho = sp(x, y); bs = []
    for _ in range(2000):
        idx = [rng.randrange(len(S)) for _ in S]
        bs.append(sp([x[i] for i in idx], [y[i] for i in idx]))
    bs.sort()
    print("  %-14s n=%3d rho %+.2f  CI %+.2f to %+.2f" % (k, len(S), rho, bs[50], bs[1949]))
    out.append((k, len(S), rho, bs[50], bs[1949]))
# after removing results effect: partial vs total (collected share is part of total) -- also vs total per 100
x = [r["total"] / r["hands"] for r in E]; y = [r["coll_per100"] for r in E]
print("  (collected/100 vs total result/hand rho %+.2f: mechanically linked)" % sp(x, y))
# habits vs total result per hand, for contrast
for k in ("ai_call_rate", "lg_call_rate", "vpip"):
    S = [r for r in E if r.get(k) is not None]
    print("  %s vs total/hand rho %+.2f" % (k, sp([r[k] for r in S], [r["total"] / r["hands"] for r in S])))
