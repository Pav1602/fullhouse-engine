"""Builds s9/ev_rr4_tables.py (values for rung three) from the two measurement arms, run on the develop house tables (develop_one_neutral/tight/loose/aggressive, develop_mixed: "house")
and the five organiser reference bots ("reference"), seeds 1-16, six rotations, 400 hands, hero = ev_reraise=v12,ev_steal=on build with ev_rr4 = probe:min (re-raises back at EVERY trigger,
any hand, minimum size) or rec (never acts, records the base action and, when the base called, the outcome). From season2-handoff/:
    .venv/bin/python results/experiments/ev3/make_rr4_tables.py        ->  s9/ev_rr4_tables.py  and  results/experiments/ev3/rr4_tables_diag.json
Definitions (all chips, BB = 100, relative to folding at the decision, so the value of folding is 0): outcome = hero's net chips of the hand + its bet this street at the decision.
 cell = hand group (Chen deciles of the 169 classes, 1 = best tenth). Probe rows with base FOLD or CALL only (a base raise is left alone by the rule).
 V_fold = mean outcome when X's first answer is a fold;  V_cont = mean outcome when X's first answer is anything else;  ref_win = mean pot at the decision, ref_cost = mean chips the
 re-raise-back puts in (raise-to minus the bet), over the cell's probe rows.  V_call = mean outcome of the base's own call (rec arm, base CALL rows), same relative-to-folding convention.
 Thin cells: a population cell with fewer than 10 probe rows for a branch (fold / continue) takes that population's mean for the branch over all groups (pooled upward, as v1.2 and the steal tables do);
 a V_call cell with 1 to 9 base-call rows uses the population mean over all groups, and with none (the base never calls there) has no V_call; the two populations are averaged with equal weight, and one population alone when the other has no rows.
C0 = results/experiments/ev3/c0.json (measure_c0.py)."""
import json, statistics, sys
sys.path.insert(0, "results/experiments/ev3")
from lib3 import *
MIN_N = 10


def pop_of(r):
    return "reference" if r["spec"]["tag"]["table"] == "reference_bots" else "house"


def gather(arm, kind_filter):
    recs = load(arm)
    assert recs and check(recs) == 0
    out = []
    for r in recs:
        for p in r.get("probe", []):
            if p.get("kind") == "rr4" and p.get("bot") == "hero" and kind_filter(p):
                out.append((pop_of(r), p))
    return recs, out


def outcome(p):
    return p["net"] + p["bet"]


def cost(p):
    a = p["our"]
    to = p["hero_stack"] + p["bet"] if a == "all_in" else a
    return to - p["bet"]


def cells(rows, val):
    by = {}
    for pop, p in rows:
        by.setdefault((pop, p["group"]), []).append(val(p))
    return by


def main():
    recs, probe = gather("meas_probe_min", lambda p: p["base"] in ("fold", "call") and p["our"] not in ("fold", "call", "check") and p.get("x_resp") is not None)
    recs2, rec = gather("meas_rec", lambda p: p["base"] == "call" and p["our"] == "call")
    diag = {"n_probe_rows": len(probe), "n_rec_call_rows": len(rec)}
    pops = ("house", "reference")
    mean = lambda v: statistics.fmean(v) if v else None
    fold = [(pp, p) for pp, p in probe if p["x_resp"] == "fold"]
    cont = [(pp, p) for pp, p in probe if p["x_resp"] != "fold"]
    diag["fold_share"] = {pp: (sum(1 for q, p in fold if q == pp) / max(1, sum(1 for q, p in probe if q == pp))) for pp in pops}
    diag["n_by_pop"] = {pp: sum(1 for q, p in probe if q == pp) for pp in pops}
    diag["vfold_over_pot"] = mean([outcome(p) / p["pot"] for _, p in fold])
    diag["base_mix"] = {b: sum(1 for _, p in probe if p["base"] == b) for b in ("fold", "call")}
    table = {}
    for g in range(1, 11):
        cell = {}
        for branch, rows_all in (("fold", fold), ("cont", cont)):
            per_pop = {}
            for pp in pops:
                rows = [p for q, p in rows_all if q == pp]
                allm = mean([outcome(p) for p in rows])
                inc = [outcome(p) for p in rows if p["group"] == g]
                per_pop[pp] = (mean(inc) if len(inc) >= MIN_N else allm, len(inc))
            vals = [v for v, _ in per_pop.values() if v is not None]
            cell[branch] = (mean(vals), {pp: per_pop[pp][1] for pp in pops})
        cs = [p for _, p in probe if p["group"] == g]
        n_acted = len(cs)
        rw = mean([p["pot"] for p in cs]) or mean([p["pot"] for _, p in probe])
        rc = mean([cost(p) for p in cs]) or mean([cost(p) for _, p in probe])
        vcall_pp = {}
        for pp in pops:
            rows = [p for q, p in rec if q == pp]
            inc = [outcome(p) for p in rows if p["group"] == g]
            vcall_pp[pp] = mean(inc) if len(inc) >= MIN_N else (mean([outcome(p) for p in rows]) if inc else None)     # no base call in this group at all: no value (the base never calls there, the rule holds)
        vc = [v for v in vcall_pp.values() if v is not None]
        table[g] = (n_acted, round(cell["fold"][0], 3) if cell["fold"][0] is not None else None, round(cell["cont"][0], 3) if cell["cont"][0] is not None else None,
                    round(rw, 3), round(rc, 3), round(mean(vc), 3) if vc else None)
        diag["cell_%d" % g] = {"n_acted": n_acted, "fold_n": cell["fold"][1], "cont_n": cell["cont"][1], "vcall_pp": vcall_pp}
    c0 = json.load(open("results/experiments/ev3/c0.json"))
    C0 = {"min": c0["button_min"], "x22": c0["button_x22"]}
    with open("s9/ev_rr4_tables.py", "w") as f:
        f.write('"""Values for the ev_rr4 feature (rung three). GENERATED by results/experiments/ev3/make_rr4_tables.py (see its docstring for every definition).\n'
                'group (Chen decile, 1 = best) -> (n_probe_rows, V_fold, V_cont, ref_win, ref_cost, V_call or None); chips, BB = 100, relative to folding. C0: share of all hands the base continues with vs a re-raise-back."""\n')
        f.write("RR4_TABLE = {\n" + "".join("    %d: %r,\n" % (g, t) for g, t in sorted(table.items())) + "}\n")
        f.write("C0 = %r\n" % C0)
    json.dump(diag, open("results/experiments/ev3/rr4_tables_diag.json", "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in diag.items() if not k.startswith("cell_")}, indent=1, default=str))
    for g, t in sorted(table.items()):
        print(g, t, diag["cell_%d" % g]["fold_n"], diag["cell_%d" % g]["cont_n"])


main()
