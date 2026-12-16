"""D3/D4: ev5a, ev5b, ev5 minus ev3g (seeds 101-120). Run from season2-handoff/: .venv/bin/python results/experiments/ev3/analyze_d34.py"""
import sys
sys.path.insert(0, "results/experiments/ev3")
from lib3 import *
def ci(d): return "%+.1f [%+.1f, %+.1f]" % (d[0], d[1], d[2])
B = load("u_ev3g"); SB = load("us_ev3g"); E5 = load("u_ev5"); SE5 = load("us_ev5")
A = load("d_ev5a"); SA = load("ds_ev5a"); Hh = load("d_ev5b_house")
UN = {"ghosts pooled": UNITS["ghost4"], "house + reference pooled": UNITS["house5ref"], "mirror ev2g": UNITS["mirror_ev2g"], "crude re-raisers": UNITS["crude_reraisers"],
      "defender_call": UNITS["defender_call"], "defender_raise": UNITS["defender_raise"], "sticky re-raiser": {"develop_mirror_sticky_reraiser"}}
print("D3 house + reference pooled, minus ev3g (BB/100, 95% over (table,seed) clusters)")
H = UNITS["house5ref"]
for n, R in (("ev5a", A), ("ev5b", Hh), ("ev5", E5)):
    if R is not None: assert check(R) == 0; print("  %s: %s" % (n, ci(paired(R, B, H))))
print("D4 ev5a minus ev3g on every H3 unit (bar -2)")
if A is not None:
    assert check(A) == 0
    AB = load("ab_ev5a")
    for u, T in UN.items():
        if u == "crude re-raisers":
            print("  %-26s %s (from ab_ev5a, same seeds)" % (u, ci(paired(AB, B, T)))); continue
        print("  %-26s %s" % (u, ci(paired(A, B, T))))
if SA is not None:
    assert check(SA) == 0
    for s, T in SHIFTS.items(): print("  %-26s %s" % ("shifted " + s, ci(paired(SA, SB, T))))
