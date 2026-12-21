"""Builds s9/ev_rr4_tables2.py (values of ev_rr4=<size>:<start>:c, findings 5 and 7 of docs/season2/notes/ev-formula-audit.md). From season2-handoff/:
    .venv/bin/python results/experiments/ev3/make_rr4_tables2.py      ->  s9/ev_rr4_tables2.py  and  results/experiments/ev3/rr4_tables2_diag.json
Fit rows: exactly the probe rows of results/experiments/ev3/make_rr4_tables.py (arm meas_probe_min: the hero re-raises back at every trigger, minimum size, on the five develop house tables
and the reference-bot table; base FOLD or CALL rows; seeds printed below, none of them a test seed of the corrections, 701-720). Chips relative to folding (outcome = hand net + the hero's bet
at the decision), as before. V_call is copied from s9/ev_rr4_tables.py.
  RR4C_L       V_fold = L x pot.  L = (sum of outcomes) / (sum of pots) over the rows where X folded, per population, then the mean of the populations that have such rows.
  RR4C_K[g]    V_cont = K x cost when the re-raise-back is not all-in.  K = (sum of outcomes) / (sum of chips added) over the rows where X continued, PER POPULATION, then the mean of the two
               (the old table averaged chips of two populations and divided by a row-weighted cost, 92% house). House: the hand group when it has >= 10 such rows, else all groups;
               reference: all groups (about 20 rows a group).
  RR4C_P0      share of answers to the re-raise-back that are folds, per population, mean of the two: the start of X's fold record in the all-in case below.
  RR4C_EQ[g]   all-in case (the raise is the hero's whole stack, forced or by the 40% rule): what is at risk is the SHORTER stack, and a call ends the betting, so the continue branch is a
               showdown:  V_cont = e x (pot + X's call + cost) - cost,  cost = min(our total, X's total) - our bet,  X's call = min(our total, X's total) - X's raise.
               e = equity of the hand group against the top w of hands, w = r x (1 - p): r = X's measured re-raise frequency (ev_rr4's own estimate), p = X's fold record shrunk to RR4C_P0.
               The table holds e on the grid RR4C_W (linear interpolation between; below the first point the first value). Hands are ordered as the engine's hand groups are (Chen score, ties by
               rank). Monte Carlo with eval7, seed 20261216, N hands per cell printed; dead cards respected.
No probe row measures the all-in case against a shorter stack (the probe arm raises the minimum unless that is its whole stack), which is why e is computed and not measured."""
import gzip, json, random, statistics, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
sys.path.insert(0, str(S2 / "results/experiments/ev3"))
import eval7                                              # noqa: E402
from s9.ev_rr4_tables import RR4_TABLE                    # noqa: E402
from s9.ev_engine import _ev_group_table                  # noqa: E402
from s9.features import _chen                             # noqa: E402
MIN_N = 10
W_GRID = (0.01, 0.02, 0.03, 0.05, 0.08, 0.12, 0.2, 0.35, 0.6, 1.0)
N_MC = 20000
SEED = 20261216
RANKS = "23456789TJQKA"
mean = lambda v: statistics.fmean(v) if v else None


def rows():
    out, seeds = [], set()
    for line in gzip.open(S2 / "results/experiments/ev3/runs/meas_probe_min.jsonl.gz", "rt"):
        r = json.loads(line)
        assert r["status"] == "ok"
        t = r["spec"]["tag"]
        seeds.add(t["seed"])
        pop = "reference" if t["table"] == "reference_bots" else "house"
        for p in r.get("probe", []):
            if p.get("kind") == "rr4" and p.get("bot") == "hero" and p["base"] in ("fold", "call") and p["our"] not in ("fold", "call", "check") and p.get("x_resp") is not None:
                to = p["hero_stack"] + p["bet"] if p["our"] == "all_in" else p["our"]
                out.append((pop, p["group"], p["x_resp"] == "fold", p["net"] + p["bet"], p["pot"], to - p["bet"]))
    return out, sorted(seeds)


def classes():
    """The 169 classes in the engine's order (best first), each with its combos as eval7 card pairs."""
    cls = []
    for r1 in range(13):
        for r2 in range(r1 + 1):
            if r1 == r2:
                cls.append((_chen(r1, r2, False), r1, r2, False))
            else:
                cls.append((_chen(r1, r2, True), r1, r2, True))
                cls.append((_chen(r1, r2, False), r1, r2, False))
    cls.sort(key=lambda c: (-c[0], -c[1], -c[2], not c[3]))
    out = []
    for sc, r1, r2, s in cls:
        cs = []
        for s1 in "cdhs":
            for s2 in "cdhs":
                if r1 == r2 and s1 >= s2:
                    continue
                if r1 != r2 and (s1 == s2) != s:
                    continue
                cs.append((RANKS[r1] + s1, RANKS[r2] + s2))
        out.append(((r1, r2, s), cs))
    return out


