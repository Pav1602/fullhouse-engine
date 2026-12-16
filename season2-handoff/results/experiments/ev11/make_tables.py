"""Build s9/ev_tables.py for ev_reraise v1.1. Run from season2-handoff/:  .venv/bin/python results/experiments/ev11/make_tables.py

V_fold, V_cont: stored probe P1 (house, 40 seeds, attempts_P1.csv) and R1 (reference bots, 20 seeds, attempts_R1.csv), minimum re-raise of every
lone open; opener started with >= 6 BB and could answer (response not 'none'). Cell = (hand group, position). Hero net = whole hand, chips.
V_call: the base's mean net on hands where it CALLS a lone open (same eligibility), from results/experiments/ev11/rec_{dev,ref} (arm A).
Populations (house, reference bots) weigh 0.5 each. A cell with fewer than MIN_CELL attempts in a population uses that population's mean over the
position (all hand groups). V_fold comes from the house population only (reference bots never fold, so there is nothing to measure; a fold
wins the pot, which does not depend on who folded).
M_PRIOR = frequency-weighted mean break-even of the base-FOLD cells (frequencies from the rec runs, 0.5 per population).
"""
import csv, json
from collections import defaultdict
from common import *

MIN_CELL = 10
PR = EXP / "probe_reraise"


def attempts(path):
    cells = defaultdict(lambda: {"fold": [], "cont": [], "win": [], "cost": []})
    for r in csv.DictReader(open(path)):
        if r["opener_response"] == "none" or float(r["opener_stack_bb"]) < GUARD_BB:
            continue
        b = BLIND.get(r["hero_pos"], 0)
        c = cells[(int(r["group"]), r["hero_pos"])]
        c["fold" if r["opener_response"] == "fold" else "cont"].append(float(r["hero_net_chips"]))
        c["win"].append(150 + float(r["open_to"]) - b)
        rt = r["reraise_to"]
        c["cost"].append((float(rt) if rt != "all_in" else float(r["hero_stack_bb"]) * 100) - b)
    return cells


def mean(v):
    return sum(v) / len(v) if v else None


def pooled_by_position(cells, key):
    acc = defaultdict(list)
    for (g, p), c in cells.items():
        acc[p] += c[key]
    return {p: mean(v) for p, v in acc.items()}


def cellvals(cells, key, minn=MIN_CELL):
    """(g,pos) -> (mean, n, used_fallback)"""
    pp = pooled_by_position(cells, key)
    out = {}
    for g in range(1, 11):
        for p in POS:
            v = cells[(g, p)][key] if (g, p) in cells else []
            if len(v) >= minn:
                out[(g, p)] = (mean(v), len(v), False)
            else:
                out[(g, p)] = (pp.get(p), len(v), True)
    return out


def call_cells(path):
    rows, hands = rec_rows(path)
    cells = defaultdict(lambda: {"call": [], "fold": [], "raise": []})
    for t, arm, seed, rot, r in rows:
        if arm == "A" and eligible(r) and r["base"] in ("call", "fold", "raise"):
            cells[(r["group"], r["pos"])][r["base"]].append(r["net"] if r["base"] == "call" else 0.0)
    return cells, hands["A"]


