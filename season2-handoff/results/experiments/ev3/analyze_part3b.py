import sys, statistics, collections
sys.path.insert(0, "/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/results/experiments/ev3")
from lib3 import *
T = {"develop_mirror_sticky_reraiser"}
A, B = load("p3b_new"), load("p3b_ev2g")
assert check(A) + check(B) == 0
d = paired(A, B, T)
print("difference new - ev2g: %s   level ev2g %s -> new %s  bust %.3f -> %.3f" % (ci(d), f1(level(B, T)[0]), f1(level(A, T)[0]), bust(B, T), bust(A, T)))
print("bar: difference >= -3: %s" % ("PASS" if d[0] >= -3 else "FAIL"))
bands = [band_rate(A, "rr4", lo, hi, T) for lo, hi in BAND]
print("rung three firings per 100 hero hands by band:", " | ".join("%.2f (%d/%d)" % b for b in bands))
print("bar: 301-400 under a fifth of 1-100: %.2f vs %.2f -> %s" % (bands[3][0], bands[0][0] / 5, "PASS" if bands[3][0] < bands[0][0] / 5 else "FAIL"))
fired = [(r, p) for r, p in rows(A, "rr4", T) if p.get("fired")]
print("firings", len(fired), "net per firing (hand net) %.1f   relative to folding (net + bet) %.1f" % (statistics.fmean(p["net"] for _, p in fired), statistics.fmean(p["net"] + p["bet"] for _, p in fired)))
xr = [p["x_resp"] for _, p in fired if p.get("x_resp")]
print("opponent first answer when fired:", {a: round(xr.count(a) / len(xr), 3) for a in set(xr)}, len(xr))
per = collections.Counter()
lastband = collections.Counter()
for r, p in fired:
    per[(r["spec"]["match_id"], p["x"])] += 1
vals = sorted(per.values())
print("firings absorbed per (match, opponent) that was ever fired at: n pairs %d, median %.1f, mean %.1f, worst %d, p90 %d" % (len(vals), statistics.median(vals), statistics.fmean(vals), vals[-1], vals[int(0.9 * len(vals))]))
# per match-opponent: pairs of 5 opponents x 120 matches
pairs = 5 * len(A)
print("pairs with no firing:", pairs - len(vals), "of", pairs)
# firing rows after the 100th hand per pair: "stopped" = no firing in last 100 hands of the match for that pair
late = collections.Counter(per.keys())
stop = sum(1 for k in per if not any(p["hand_num"] >= 300 for r, p in fired if (r["spec"]["match_id"], p["x"]) == k)) if len(per) < 4000 else None
print("pairs with no firing in hands 301-400:", stop, "of", len(per))
# habit check (seeds 41-44)
S = lambda recs: [r for r in recs if r["spec"]["tag"]["seed"] <= 44]
Bs, As = S(B), S(A)
print("habit check matches: ev2g arm", len(Bs), "new arm", len(As))
resp = [x for r, p in rows(Bs, "steal", T) for x in (p.get("resp") or []) if x[1] is not None]
rr = [a for b, a in resp]
print("sticky answers to the hero's first-in raise (ev2g hero): n %d, raise %.3f call %.3f fold %.3f" % (len(rr), *(rr.count(k) / len(rr) for k in ("raise", "call", "fold"))))
xa = [p["x_resp"] for r, p in rows(As, "rr4", T) if p["our"] not in ("fold", "call", "check") and p.get("x_resp")]
print("sticky first answer to the hero's re-raise-back (new hero): n %d, fold %.3f call %.3f raise %.3f" % (len(xa), *(xa.count(k) / len(xa) for k in ("fold", "call", "raise"))))
