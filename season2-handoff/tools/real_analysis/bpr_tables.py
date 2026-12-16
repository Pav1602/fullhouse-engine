"""Print / save the FIT line tables (depth 4 = street, role, size bucket or all-in).  Rows: n, mean strength percentile,
share in the top 20% / bottom 40% of hands on that board, plus preflop all-in hole-card classes.
  .venv/bin/python tools/real_analysis/bpr_tables.py  -> results/real_analysis/bpr_line_tables.csv, bpr_preflop_allin_classes.csv"""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpr_lib as L
from bpr_lib import *       # noqa
import ghosteval as GE

SZ = {0: "<0.4", 1: "0.4-0.8", 2: "0.8-1.3", 3: ">1.3", "A": "all-in"}
PSZ = {0: "<=3.2BB", 1: "3.2-6.4BB", 2: "6.4-10BB", 3: ">10BB", "A": "all-in"}
SN = ["preflop", "flop", "turn", "river"]


def main():
    ms = load_split(); GE.install_ctx()
    fit = [m for m in ms if m["split"] == "fit"]
    obs = build_obs(fit)
    T = Table(obs)
    rows = []
    print("| street | role | size (bet/pot; preflop: raise-to) | n | mean pct | top 20% | bottom 40% |\n|---|---|---|---|---|---|---|")
    for key in sorted(T.c[4], key=lambda k: (k[0], k[1], str(k[2]))):
        c = T.c[4][key]; n = c.sum()
        if n < 20:
            continue
        p = c / n
        mean = float((p * (np.arange(10) + 0.5) / 10).sum())
        sz = (PSZ if key[0] == 0 else SZ)[key[2]]
        rows.append([SN[key[0]], key[1], sz, int(n), round(mean, 3), round(float(p[8:].sum()), 3), round(float(p[:4].sum()), 3)] + [round(float(x), 3) for x in p])
        print("| %s | %s | %s | %d | %.2f | %.2f | %.2f |" % (SN[key[0]], "bettor" if key[1] == "B" else "caller", sz, n, mean, p[8:].sum(), p[:4].sum()))
    with open(os.path.join(OUT, "bpr_line_tables.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["street", "role", "size", "n", "mean_pct", "top20", "bottom40"] + ["d%d" % i for i in range(10)]); w.writerows(rows)
    # preflop all-in classes (bettor / caller), shown hands from FIT, any pot
    cls = defaultdict(lambda: defaultdict(int))
    for m in fit:
        for h in m["hands"]:
            rec, hole = h["rec"], h["hole"]
            acts = rec["actions"]
            for t, a in enumerate(acts):
                if a["street"] != 0 or a["bot_id"] not in hole:
                    continue
                shove = a["action"] == "all_in" or (a["stack_before"] > 0 and a["put_in"] >= a["stack_before"])
                if not shove:
                    continue
                kind = "shove-raise" if is_aggr(a) else "call-all-in"
                first = not any(is_aggr(x) and x["street"] == 0 for x in acts[:t])
                role = "first aggressor" if (is_aggr(a) and first) else ("re-shove" if is_aggr(a) else "caller")
                from tools.real_analysis.bigpot_common import hole_class
                cls[role][hole_class(hole[a["bot_id"]])] += 1
    from tools.real_analysis.bigpot_common import preflop_rank
    pr = preflop_rank()
    print("\npreflop all-in shown hands (FIT):")
    out = []
    for role, d in cls.items():
        n = sum(d.values())
        tops = np.array([pr[c][1] for c, k in d.items() for _ in range(k)])
        top = sorted(d.items(), key=lambda x: -x[1])[:6]
        print("  %-16s n=%-4d median hand = top %.1f%%  within top 10%%: %.2f  within top 25%%: %.2f  commonest: %s" % (role, n, np.median(tops), (tops <= 10).mean(), (tops <= 25).mean(), ", ".join("%s %d" % x for x in top)))
        out.append([role, n, float(np.median(tops)), float((tops <= 10).mean()), float((tops <= 25).mean())])
    with open(os.path.join(OUT, "bpr_preflop_allin_classes.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["role", "n", "median_top_pct", "share_top10", "share_top25"]); w.writerows(out)
    print("\ntable cells: ", [len(c) for c in T.c], " observations", len(obs), "(bettor %d, caller %d)" % (sum(o[2] == "B" for o in obs), sum(o[2] == "C" for o in obs)))


if __name__ == "__main__":
    main()
