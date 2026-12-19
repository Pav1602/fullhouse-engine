"""Extension report (reset mode): per unit ev8t level and paired differences against ev8b and ev3g over complete seeds (all six rotations x tables of the unit); rival position table.
Level = chips/400 per 400-hand match (BB/100); seed cluster = mean over the unit's matches; t interval over seeds. Paired by seed. Unit tables: rival 1, ghost4 4, house5ref 6."""
import json, math, statistics as st, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]
T = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26, 10: 2.23, 11: 2.20, 12: 2.18, 13: 2.16, 14: 2.14, 15: 2.13, 16: 2.12, 17: 2.11, 18: 2.10, 19: 2.09, 20: 2.09, 21: 2.08, 22: 2.07, 23: 2.07}
bad = lambda r: r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())
def load(f, b):
    best = {}
    for suf in ("", "_retry1"):
        p = S2 / "results/runs" / ("reset_%s_%s%s" % (f, b, suf)) / "matches.jsonl"
        if not p.exists(): continue
        for l in p.read_text().splitlines():
            r = json.loads(l); t = r["spec"]["tag"]; k = (t["table"], t["seed"], t["rot"])
            if k not in best or (bad(best[k]) and not bad(r)): best[k] = r
    return best
def seeds_of(D, ntab):
    c = defaultdict(dict)
    for (tb, s, rot), r in D.items():
        if not bad(r): c[s][(tb, rot)] = r
    return {s: v for s, v in c.items() if len(v) == 6 * ntab}
def ci(v):
    n = len(v)
    if n < 2: return "n=%d" % n
    m = st.fmean(v); se = st.stdev(v) / math.sqrt(n); t = T.get(n - 1, 2.0); return "%+.1f [%+.1f, %+.1f]" % (m, m - t * se, m + t * se)
lines = []
def P(s=""): print(s); lines.append(s)
for f, ntab, lab in (("rival", 1, "rival"), ("ghost4", 4, "ghost"), ("house5ref", 6, "house+ref")):
    C = {b: seeds_of(load(f, b), ntab) for b in ("ev3g", "ev8b", "ev8t")}
    P("%s: complete seeds ev3g %d, ev8b %d, ev8t %d" % (lab, *[len(C[b]) for b in ("ev3g", "ev8b", "ev8t")]))
    lv = {b: {s: st.fmean(r["chip_delta"]["hero"] / 400 for r in d.values()) for s, d in C[b].items()} for b in C}
    for b in C:
        if lv[b]: P("  %-5s level %s  (%d seeds)" % (b, ci(list(lv[b].values())), len(lv[b])))
    for o in ("ev8b", "ev3g"):
        ks = sorted(set(lv["ev8t"]) & set(lv[o]))
        if len(ks) > 1: P("  ev8t - %s paired %s  (%d seeds)" % (o, ci([lv["ev8t"][k] - lv[o][k] for k in ks]), len(ks)))
        else: P("  ev8t - %s: %s arm not finished (%d common seeds)" % (o, o, len(ks)))
P()
# rival positions
names = {0: "SB", 1: "BB", 2: "early", 3: "HJ", 4: "CO", 5: "BTN"}
C = {b: seeds_of(load("rival", b), 1) for b in ("ev8b", "ev8t")}
for label, seeds in (("seeds 1501-1508 (as interim_rival8.txt)", set(range(1501, 1509))), ("all complete seeds common to both", set(C["ev8b"]) & set(C["ev8t"]))):
    P("Rival, by seat, %s (hero_rows: BB/100 per hand, VPIP%%, PFR%%)" % label)
    for b in ("ev8b", "ev8t"):
        R = [x for s in sorted(C[b]) if s in seeds for r in C[b][s].values() for x in r.get("hero_rows", [])]
        if not R: P("  %s no rows" % b); continue
        P("  %-5s %d hands: VPIP %.1f%% PFR %.1f%% overall %+.1f | " % (b, len(R), 100 * st.fmean(x[2] for x in R), 100 * st.fmean(x[3] for x in R), st.fmean(x[5] for x in R)) +
          "  ".join("%s %+.0f (%.0f%%/%.0f%%)" % (names[p], st.fmean(x[5] for x in R if x[1] == p), 100 * st.fmean(x[2] for x in R if x[1] == p), 100 * st.fmean(x[3] for x in R if x[1] == p)) for p in range(6)))
(Path(__file__).parent / "ext_report.txt").write_text("\n".join(lines))
