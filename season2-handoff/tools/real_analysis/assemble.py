"""Add the results of tests 2-4 as columns of data/real_s1/analysis/signatures.csv (one row per bot with >= 300 hands).
Run after the test scripts:  .venv/bin/python -I tools/real_analysis/assemble.py"""
import csv
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.real_analysis import data as D  # noqa: E402

AN = D.AN


def rd(name):
    with open(os.path.join(AN, name)) as fh:
        return list(csv.DictReader(fh))


sig = rd("signatures.csv")
t2 = {r["bot_id"]: r for r in rd("t2_rules.csv")}
ref = {r["bot_id"]: r for r in rd("t3_reference_match.csv")}
grp = {r["bot_id"]: r for r in rd("t3_groups.csv") if r["level"] == "90"}
t4 = defaultdict(dict)
for r in rd("t4_curves.csv"):
    t4[r["bot_id"]][(r["cls"], r["axis"])] = r
for r in sig:
    b = r["bot_id"]
    x = t2.get(b)
    r["t2_best_rule"] = x["best_rule"] if x else ""
    r["t2_best_rule_explained"] = x["best_rule_explained"] if x else ""
    r["t2_two_rules_explained"] = x["two_rules_explained"] if x else ""
    r["t2_preflop_open_rule"] = x["pre_open_rule"] if x else ""
    r["t2_preflop_open_explained"] = x["pre_open_explained"] if x else ""
    r["t2_postflop_bet_rule"] = x["post_bet_rule"] if x else ""
    r["t2_postflop_bet_explained"] = x["post_bet_explained"] if x else ""
    y = ref.get(b)
    r["t3_reference_family"] = y["family"] if y else ""
    r["t3_reference_verdict"] = y["verdict"] if y else ""
    g = grp.get(b)
    r["t3_clique_group_level90"] = g["group"] if g else ""
    r["t3_clique_size"] = g["size"] if g else ""
    for cls in ("pre", "post"):
        c = t4[b].get((cls, "pot"))
        r[f"t4_{cls}_pot_adequate"] = c["adequate"] if c else ""
        r[f"t4_{cls}_pot_step_like"] = c.get("step_like", "") if c else ""
        r[f"t4_{cls}_pot_sharp"] = c.get("sharp", "") if c else ""
        r[f"t4_{cls}_pot_threshold"] = c.get("t", "") if c else ""
with open(os.path.join(AN, "signatures.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(sig[0]))
    w.writeheader()
    w.writerows(sig)
print("signatures.csv:", len(sig), "rows,", len(sig[0]), "columns")
