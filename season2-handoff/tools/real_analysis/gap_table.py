"""Render results/gap/gap_stats.json as markdown tables (house cells outside field p10-p90 marked *).
Run: .venv/bin/python tools/real_analysis/gap_table.py > results/gap/tables.md"""
import json, os
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R = json.load(open(os.path.join(S2, "results/gap/gap_stats.json")))
H = ["house_neutral", "house_tight", "house_loose", "house_aggressive"]
REF = ["ref_aggressor", "ref_mathematician", "ref_ref_bot_2", "ref_shark", "ref_template"]
SHOW = {  # family -> outcome indices to show
    "first-in EP (UTG/HJ)": [2, 1], "first-in CO": [2, 1], "first-in BTN": [2, 1], "first-in SB": [2, 1],
    "vs raise, blinds": [0, 1, 2], "vs raise, non-blind": [0, 1, 2], "own open vs 3bet": [0, 1, 2], "not-own vs 2+ raises": [0, 2],
    "flop bet, prev aggressor": [1], "flop bet, non-aggr (checked to)": [1], "flop facing bet": [0, 1, 2], "flop bettor facing raise": [0, 2],
    "turn bet, prev aggressor": [1], "turn bet, non-aggr (checked to)": [1], "turn facing bet": [0, 1, 2],
    "river bet, prev aggressor": [1], "river bet, non-aggr (checked to)": [1], "river facing bet": [0, 1, 2],
    "any street facing bet": [2],
}
def f(x):
    if x is None: return "-"
    p = 100 * x
    return "%.1f" % p if p < 10 else "%.0f" % p
def main(show=SHOW):
    print("| family | action | field mean | sd | p10 | p90 | n bots | neutral | tight | loose | aggr | aggressor | mathem. | ref_bot_2 | shark | template |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for fam, idxs in show.items():
        row = R["families"][fam]
        for i in idxs:
            d = row["field"]["per_outcome"][i] if row["field"]["per_outcome"] else None
            if d is None: continue
            cells = []
            for g in H:
                v = row[g]["freq"]; x = v[i] if v else None
                mark = "*" if (x is not None and (x < d["p10"] - 1e-9 or x > d["p90"] + 1e-9)) else ""
                cells.append(f(x) + mark)
            cells += [f(row[g]["freq"][i]) if row[g]["freq"] else "-" for g in REF]
            print("| %s | %s | %s | %s | %s | %s | %d | %s |" % (fam, row["labels"][i], f(d["mean"]), f(d["sd"]), f(d["p10"]), f(d["p90"]), row["field"]["n_bots"], " | ".join(cells)))
    print()
    print("Opportunity counts (n) for house/ref cells, selected families:")
    for fam in ["first-in EP (UTG/HJ)", "flop bet, prev aggressor", "flop bet, non-aggr (checked to)", "flop facing bet", "turn facing bet", "river facing bet"]:
        row = R["families"][fam]
        print("- %s: " % fam + ", ".join("%s %d" % (g.replace("house_", "").replace("ref_", ""), row[g]["n"]) for g in H + REF) + "; field pooled %d" % row["field"]["pooled_n"])
def sizes():
    print("| street | field median of bot medians [p10-p90 of bot medians] (n bots) | field pooled median | neutral | tight | loose | aggr | aggressor | shark | template | ours 9fa3 | ours 695e |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for st, nm in (("1", "flop"), ("2", "turn"), ("3", "river")):
        r = R["sizes"][st]; f_ = r["field"]
        c = lambda g: ("%.2f" % r[g]["median"]) if r[g].get("median") else "-"
        print("| %s | %.2f [%.2f-%.2f] (%d) | %.2f | %s |" % (nm, f_["median_of_bot_medians"], f_["p10"], f_["p90"], f_["n_bots"], f_["pooled_median"],
              " | ".join(c(g) for g in H + ["ref_aggressor", "ref_shark", "ref_template", "ours_9fa3d814", "ours_695ec11e"])))
if __name__ == "__main__":
    main(); print(); sizes()
