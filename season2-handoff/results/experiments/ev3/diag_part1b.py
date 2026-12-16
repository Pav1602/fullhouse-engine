"""Part 1 diagnosis, second cut: of the steal firings, how many are in cells where V_cont > 0 (Q irrelevant) vs Q-dependent; Q and break-even Q* for the latter; hands 301-400 vs 1-100.
.venv/bin/python results/experiments/ev3/diag_part1b.py [run_id]"""
import sys, statistics
sys.path.insert(0, "results/experiments/ev3"); sys.path.insert(0, ".")
from lib3 import *
from s9.ev_steal_tables import STEAL_TABLE
name = sys.argv[1] if len(sys.argv) > 1 else "diag_ev2g"
recs = load(name)
for tab in sorted({r["spec"]["tag"]["table"] for r in recs}):
    T = {tab}
    for lo, hi in ((0, 100), (300, 400)):
        fl = [p for r, p in rows(recs, "steal", T) if p["fired"] and lo <= p["hand_num"] < hi]
        pos = [p for p in fl if STEAL_TABLE[(p["group"], p["rank"])][2] > 0]
        dep = [p for p in fl if STEAL_TABLE[(p["group"], p["rank"])][2] <= 0]
        be = [(-STEAL_TABLE[(p["group"], p["rank"])][2] / (150 - STEAL_TABLE[(p["group"], p["rank"])][2]), p["q_milli"] / 1000) for p in dep]
        allf = lambda L: statistics.fmean(bool(p["all_fold"]) for p in L if p.get("resp")) if L else float("nan")
        # all first_in decisions where Q was computed: Q and rule; opportunities
        opp = [p for r, p in rows(recs, "steal", T) if p["opp"] and lo <= p["hand_num"] < hi]
        print("%s %d-%d: firings %d; in V_cont>0 cells %d (all-fold %.3f); Q-dependent %d (all-fold %.3f, mean Q %.3f, mean break-even Q* %.3f); opportunities %d, fired share %.2f; mean #behind at firing %.2f" % (
            tab, lo + 1, hi, len(fl), len(pos), allf(pos), len(dep), allf(dep), statistics.fmean(q for _, q in be) if be else float("nan"),
            statistics.fmean(b for b, _ in be) if be else float("nan"), len(opp), len(fl) / len(opp) if opp else float("nan"), statistics.fmean(len(p["behind"]) for p in fl) if fl else float("nan")))
        for rk in (1, 2, 3):
            f = [p for p in fl if p["rank"] == rk]
            print("    rank %d: %d firings, %d in V_cont>0 cells, mean net %.0f" % (rk, len(f), sum(STEAL_TABLE[(p["group"], p["rank"])][2] > 0 for p in f), statistics.fmean(p["net"] for p in f) if f else float("nan")))
