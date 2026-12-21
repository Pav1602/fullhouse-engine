"""Build s9/ev_tables13.py (ev_reraise version 1.3 = finding 1 of docs/season2/notes/ev-formula-audit.md). From season2-handoff/:
    .venv/bin/python results/experiments/ev2/make_tables13.py

Fit rows: exactly the rows of v1.1 / v1.2 (results/experiments/ev11/make_tables.py): stored probe P1 (house: the five develop tables, attempts_P1.csv) and R1
(the five reference bots, attempts_R1.csv), the minimum re-raise of every lone open; opener started with >= 6 BB and could answer. The seeds of those runs are printed
and written to tables13_diag.json; none is a test seed of the corrections (701-720). V_call and the base-FOLD frequencies: results/experiments/ev11/rec_{dev,ref} as before.

What changes (the three parts of finding 1), all values in whole-hand net chips, BB = 100, b = the blind the hero has posted (0, 50 or 100):
  V_fold = L[pos] * W,  W = pot - hero's bet.  L[pos] = (mean hero net when the opener folded) / (mean W on those rows), HOUSE rows, by hero position.
           (v1.1/v1.2 divided the house mean by a 50/50 house-reference mean of W; reference bots open to 5.8 BB against 2.6.)  L = 1 in the big blind (nobody is left to act).
  V_cont = -b + K[group, pos] * cost,  cost = re-raise-to - hero's bet.  K = (mean hero net when the opener continued + b) / (mean cost on those rows), computed PER POPULATION
           and then averaged 0.5 / 0.5 (v1.1/v1.2 averaged chips of two populations whose cost differs threefold and scaled through zero with the blind inside).
           House: the cell (group, position) when it has >= 10 continue rows, else the position; reference: the position (as v1.2 pooled it).
  threshold for a base FOLD = -b (the fold loses the blind already posted; v1.1/v1.2 compared with 0). A base CALL is compared with V_call as before (V_call is copied from s9/ev_tables12.py).
M_PRIOR13 keeps its definition: the frequency-weighted mean break-even of the base-FOLD cells, now from these values; a cell's break-even is the mean of the two populations' break-evens,
each at that population's mean W and cost (house: the cell, reference: the position):  be = -K*cost / (L*W + b - K*cost).
Writes s9/ev_tables13.py and results/experiments/ev2/tables13_diag.json. Does not touch s9/ev_tables.py or s9/ev_tables12.py."""
import csv, json, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
sys.path.insert(0, str(S2 / "results/experiments/ev11"))
import make_tables as MT                      # noqa: E402  (guarded main: importing it writes nothing)
from common import POS, BLIND, GUARD_BB       # noqa: E402
from s9.ev_tables12 import EV_TABLE12         # noqa: E402

MIN_CELL = 10
PR = S2 / "results/experiments/probe_reraise"
mean = lambda v: sum(v) / len(v) if v else None


def rows(fn):
    """position / (group, position) -> lists; fold rows: net, W; continue rows: net, cost; every row: W, cost. Also the seeds seen."""
    acc = defaultdict(lambda: defaultdict(list))
    seeds = set()
    for r in csv.DictReader(open(PR / fn)):
        if r["opener_response"] == "none" or float(r["opener_stack_bb"]) < GUARD_BB:
            continue
        seeds.add(int(r["seed"]))
        p, g, b, ot = r["hero_pos"], int(r["group"]), BLIND.get(r["hero_pos"], 0), float(r["open_to"])
        pot = (100 + ot) if r["opener_pos"] == "small_blind" else (150 + ot)      # the small blind's raise-to holds its 50
        W = pot - b
        rt = r["reraise_to"]
        cost = (float(rt) if rt != "all_in" else float(r["hero_stack_bb"]) * 100) - b
        net = float(r["hero_net_chips"])
        for k in (p, (g, p)):
            a = acc[k]
            a["W"].append(W); a["cost"].append(cost)
            if r["opener_response"] == "fold":
                a["f_net"].append(net); a["f_W"].append(W)
            else:
                a["c_net"].append(net); a["c_cost"].append(cost)
    return acc, sorted(seeds)


