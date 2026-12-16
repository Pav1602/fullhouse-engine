import sys, statistics, collections
sys.path.insert(0, "/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/results/experiments/ev3")
from lib3 import *
T = {"develop_mirror_ev3_rr_min_ind_debug"}
ctrl = load("m_base_flags_off")
print("| hero | diff vs base_flags_off [95%] | level | bust |\n|---|---|---|---|")
for h in ("atlas_reraise_debug", "atlas_fourbet_debug", "atlas_squeeze_debug", "atlas_steal_all_debug", "defender_raise", "ev2g_debug", "ev3_rr_min_ind_debug"):
    A = load("m_" + h)
    if A is None:
        print("|", h, "not run |"); continue
    assert check(A) == 0
    d = paired(A, ctrl, T)
    print("| %s | %s | %s | %.3f |" % (h, ci(d), f1(level(A, T)[0]), bust(A, T)))
print("control level", f1(level(ctrl, T)[0]), "bust", bust(ctrl, T))
# the copies' answers: rr4 rows of non-hero bots whose re-raiser x is the hero
print("\ncopies' decisions when their open was re-raised by the hero (rr4 trigger rows, x == hero): n, fold, call, re-raise back; by hero arm")
for h in ("atlas_reraise_debug", "atlas_fourbet_debug", "atlas_squeeze_debug", "atlas_steal_all_debug", "defender_raise", "ev2g_debug", "ev3_rr_min_ind_debug", "base_flags_off"):
    A = load("m_" + h)
    if A is None: continue
    c = collections.Counter()
    for r in A:
        for p in r.get("probe", []):
            if p.get("kind") == "rr4" and p.get("bot") != "hero" and p.get("x") == "hero":
                a = p["our"]; c["fold" if a == "fold" else "call" if a == "call" else "back"] += 1
    n = sum(c.values())
    print("%s: n %d fold %.3f call %.3f back %.3f" % (h, n, *(c[k] / n if n else float("nan") for k in ("fold", "call", "back"))))
