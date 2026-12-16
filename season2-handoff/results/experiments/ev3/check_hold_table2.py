"""Table v2 against direct eval7 simulation: 20 (hand, x) pairs; direct = 40000 draws, our exact combo, an opposing combo drawn from R(x) with card removal (class weight = fraction of the class in R x its combos left), fresh seed.
From season2-handoff/: .venv/bin/python results/experiments/ev3/check_hold_table2.py"""
import sys, random, itertools
sys.path.insert(0, ".")
import eval7
from s9.ev_hold_tables import HOLD_ORDER
from s9.ev_hold_tables2 import HOLD2_GRID, HOLD2_EQ
from s9.ev_hold import _hd_eq
SUITS = "shdc"; RANKS = "AKQJT98765432"
def combos(cls):
    a, b = cls[0], cls[1]
    if len(cls) == 2: return [(a + s1, a + s2) for s1, s2 in itertools.combinations(SUITS, 2)]
    if cls[2] == "s": return [(a + s, b + s) for s in SUITS]
    return [(a + s1, b + s2) for s1 in SUITS for s2 in SUITS if s1 != s2]
FULL = [r + s for r in RANKS for s in SUITS]
def direct(cls, x, N=40000, seed=7):
    rng = random.Random(seed)
    h1 = combos(cls)[1 if len(cls) == 3 and cls[2] == "o" else 0]
    pool = []; need = x * 1326.0
    for c in HOLD_ORDER:
        cs = combos(c); take = min(len(cs), need)
        if take <= 0: break
        need -= take
        pool += [(h, take / len(cs)) for h in cs if h[0] not in h1 and h[1] not in h1]
    cw = list(itertools.accumulate(w for _, w in pool))
    tot = 0.0
    for _ in range(N):
        h2 = rng.choices(pool, cum_weights=cw)[0][0]
        used = set(h1) | set(h2)
        board = [eval7.Card(c) for c in rng.sample([c for c in FULL if c not in used], 5)]
        v1 = eval7.evaluate([eval7.Card(h1[0]), eval7.Card(h1[1])] + board); v2 = eval7.evaluate([eval7.Card(h2[0]), eval7.Card(h2[1])] + board)
        tot += 1.0 if v1 > v2 else (0.5 if v1 == v2 else 0.0)
    return tot / N
PAIRS = [("KK", .02), ("KK", .04), ("QQ", .02), ("QQ", .04), ("AKo", .03), ("AKo", .10), ("AA", .01), ("AA", .005), ("JJ", .03), ("TT", .06), ("AQs", .04), ("AJo", .08),
         ("99", .10), ("KQs", .15), ("77", .03), ("A5s", .06), ("T9s", .10), ("65s", .20), ("72o", .04), ("22", .30)]
bad = 0
for c, x in PAIRS:
    t = _hd_eq(c, x, True); d = direct(c, x)
    ok = abs(t - d) <= 0.01; bad += not ok
    print("%-4s x=%.3f table %.4f direct %.4f diff %+.4f %s" % (c, x, t, d, t - d, "ok" if ok else "OUT"))
print("outside 0.01:", bad)