def main():
    hf = attempts(PR / "attempts_P1.csv")
    rf = attempts(PR / "attempts_R1.csv")
    vcont_h, vcont_r = cellvals(hf, "cont"), cellvals(rf, "cont")
    vfold_h = cellvals(hf, "fold")
    win_h, cost_h = cellvals(hf, "win", 1), cellvals(hf, "cost", 1)
    win_r, cost_r = cellvals(rf, "win", MIN_CELL), cellvals(rf, "cost", MIN_CELL)
    ch, hh = call_cells(OUT / "rec_dev" / "matches.jsonl.gz")
    cr, hr = call_cells(OUT / "rec_ref" / "matches.jsonl.gz")
    vcall_h, vcall_r = cellvals(ch, "call"), cellvals(cr, "call")
    table, diag = {}, {}
    fw = {}
    for g in range(1, 11):
        for p in POS:
            k = (g, p)
            vc = 0.5 * vcont_h[k][0] + 0.5 * vcont_r[k][0]
            ww = 0.5 * win_h[k][0] + 0.5 * win_r[k][0]
            cc = 0.5 * cost_h[k][0] + 0.5 * cost_r[k][0]
            hv, rv = vcall_h[k][0], vcall_r[k][0]
            vcl = None if (hv is None and rv is None) else (hv if rv is None else (rv if hv is None else 0.5 * hv + 0.5 * rv))    # a population with no call at that position: the other one alone
            table[k] = (vfold_h[k][1], round(vfold_h[k][0], 3), round(vc, 3), round(ww, 3), round(cc, 3), None if vcl is None else round(vcl, 3))
            diag[k] = {"vcont_house": vcont_h[k], "vcont_ref": vcont_r[k], "vcall_house": vcall_h[k], "vcall_ref": vcall_r[k],
                       "n_call_house": len(ch[k]["call"]) if k in ch else 0, "n_call_ref": len(cr[k]["call"]) if k in cr else 0}
            fw[k] = (0.5 * len(ch[k]["fold"]) / sum(len(c["fold"]) for c in ch.values()) if k in ch else 0.0) + \
                    (0.5 * len(cr[k]["fold"]) / sum(len(c["fold"]) for c in cr.values()) if k in cr else 0.0)

    def be(k):
        _, vf, vc, *_ = table[k]
        return 0.0 if vc >= 0 else min(1.0, -vc / (vf - vc))
    m = sum(fw[k] * be(k) for k in table) / sum(fw.values())
    # differences between populations (weighted by the base's CALL frequency, house)
    def wdiff(a, b, key, wkey):
        num = den = 0.0
        for k in table:
            if diag[k][a][0] is None or diag[k][b][0] is None:
                continue
            w = diag[k][wkey]
            num += w * (diag[k][a][0] - diag[k][b][0])
            den += w
        return num / den if den else None
    wh = {k: len(ch[k]["call"]) if k in ch else 0 for k in table}
    for k in table:
        diag[k]["w"] = wh[k]
    dif = {"vcall_house_minus_ref_mean_chips (weights = house base CALL counts)": wdiff("vcall_house", "vcall_ref", None, "w"),
           "vcont_house_minus_ref_mean_chips (weights = house base CALL counts)": wdiff("vcont_house", "vcont_ref", None, "w"),
           "overall_vcont_house": mean([x for c in hf.values() for x in c["cont"]]), "overall_vcont_ref": mean([x for c in rf.values() for x in c["cont"]]),
           "overall_vfold_house": mean([x for c in hf.values() for x in c["fold"]]), "overall_vfold_ref": mean([x for c in rf.values() for x in c["fold"]]),
           "overall_vcall_house": mean([x for c in ch.values() for x in c["call"]]), "overall_vcall_ref": mean([x for c in cr.values() for x in c["call"]]),
           "n_attempts_house": sum(len(c["fold"]) + len(c["cont"]) for c in hf.values()), "n_attempts_ref": sum(len(c["fold"]) + len(c["cont"]) for c in rf.values()),
           "n_call_house": sum(len(c["call"]) for c in ch.values()), "n_call_ref": sum(len(c["call"]) for c in cr.values()),
           "n_fold_house": sum(len(c["fold"]) for c in ch.values()), "n_fold_ref": sum(len(c["fold"]) for c in cr.values()),
           "ref_cells_fallback_vcont": sum(1 for k in table if vcont_r[k][2]), "ref_cells_fallback_vcall": sum(1 for k in table if vcall_r[k][2]),
           "cells_without_vcall": sum(1 for k in table if table[k][5] is None), "cells_vcall_house_only(ref has no call at that position)": sum(1 for k in table if vcall_r[k][0] is None and vcall_h[k][0] is not None), "M_PRIOR": m}
    lines = ['"""Values for the ev_reraise feature (v1.1). GENERATED by results/experiments/ev11/make_tables.py; see that file for the definitions.',
             '(group, position) -> (n_house_folds, V_fold, V_cont, ref_win, ref_cost, V_call or None); chips, BB = 100."""', "EV_TABLE = {"]
    for k in sorted(table):
        lines.append("    %r: %r," % (k, table[k]))
    lines += ["}", "M_PRIOR = %.4f          # frequency-weighted mean break-even of the base-FOLD cells (computed by make_tables.py)" % m,
              "C_PRIOR = 2.0             # shrinkage weight in answers (fixed by the brief)"]
    (S2 / "s9" / "ev_tables.py").write_text("\n".join(lines) + "\n")
    (OUT / "tables_diag.json").write_text(json.dumps({"%d|%s" % k: v for k, v in diag.items()}, indent=1, default=str))
    (OUT / "tables_summary.json").write_text(json.dumps(dif, indent=1))
    print(json.dumps(dif, indent=1))


if __name__ == "__main__":
    main()
