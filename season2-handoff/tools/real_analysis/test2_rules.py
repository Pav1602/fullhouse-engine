"""Test 2: which exact arithmetic rule reproduces each bot's raise amounts?
Run: .venv/bin/python -I tools/real_analysis/test2_rules.py   -> data/real_s1/analysis/t2_rules.csv, t2_rule_counts.csv

Observed value per aggressive action (raise or all_in): raise_to (street total).  A rule predicts
P = min(max(v, min_raise_to), have+stack)  (the engine snaps raises up to the minimum and turns anything >= stack
into an all-in), where v is the raw rule value.  Exact match means P == raise_to.
"""
from __future__ import annotations

import csv
import os
import sys
from collections import Counter, defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.real_analysis import data as D  # noqa: E402

MIN_AGG = 30
MULTS = [1.5, 2, 2.2, 2.25, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8, 9, 10, 12, 15, 20]
FRACS = [0.2, 0.25, 0.3, 0.33, 0.4, 0.5, 0.6, 0.65, 0.66, 0.67, 0.7, 0.75, 0.8, 0.9, 1, 1.25, 1.5, 2, 2.5, 3, 4]
ROUNDS = {"floor": lambda x: np.floor(x), "ceil": lambda x: np.ceil(x), "rint": lambda x: np.rint(x),
          "half_up": lambda x: np.floor(x + 0.5)}
QUANT = [5, 10, 25, 50, 100]
CLASSES = ["pre_open", "pre_reraise", "post_bet", "post_raise"]


def klass(a):
    if a["street"] == 0:
        return "pre_open" if a["n_aggr"] == 0 else "pre_reraise"
    return "post_bet" if a["cur"] == 0 else "post_raise"


def rule_values(X):
    """X: dict of numpy arrays. Returns {rule_name: raw values} (float arrays)."""
    cur, pot, tc, mr, li, st, have = X["cur"], X["pot"], X["to_call"], X["mr"], X["li"], X["stack"], X["have"]
    out = {}
    out["all_in"] = np.full_like(cur, 1e12, dtype=float)
    out["min_raise"] = mr.astype(float)
    for m in MULTS:
        out[f"mult_cur:{m}"] = m * cur
        out[f"mult_min_raise_to:{m}"] = m * mr
        out[f"cur+mult_last_raise:{m}"] = cur + m * li
    for f in FRACS:
        for rn, rf in ROUNDS.items():
            out[f"pot_frac_A[cur+{rn}({f}*(pot+to_call))]"] = cur + rf(f * (pot + tc))
            out[f"pot_frac_B[{rn}({f}*pot)]"] = rf(f * pot)
        for q in QUANT:
            out[f"pot_frac_A[cur+{f}*(pot+to_call) q{q}]"] = cur + np.floor(f * (pot + tc) / q + 0.5) * q
            out[f"pot_frac_B[{f}*pot q{q}]"] = np.floor(f * pot / q + 0.5) * q
        for rn in ("floor", "rint"):
            out[f"stack_frac[have+{rn}({f}*stack)]"] = have + ROUNDS[rn](f * st) if f <= 1 else np.full_like(cur, -1.0)
    return out


def family(name):
    return name.split(":")[0].split("[")[0]


PREC = ["fixed_BB", "min_raise", "all_in", "mult_cur", "mult_min_raise_to", "cur+mult_last_raise", "pot_frac_A",
        "pot_frac_B", "stack_frac"]


def prec(name):
    f = family(name)
    return PREC.index(f) if f in PREC else 99


def greedy(M, names_, mask, kmax=3):
    """Greedy cover of the actions in mask by up to kmax rules. Returns [(rule, cumulative explained share)]."""
    idx = np.where(mask)[0]
    n = len(idx)
    sub = M[:, idx]
    covered = np.zeros(n, bool)
    out = []
    for _ in range(kmax):
        gain = (sub & ~covered).sum(axis=1)
        top = gain.max()
        if top == 0:
            break
        cands = np.where(gain == top)[0]
        j = min(cands, key=lambda c: (prec(names_[c]), len(names_[c])))
        covered |= sub[j]
        out.append((names_[j], covered.sum() / n))
    return out


def canon(name, Pvals):
    """Rules that predict one constant over the matched actions are the same thing: a fixed multiple of the BB."""
    u = np.unique(Pvals)
    if len(u) == 1 and family(name) not in ("all_in", "min_raise"):
        return f"fixed_BB:{u[0]/100:g}"
    return name


