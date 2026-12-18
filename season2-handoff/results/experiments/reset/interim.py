"""Interim report (rival field). .venv/bin/python results/experiments/reset/interim.py [maxseed]
Levels: BB/100 = chips/400 per 400-hand match; seed cluster = mean of the six rotations; t interval over seeds; paired = ev8b - ev3g per seed.
Position table (b): hero rows from records of reset_rival_<build> (reset) and stdloop_rival_ev3g (standard loop, hands with all six dealt in and hero stack 8,000-12,000)."""
import json, math, statistics, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
T = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26, 10: 2.23, 11: 2.20, 12: 2.18, 15: 2.13, 20: 2.09, 23: 2.07}
def tq(df): return T.get(df, 2.0 if df > 23 else T[max(k for k in T if k <= df)])
def bad(r): return r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())
def load(rid):
    best = {}
    for suf in ("", "_retry1"):
        p = S2 / "results/runs" / (rid + suf) / "matches.jsonl"
        if not p.exists(): continue
        for l in p.read_text().splitlines():
            r = json.loads(l); t = r["spec"]["tag"]; k = (t["seed"], t["rot"])
            if k not in best or (bad(best[k]) and not bad(r)): best[k] = r
    return best
def full_seeds(D):
    c = defaultdict(dict)
    for (s, rot), r in D.items():
        if not bad(r): c[s][rot] = r
    return {s: v for s, v in c.items() if len(v) == 6}
def ci(v):
    n = len(v); m = statistics.fmean(v); se = statistics.stdev(v) / math.sqrt(n); t = tq(n - 1); return "%+.1f [%+.1f, %+.1f]" % (m, m - t * se, m + t * se)
def main():
    mx = int(sys.argv[1]) if len(sys.argv) > 1 else 9999
    C = {b: full_seeds(load("reset_rival_" + b)) for b in ("ev3g", "ev8b")}
    seeds = sorted(set(C["ev3g"]) & set(C["ev8b"]))[:mx]
    print("reset mode, rival field, complete seeds for both builds:", len(seeds), seeds[0] if seeds else "", "-", seeds[-1] if seeds else "")
    lv = {b: [statistics.fmean(r["chip_delta"]["hero"] / 400 for r in C[b][s].values()) for s in seeds] for b in C}
    for b in C:
        hh = [x / 100 for s in seeds for r in C[b][s].values() for x in r["per_hand_net"]["hero"]]
        print("  %-5s level %s BB/100   SD/hand %.2f BB (%d hands)" % (b, ci(lv[b]), statistics.pstdev(hh), len(hh)))
    print("  ev8b - ev3g paired over %d seeds: %s" % (len(seeds), ci([a - b for a, b in zip(lv["ev8b"], lv["ev3g"])])))
    # (b)
    def rows(rid, cond):
        out = []
        for s, d in full_seeds(load(rid)).items():
            if s in seeds:
                for r in d.values(): out += [x for x in r.get("hero_rows", []) if cond(x)]
        return out
    sets = {"reset ev3g": rows("reset_rival_ev3g", lambda x: True), "reset ev8b": rows("reset_rival_ev8b", lambda x: True),
            "standard ev3g (6 in, 80-120 BB)": rows("stdloop_rival_ev3g", lambda x: 8000 <= x[6] <= 12000)}
    names = {0: "SB", 1: "BB", 2: "early(UTG)", 3: "HJ", 4: "CO", 5: "BTN"}
    for nm, R in sets.items():
        if not R: print(nm, "no rows yet"); continue
        n = len(R); se = lambda v: statistics.pstdev(v) / math.sqrt(len(v)) if len(v) > 1 else float("nan")
        print("\n%s: %d hands. VPIP %.1f%%  PFR %.1f%%  overall %+.1f BB/100 (hands-SE %.1f)" % (nm, n, 100 * statistics.fmean(x[2] for x in R), 100 * statistics.fmean(x[3] for x in R), statistics.fmean(x[5] for x in R), se([x[5] for x in R])))
        print("  by position BB/100 (VPIP%%): " + "  ".join("%s %+.0f (%.0f%%)" % (names[p], statistics.fmean(x[5] for x in R if x[1] == p), 100 * statistics.fmean(x[2] for x in R if x[1] == p)) for p in range(6)))
        ent, fld = [x[5] for x in R if x[2]], [x[5] for x in R if x[4] and not x[2]]
        oth = [x[5] for x in R if not x[2] and not x[4]]
        print("  per 100 hands: entered (VPIP) %+.0f over %d hands (%.0f%% of hands) | folded preflop %+.0f over %d | neither (BB checked) %+.0f over %d" % (statistics.fmean(ent), len(ent), 100 * len(ent) / n, statistics.fmean(fld), len(fld), statistics.fmean(oth) if oth else float("nan"), len(oth)))
main()