def main():
    H, hs = rows("attempts_P1.csv")
    R, rs = rows("attempts_R1.csv")
    assert not (set(hs) | set(rs)) & set(range(701, 721))
    L = {p: mean(H[p]["f_net"]) / mean(H[p]["f_W"]) for p in POS}
    kap = lambda a, b: (mean(a["c_net"]) + b) / mean(a["c_cost"])
    K, be, diag = {}, {}, {}
    for g in range(1, 11):
        for p in POS:
            b = BLIND.get(p, 0)
            hc = H[(g, p)]
            cell = len(hc["c_net"]) >= MIN_CELL
            kh = kap(hc if cell else H[p], b)
            kr = kap(R[p], b)
            k = 0.5 * kh + 0.5 * kr
            K[(g, p)] = k
            wh, ch = (mean(hc["W"]), mean(hc["cost"])) if hc["W"] else (mean(H[p]["W"]), mean(H[p]["cost"]))
            wr, cr = mean(R[p]["W"]), mean(R[p]["cost"])
            f = lambda w, c: 0.0 if k >= 0 else min(1.0, -k * c / (L[p] * w + b - k * c))
            be[(g, p)] = 0.5 * f(wh, ch) + 0.5 * f(wr, cr)
            diag["%d|%s" % (g, p)] = {"k_house": kh, "house_cell": cell, "n_house_cont": len(hc["c_net"]), "k_ref": kr, "K": k, "be_house_sizes": f(wh, ch), "be_ref_sizes": f(wr, cr)}
    ch, _ = MT.call_cells(MT.OUT / "rec_dev" / "matches.jsonl.gz")
    cr, _ = MT.call_cells(MT.OUT / "rec_ref" / "matches.jsonl.gz")
    fw = {k: (0.5 * len(ch[k]["fold"]) / sum(len(c["fold"]) for c in ch.values()) if k in ch else 0.0) +
             (0.5 * len(cr[k]["fold"]) / sum(len(c["fold"]) for c in cr.values()) if k in cr else 0.0) for k in K}
    m = sum(fw[k] * be[k] for k in K) / sum(fw.values())
    # self-check on the source rows: by position, the formula against the measured means (house)
    check = {}
    for p in POS:
        b = BLIND.get(p, 0)
        a = H[p]
        num = sum(0.5 * (kap(H[(g, p)] if len(H[(g, p)]["c_net"]) >= MIN_CELL else H[p], b)) * sum(H[(g, p)]["c_cost"]) for g in range(1, 11))
        check[p] = {"L": L[p], "n_fold": len(a["f_net"]), "n_cont": len(a["c_net"]), "V_fold_formula": L[p] * mean(a["f_W"]), "V_fold_measured": mean(a["f_net"]),
                    "house_k": kap(a, b), "ref_k": kap(R[p], b), "V_cont_house_k_alone": -b + kap(a, b) * mean(a["c_cost"]), "V_cont_measured_house": mean(a["c_net"]),
                    "mean_W_house": mean(a["W"]), "mean_cost_house": mean(a["cost"]), "mean_W_ref": mean(R[p]["W"]), "mean_cost_ref": mean(R[p]["cost"])}
        assert abs(check[p]["V_fold_formula"] - check[p]["V_fold_measured"]) < 1e-6 and abs(check[p]["V_cont_house_k_alone"] - check[p]["V_cont_measured_house"]) < 1e-6
    lines = ['"""Values for ev_reraise version 1.3 (flag values v13, v13p). GENERATED by results/experiments/ev2/make_tables13.py; see that file for the definitions.',
             'V_fold = EV13_L[position] * W;  V_cont = -blind + EV13_K[(group, position)] * cost;  base FOLD threshold = -blind;  V_call = EV13_VCALL (as version 1.2). Chips, BB = 100."""',
             "EV13_L = {"]
    lines += ["    %r: %.4f," % (p, L[p]) for p in sorted(L)]
    lines += ["}", "EV13_K = {"]
    lines += ["    %r: %.4f," % (k, K[k]) for k in sorted(K)]
    lines += ["}", "EV13_VCALL = {"]
    lines += ["    %r: %r," % (k, EV_TABLE12[k][5]) for k in sorted(K)]
    lines += ["}", "M_PRIOR13 = %.4f          # frequency-weighted mean break-even of the base-FOLD cells, same definition as v1.1 and v1.2, from these values" % m]
    (S2 / "s9" / "ev_tables13.py").write_text("\n".join(lines) + "\n")
    out = {"fit_rows": {"house_P1": sum(len(H[p]["W"]) for p in POS), "reference_R1": sum(len(R[p]["W"]) for p in POS)}, "fit_seeds": {"house_P1": [hs[0], hs[-1], len(hs)], "reference_R1": [rs[0], rs[-1], len(rs)]},
           "M_PRIOR13": m, "by_position": check, "break_even_by_cell": {"%d|%s" % k: round(v, 4) for k, v in sorted(be.items())}, "cells": diag}
    (Path(__file__).parent / "tables13_diag.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k not in ("cells", "break_even_by_cell")}, indent=1))
    for p in POS:
        print(p, "break-even by group:", [round(be[(g, p)], 3) for g in range(1, 11)])


main()