def equity_table():
    cl = classes()
    gt = _ev_group_table()
    deck = [r + s for r in RANKS for s in "cdhs"]
    card = {c: eval7.Card(c) for c in deck}
    by_group = {g: [c for key, cs in cl if gt[key] == g for c in cs] for g in range(1, 11)}
    assert sum(len(v) for v in by_group.values()) == 1326
    ranges = {}
    for w in W_GRID:
        acc = []
        for key, cs in cl:
            if acc and len(acc) + len(cs) > w * 1326 + 1e-9:
                break
            acc += cs
        ranges[w] = acc
    rnd = random.Random(SEED)
    eq = {}
    for g in range(1, 11):
        row = []
        for w in W_GRID:
            rg, tot, n = ranges[w], 0.0, 0
            while n < N_MC:
                h = by_group[g][rnd.randrange(len(by_group[g]))]
                v = rg[rnd.randrange(len(rg))]
                if h[0] in v or h[1] in v:
                    continue
                rest = [c for c in deck if c not in h and c not in v]
                b = rnd.sample(rest, 5)
                bc = [card[c] for c in b]
                a = eval7.evaluate([card[h[0]], card[h[1]]] + bc)
                z = eval7.evaluate([card[v[0]], card[v[1]]] + bc)
                tot += 1.0 if a > z else (0.5 if a == z else 0.0)
                n += 1
            row.append(round(tot / n, 4))
        eq[g] = tuple(row)
    return eq, {w: len(ranges[w]) for w in W_GRID}


def main():
    R, seeds = rows()
    assert not set(seeds) & set(range(701, 721))
    pops = ("house", "reference")
    L_pp = {}
    for pp in pops:
        f = [(o, pot) for q, g, fold, o, pot, c in R if q == pp and fold]
        if f:
            L_pp[pp] = sum(o for o, _ in f) / sum(p for _, p in f)
    L = mean(list(L_pp.values()))
    kall = {}
    for pp in pops:
        c = [(o, cost) for q, g, fold, o, pot, cost in R if q == pp and not fold]
        kall[pp] = sum(o for o, _ in c) / sum(x for _, x in c)
    K, diag = {}, {"cells": {}}
    for g in range(1, 11):
        hc = [(o, cost) for q, gg, fold, o, pot, cost in R if q == "house" and gg == g and not fold]
        kh = sum(o for o, _ in hc) / sum(x for _, x in hc) if len(hc) >= MIN_N else kall["house"]
        K[g] = 0.5 * kh + 0.5 * kall["reference"]
        old = RR4_TABLE[g]
        diag["cells"][str(g)] = {"k_house": kh, "n_house_cont": len(hc), "k_ref_all_groups": kall["reference"], "K": K[g], "old_V_cont_per_chip": old[2] / old[4], "old_V_fold_over_pot": old[1] / old[3]}
    p0_pp = {pp: sum(1 for q, g, fold, *_ in R if q == pp and fold) / sum(1 for q, *_ in R if q == pp) for pp in pops}
    P0 = mean(list(p0_pp.values()))
    eq, range_sizes = equity_table()
    with open(S2 / "s9/ev_rr4_tables2.py", "w") as f:
        f.write('"""Values for ev_rr4=<size>:<start>:c. GENERATED by results/experiments/ev3/make_rr4_tables2.py (see its docstring for every definition). Relative to folding.\n'
                'V_fold = RR4C_L x pot;  not all-in: V_cont = RR4C_K[group] x cost;  all-in: V_cont = e x (pot + X\'s call + cost) - cost with e from RR4C_EQ[group] on the grid RR4C_W;  V_call = RR4C_VCALL[group] or None."""\n')
        f.write("RR4C_L = %.4f\n" % L)
        f.write("RR4C_K = {\n" + "".join("    %d: %.4f,\n" % (g, K[g]) for g in sorted(K)) + "}\n")
        f.write("RR4C_VCALL = {\n" + "".join("    %d: %r,\n" % (g, RR4_TABLE[g][5]) for g in sorted(K)) + "}\n")
        f.write("RR4C_P0 = %.4f\n" % P0)
        f.write("RR4C_W = %r\n" % (W_GRID,))
        f.write("RR4C_EQ = {\n" + "".join("    %d: %r,\n" % (g, eq[g]) for g in sorted(eq)) + "}\n")
    diag.update({"fit_seeds": [seeds[0], seeds[-1], len(seeds)], "rows": {pp: sum(1 for q, *_ in R if q == pp) for pp in pops}, "L_by_population": L_pp, "L": L, "k_all_groups": kall,
                 "fold_share_by_population": p0_pp, "P0": P0, "mc_hands_per_cell": N_MC, "mc_seed": SEED, "range_combos": {str(w): n for w, n in range_sizes.items()}})
    json.dump(diag, open(S2 / "results/experiments/ev3/rr4_tables2_diag.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in diag.items() if k != "cells"}, indent=1))
    for g in range(1, 11):
        c = diag["cells"][str(g)]
        print("group %2d  K %.3f (house %.3f, n %d; old table %.3f)   equity on the grid %s" % (g, K[g], c["k_house"], c["n_house_cont"], c["old_V_cont_per_chip"], eq[g]))


main()