def main():
    d = D.load()
    names = d["names"]
    bot_hands = D.bot_hand_counts(d["hands"])
    rows = defaultdict(list)
    for h in d["hands"]:
        for a in h["acts"]:
            if a["action"] in ("raise", "all_in") and a["aggr"]:
                rows[a["bot"]].append((klass(a), a["cur"], a["pot"], a["to_call"], a["min_raise_to"], a["last_inc"],
                                       a["stack"], a["have"], a["raise_to"], a["action"] == "all_in"))
    out, rule_counter, fam_counter = [], Counter(), Counter()
    for b, lst in rows.items():
        if len(lst) < MIN_AGG or bot_hands[b] < 300:
            continue
        arr = np.array([x[1:9] for x in lst], dtype=float)
        kl = np.array([x[0] for x in lst])
        X = dict(cur=arr[:, 0], pot=arr[:, 1], to_call=arr[:, 2], mr=arr[:, 3], li=arr[:, 4], stack=arr[:, 5], have=arr[:, 6])
        R = arr[:, 7]
        allin_total = X["have"] + X["stack"]
        n = len(R)
        rv = rule_values(X)
        for cval, _ in Counter(R.tolist()).most_common(8):      # fixed multiple of the big blind (any constant seen)
            rv[f"fixed_BB:{cval/100:g}"] = np.full_like(R, cval)
        rnames = list(rv)
        Pm = np.stack([np.minimum(np.maximum(rv[k], X["mr"]), allin_total) for k in rnames])
        M = Pm == R[None, :]
        allmask = np.ones(n, bool)
        g_all = greedy(M, rnames, allmask) or [("all_in", 0.0)]
        best, share1 = g_all[0]
        j = rnames.index(best)
        matched = Pm[j][M[j]]
        best_c = canon(best, matched)
        triv = max(M[rnames.index("all_in")].sum(), M[rnames.index("min_raise")].sum()) / n
        r = dict(bot_id=b, name="|".join(str(x) for x in names.get(b, {}) if x), hands=bot_hands[b], n_aggressive=n,
                 allin_action_share=round(float(np.mean([x[9] for x in lst])), 3), best_rule=best_c,
                 best_rule_family=family(best_c), best_rule_explained=round(share1, 4), trivial_rule_explained=round(float(triv), 4),
                 explained_ge90=int(share1 >= 0.9),
                 two_rules_explained=round(g_all[1][1], 4) if len(g_all) > 1 else round(share1, 4),
                 three_rules_explained=round(g_all[-1][1], 4))
        comb, ncomb = 0.0, 0
        for c in CLASSES:
            mask = kl == c
            nc = int(mask.sum())
            r[f"{c}_n"] = nc
            if nc < 10:
                r[f"{c}_rule"], r[f"{c}_explained"], r[f"{c}_explained_top2"] = "", "", ""
                continue
            g = greedy(M, rnames, mask)
            if not g:
                r[f"{c}_rule"], r[f"{c}_explained"], r[f"{c}_explained_top2"] = "none", 0.0, 0.0
                comb += 0.0
                ncomb += nc
                continue
            jj = rnames.index(g[0][0])
            mm = M[jj] & mask
            r[f"{c}_rule"] = canon(g[0][0], Pm[jj][mm])
            r[f"{c}_explained"] = round(g[0][1], 3)
            r[f"{c}_explained_top2"] = round(g[1][1] if len(g) > 1 else g[0][1], 3)
            comb += nc * g[0][1]
            ncomb += nc
        r["per_class_combined"] = round(comb / ncomb, 4) if ncomb else ""
        out.append(r)
        if share1 >= 0.9:
            rule_counter[best_c] += 1
            fam_counter[family(best_c)] += 1
    out.sort(key=lambda r: -r["n_aggressive"])
    with open(os.path.join(D.AN, "t2_rules.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    N = len(out)
    print(f"bots with >= {MIN_AGG} raise/all-in actions and >= 300 hands: {N}")
    for t in (0.5, 0.75, 0.9, 0.99):
        print(f"  ONE rule over all raises explains >= {t:.0%}: {sum(1 for r in out if r['best_rule_explained'] >= t)}")
    print(f"  top-2 rules cover >= 90%: {sum(1 for r in out if r['two_rules_explained'] >= 0.9)}; top-3: {sum(1 for r in out if r['three_rules_explained'] >= 0.9)}")
    print("  trivial (all-in/min-raise) >= 90%:", sum(1 for r in out if r['trivial_rule_explained'] >= 0.9))
    print("  one rule per situation class, all classes >= 90% combined:", sum(1 for r in out if r['per_class_combined'] != '' and r['per_class_combined'] >= 0.9))
    cls_rules = Counter()
    for c in CLASSES:
        sub = [r for r in out if r[f"{c}_n"] >= 30]
        ok = [r for r in sub if r[f"{c}_explained"] != "" and r[f"{c}_explained"] >= 0.9]
        ok2 = [r for r in sub if r[f"{c}_explained_top2"] != "" and r[f"{c}_explained_top2"] >= 0.9]
        for r in ok:
            cls_rules[r[f"{c}_rule"]] += 1
        fams = Counter(family(r[f"{c}_rule"]) for r in ok)
        print(f"  class {c}: bots with >=30 actions {len(sub)}; one rule >=90%: {len(ok)} ({100*len(ok)/max(len(sub),1):.0f}%); two rules >=90%: {len(ok2)}; families {dict(fams)}; distinct {len({r[f'{c}_rule'] for r in ok})}")
    print("distinct rules, single-rule bots:", len(rule_counter), dict(fam_counter), rule_counter.most_common(8))
    print("distinct rules across per-class >=90% bots:", len(cls_rules), "families", dict(Counter(family(k) for k in cls_rules.elements())))
    print("top class rules:", cls_rules.most_common(20))
    with open(os.path.join(D.AN, "t2_rule_counts.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["rule", "bots_class_level"])
        w.writerows(cls_rules.most_common())


if __name__ == "__main__":
    main()
