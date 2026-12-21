"""Build s9/ev_steal_tables.py (ev_steal) from the crude steal probe's per-attempt records. Run from season2-handoff/:
    .venv/bin/python results/experiments/ev2/make_steal_tables.py

Input: results/experiments/atlas/attempts_steal_all.csv (raise to 2.5 BB with any hand, folded to the hero in ANY seat but the BB; 20 seeds, 6 rotations,
400 hands; house tables = population "house", the reference-bot table = "reference").
Rows used: base_action == "fold" (the only case the feature acts on; the base's own raises are size changes and say nothing about a base fold),
behind players all started with at least GUARD_BB big blinds (min_behind_bb), and the behind players could answer (kind != no_response).
Cell = (hand group 1..10, rank), rank = number of players still to act = 1 SB, 2 BTN, 3 CO, 4 HJ, 5 UTG (in the records "position" and "behind" are the same
fact: the table has n players, rank counts the ones behind the hero; so "position by number behind" is one axis).
Values are chips relative to folding: net + the blind the hero already posted (SB 50), so V_base for a base fold is exactly 0.
  V_fold = mean net when every player behind folded (kind all_fold);  V_cont = mean net in every other case (called, called by several, re-raised).
Populations (house, reference) weigh 0.5 each. A population cell with fewer than MIN_CELL attempts in a branch uses that population's mean over the
rank (all hand groups, same branch) ["pooled upward"]; if that population has no attempt in the branch at that rank, the other population alone is used.
Writes s9/ev_steal_tables.py and results/experiments/ev2/steal_tables_diag.json.
"""
import csv, json, statistics, sys
from collections import defaultdict
from pathlib import Path

S2 = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
GUARD_BB = 3.0
MIN_CELL = 10
RANK = {"SB": 1, "BTN": 2, "CO": 3, "HJ": 4, "UTG": 5}
POSTED = {1: 50}


def main():
    rows = defaultdict(lambda: defaultdict(lambda: {"fold": [], "cont": []}))     # pop -> (g, rank) -> branch -> nets
    nrows = defaultdict(int)
    for r in csv.DictReader(open(S2 / "results/experiments/atlas/attempts_steal_all.csv")):
        if r["base_action"] != "fold" or r["kind"] == "no_response" or r["position"] not in RANK:
            continue
        if not r["min_behind_bb"] or float(r["min_behind_bb"]) < GUARD_BB:
            continue
        rk = RANK[r["position"]]
        v = float(r["net"]) + POSTED.get(rk, 0)
        rows[r["population"]][(int(r["group"]), rk)]["fold" if r["kind"] == "all_fold" else "cont"].append(v)
        nrows[r["population"]] += 1
    mean = lambda v: sum(v) / len(v) if v else None
    pos_mean = {}
    for pop, cells in rows.items():
        for br in ("fold", "cont"):
            for rk in range(1, 6):
                v = [x for (g, k), c in cells.items() if k == rk for x in c[br]]
                pos_mean[(pop, br, rk)] = (mean(v), len(v))

    def cell(pop, g, rk, br):
        v = rows[pop][(g, rk)][br] if (g, rk) in rows[pop] else []
        if len(v) >= MIN_CELL:
            return mean(v), len(v), False
        return pos_mean[(pop, br, rk)][0], len(v), True

    def both(g, rk, br):
        h, r = cell("house", g, rk, br), cell("reference", g, rk, br)
        if h[0] is None and r[0] is None:
            return None, h, r
        if r[0] is None:
            return h[0], h, r
        if h[0] is None:
            return r[0], h, r
        return 0.5 * h[0] + 0.5 * r[0], h, r

    table, diag = {}, {}
    for rk in range(1, 6):
        for g in range(1, 11):
            vf, hf, rf = both(g, rk, "fold")
            vc, hc, rc = both(g, rk, "cont")
            diag["%d|%d" % (g, rk)] = {"fold_house": hf, "fold_ref": rf, "cont_house": hc, "cont_ref": rc}
            if vf is None or vc is None:
                continue
            n_house = len(rows["house"][(g, rk)]["fold"]) + len(rows["house"][(g, rk)]["cont"]) if (g, rk) in rows["house"] else 0
            table[(g, rk)] = (n_house, round(vf, 2), round(vc, 2))
    # population differences, weighted by house attempts
    def wd(br):
        num = den = 0.0
        for (g, rk), t in table.items():
            h, r = diag["%d|%d" % (g, rk)]["%s_house" % br], diag["%d|%d" % (g, rk)]["%s_ref" % br]
            if h[0] is not None and r[0] is not None:
                num += t[0] * (h[0] - r[0]); den += t[0]
        return num / den if den else None
    summ = {"rows_used": dict(nrows), "cells": len(table), "guard_bb": GUARD_BB, "min_cell": MIN_CELL,
            "v_fold_house_minus_ref_weighted": wd("fold"), "v_cont_house_minus_ref_weighted": wd("cont"),
            "overall_house": {br: mean([x for c in rows["house"].values() for x in c[br]]) for br in ("fold", "cont")},
            "overall_ref": {br: mean([x for c in rows["reference"].values() for x in c[br]]) for br in ("fold", "cont")},
            "pooled_ref_cells_fold": sum(1 for k, d in diag.items() if d["fold_ref"][2]),
            "pooled_ref_cells_cont": sum(1 for k, d in diag.items() if d["cont_ref"][2]),
            "pooled_house_cells_fold": sum(1 for k, d in diag.items() if d["fold_house"][2]),
            "pooled_house_cells_cont": sum(1 for k, d in diag.items() if d["cont_house"][2])}
    be = {k: (None if t[2] >= 0 else min(1.0, -t[2] / (t[1] - t[2]))) for k, t in table.items()}
    summ["break_even_q"] = {"%d|%d" % k: (None if v is None else round(v, 3)) for k, v in sorted(table.items(), key=lambda x: x[0][::-1]) for v in [be[k]]}
    lines = ['"""Values for the ev_steal feature. GENERATED by results/experiments/ev2/make_steal_tables.py; see that file for the definitions.',
             '(hand group, rank = players still to act) -> (n_house_attempts, V_fold, V_cont); chips relative to folding, BB = 100."""', "STEAL_TABLE = {"]
    for k in sorted(table, key=lambda k: (k[1], k[0])):
        lines.append("    %r: %r," % (k, table[k]))
    lines += ["}", "STEAL_V_LIMP = {}          # value of the base's own first-in limp or blind completion by cell: the base never does it in this spot (atlas), nothing measured",
              "STEAL_GUARD_BB = %r         # a player still to act with a smaller starting stack: hold (all-fold share in the records drops below this)" % GUARD_BB]
    (S2 / "s9" / "ev_steal_tables.py").write_text("\n".join(lines) + "\n")
    (OUT / "steal_tables_diag.json").write_text(json.dumps({"summary": summ, "cells": diag}, indent=1, default=str))
    print(json.dumps({k: v for k, v in summ.items() if k != "break_even_q"}, indent=1))
    print("break-even Q by rank (groups 1..10):")
    for rk in range(1, 6):
        print(rk, [summ["break_even_q"].get("%d|%d" % (g, rk)) for g in range(1, 11)])


main()
