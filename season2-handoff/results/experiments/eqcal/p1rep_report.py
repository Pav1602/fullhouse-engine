"""P1 replication for ev9e (seeds 1421-1440) and the pooled 40 seeds (information), from results/experiments/eqcal/press/.

  .venv/bin/python results/experiments/eqcal/p1rep_report.py     -> p1rep.json and a printed table

Bars (fixed before the run), in each arm (adaptive, lines-only x03), on seeds 1421-1440:
 (a) ev9e's added calls whose bettor is x03: realised BB per 100 hero hands positive at the point;
 (b) chips of x03's four postflop lines from the hero seat (item1.py method): ev9e at most half of ev8b on the same seeds.
Pooled: seeds 1401-1440. ev8b adaptive 1401-1420 is the operator's (item1.txt +7.40 over 30,588 hero hands; hero +19.9 BB/100,
item3.txt); everything else is from our re-plays.
"""
import json, sys
from pathlib import Path

S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2 / "results/experiments/eqcal"))
import p1report as R

OP_EV8B_ADAPT = {"lines": 7.40, "hands": 30588, "hero_bb100": 19.9}


def subset(recs, lo, hi):
    return [r for r in recs if lo <= r["seed"] <= hi]


def hero_bb100(recs):
    sc = R.score_by_seed(recs)
    return round(sum(sc.values()) / len(sc), 2) if sc else None


def main():
    out = {"replication_1421_1440": {}, "pooled_1401_1440": {}}
    for arm in ("adaptive", "lines"):
        e9 = R.load("ev9e", arm)
        e8 = R.load("ev8b_dbg", arm)
        n9, n8 = subset(e9, 1421, 1440), subset(e8, 1421, 1440)
        c = R.calls_vs_x03(n9)
        l9, h9 = R.lines_from_hero(n9)
        l8, h8 = R.lines_from_hero(n8)
        out["replication_1421_1440"][arm] = {
            "matches": [len(n9), len(n8)], "calls_x03": c["x03"], "calls_others": c["others"],
            "lines_ev9e": round(l9, 2), "lines_ev8b": round(l8, 2), "bar_a": c["x03"]["bb100"] > 0, "bar_b": l9 <= l8 / 2.0,
            "hero_bb100_ev9e": hero_bb100(n9), "hero_bb100_ev8b": hero_bb100(n8)}
        c40 = R.calls_vs_x03(e9)
        l9a, h9a = R.lines_from_hero(e9)
        if arm == "adaptive":
            l8n, h8n = l8, h8
            l8a = (OP_EV8B_ADAPT["lines"] * OP_EV8B_ADAPT["hands"] + l8n * h8n) / (OP_EV8B_ADAPT["hands"] + h8n)
            hb8 = (OP_EV8B_ADAPT["hero_bb100"] + hero_bb100(n8)) / 2.0
        else:
            l8a, _ = R.lines_from_hero(e8)
            hb8 = hero_bb100(e8)
        out["pooled_1401_1440"][arm] = {"matches_ev9e": len(e9), "calls_x03": c40["x03"], "lines_ev9e": round(l9a, 2), "lines_ev8b": round(l8a, 2),
                                        "hero_bb100_ev9e": hero_bb100(e9), "hero_bb100_ev8b": round(hb8, 2)}
    json.dump(out, open(S2 / "results/experiments/eqcal/p1rep.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
