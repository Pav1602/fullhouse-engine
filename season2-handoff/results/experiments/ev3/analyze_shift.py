import sys; sys.path.insert(0, "/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/results/experiments/ev3")
from lib3 import *
BASE, NEW = sys.argv[1], sys.argv[2]
B, A = load(BASE), load(NEW)
assert check(A) + check(B) == 0
print("| s | new - ev2g [95%] | bar >= -2 | level ev2g -> new | steal/100h 1-100 ev2g->new | 301-400 ev2g->new |\n|---|---|---|---|---|---|")
for s, T in SHIFTS.items():
    d = paired(A, B, T)
    c = []
    for lo, hi in ((0, 100), (300, 400)):
        c += [band_rate(B, "steal", lo, hi, T)[0], band_rate(A, "steal", lo, hi, T)[0]]
    print("| %s | %s | %s | %s -> %s | %.2f -> %.2f | %.2f -> %.2f |" % (s, ci(d), "PASS" if d[0] >= -2 else "FAIL", f1(level(B, T)[0]), f1(level(A, T)[0]), *c))
