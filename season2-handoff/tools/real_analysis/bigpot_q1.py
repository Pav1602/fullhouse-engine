"""Q1: concentration of chips in big / all-in pots; frequency by table size; busts by street.
Run: .venv/bin/python -m tools.real_analysis.bigpot_q1"""
import csv, os, statistics as st, random
from collections import Counter, defaultdict
from tools.real_analysis.bigpot_common import *

D, META = load()
print("hands", len(D), "matches", len(META), "pot!=sum(contrib):", sum(not d["sum_ok"] for d in D))
BIG = 50 * BB


def tot(sel):
    won = sum(v for d in D if sel(d) for v in d["net"].values() if v > 0)
    lost = -sum(v for d in D if sel(d) for v in d["net"].values() if v < 0)
    return won, lost


allw, alll = tot(lambda d: True)
print("all hands: chips won %d lost %d (diff %d)" % (allw, alll, allw - alll))
rows = []
cats = [
    ("contested pot >= 50 BB", lambda d: d["contested"] >= BIG),
    ("contested pot >= 25 BB", lambda d: d["contested"] >= 25 * BB),
    ("any player all-in", lambda d: bool(d["allin"])),
    ("all-in and >=2 players alive at end", lambda d: bool(d["allin"]) and len(d["alive"]) >= 2),
    ("big (>=50BB) OR any all-in", lambda d: d["contested"] >= BIG or bool(d["allin"])),
    ("big AND all-in", lambda d: d["contested"] >= BIG and bool(d["allin"])),
    ("big, no all-in", lambda d: d["contested"] >= BIG and not d["allin"]),
    ("showdown hands (>=2 revealed)", lambda d: d["sd"]),
]
for name, f in cats:
    w, l = tot(f)
    nh = sum(1 for d in D if f(d))
    rows.append([name, nh, round(100 * nh / len(D), 2), w, l, round(100 * w / allw, 1), round(100 * l / alll, 1)])
    print("%-40s hands %6d (%.2f%%) won %9d (%.1f%%) lost %9d (%.1f%%)" % (name, nh, 100 * nh / len(D), w, 100 * w / allw, l, 100 * l / alll))

# bootstrap CI by match for share in big-or-allin pots
bym = defaultdict(list)
for d in D:
    bym[d["mid"]].append(d)
mids = list(bym)
rng = random.Random(1)
def share(sel, ms):
    w = sum(v for m in ms for d in bym[m] if sel(d) for v in d["net"].values() if v > 0)
    t = sum(v for m in ms for d in bym[m] for v in d["net"].values() if v > 0)
    return w / t
for name, f in cats[:5]:
    bs = sorted(share(f, [rng.choice(mids) for _ in mids]) for _ in range(300))
    print("  boot95 %-36s %.3f - %.3f" % (name, bs[7], bs[292]))

# per 100 hands by table size
print("\nper 100 hands by players dealt in")
ts_rows = []
for n in (6, 5, 4, 3, 2):
    S = [d for d in D if d["n"] == n]
    if not S:
        continue
    big = sum(d["contested"] >= BIG for d in S)
    ai = sum(bool(d["allin"]) for d in S)
    aic = sum(bool(d["allin"]) and len(d["alive"]) >= 2 for d in S)
    bigai = sum(d["contested"] >= BIG and bool(d["allin"]) for d in S)
    bo = sum(d["contested"] >= BIG or bool(d["allin"]) for d in S)
    k = len(S)
    ts_rows.append([n, k, round(100 * big / k, 2), round(100 * ai / k, 2), round(100 * aic / k, 2), round(100 * bigai / k, 2), round(100 * bo / k, 2)])
    print(n, "hands", k, "big %.2f allin %.2f allin-contested %.2f big&allin %.2f big|allin %.2f per 100" % tuple(r for r in ts_rows[-1][2:]))

# busts
print("\nbusts")
busts = []
for d in D:
    h = d["h"]
    for b, s0 in d["start"].items():
        if s0 > 0 and h.stack_end.get(b, 1) == 0:
            acts = [a for a in h.acts if a.bot_id == b]
            ai = [a for a in acts if a.all_in_after and a.put > 0]
            if not ai:
                continue
            a = ai[0]
            forced = a.action in ("small_blind", "big_blind")
            kind = "forced" if forced else ("aggr" if is_aggr(a) else "caller")
            busts.append(dict(mid=d["mid"], hn=d["hn"], bot=b, street=a.street, kind=kind, stack_bb=round(a.stack_before / BB, 1), n=d["n"], won_hand=False))
print("busts located", len(busts))
for lab, f in (("all", lambda b: True), ("voluntary", lambda b: b["kind"] != "forced")):
    B = [b for b in busts if f(b)]
    c = Counter(b["street"] for b in B)
    print(lab, len(B), "preflop %d (%.1f%%)  flop %d turn %d river %d  later streets %.1f%%" % (c[0], 100 * c[0] / len(B), c[1], c[2], c[3], 100 * (len(B) - c[0]) / len(B)))
    bsm = []
    mm = defaultdict(list)
    for b in B:
        mm[b["mid"]].append(b)
    ms = list(mm)
    for _ in range(300):
        s = [x for m in [rng.choice(ms) for _ in ms] for x in mm[m]]
        bsm.append(sum(x["street"] == 0 for x in s) / len(s))
    bsm.sort()
    print("   preflop share boot95 %.3f-%.3f" % (bsm[7], bsm[292]))
for n in (6, 5, 4, 3, 2):
    B = [b for b in busts if b["kind"] != "forced" and b["n"] == n]
    if B:
        print("  voluntary busts with %d dealt in: %d, preflop %.0f%%" % (n, len(B), 100 * sum(b["street"] == 0 for b in B) / len(B)))
with open(os.path.join(AN, "bigpot_q1_concentration.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["category", "hands", "pct_hands", "chips_won", "chips_lost", "share_won_pct", "share_lost_pct"]); w.writerows(rows)
with open(os.path.join(AN, "bigpot_q1_by_table_size.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["players", "hands", "big_per100", "allin_per100", "allin_contested_per100", "big_and_allin_per100", "big_or_allin_per100"]); w.writerows(ts_rows)
with open(os.path.join(AN, "bigpot_q1_busts.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(busts[0])); w.writeheader(); w.writerows(busts)
# size distribution of contested pots among showdown hands
cs = sorted(d["contested"] for d in D)
print("contested pot quantiles (BB):", [round(cs[int(len(cs) * q)] / BB, 1) for q in (0.5, 0.75, 0.9, 0.95, 0.99)])
