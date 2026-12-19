"""State-bench analysis. .venv/bin/python results/experiments/statebench/analyze_states.py > results/experiments/statebench/analysis.txt
Level per state = mean over the 2 deck seeds of hero chips / 200 hands (= BB/100). Pair difference per state d_i; weighted mean sum(w_i d_i) with the weights of states.json (share of standard hero hands);
interval = bootstrap over states (10,000 resamples of the 48 states, weights renormalised). Standard-play figures: docs/season2/notes/ev8-combined.md (lines 24-26, 50) and eq-cal-v1.md section 7 (line 296);
ev8t has the same decisions as ev8b in standard play (reanchor identity), so the stored ev8b pairs are the standard figures for the ev8t pairs.
Matches for a +-5 interval: M * (halfwidth/5)^2, M = matches both builds used (standard: arms of 6 rotations x seeds; bench: 96 per build)."""
import json, random, statistics
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]; HERE = Path(__file__).parent
BUILDS = ["ev8t", "ev3g_t", "ev8c_t", "ev8f_t", "ev9e_t"]
# pair: (a, b, standard point, lo, hi, seeds, note)
PAIRS = [("ev8t", "ev3g_t", 11.4, 6.5, 16.4, 120, "clear"), ("ev8c_t", "ev3g_t", 5.3, 1.4, 9.4, 120, "clear"), ("ev8t", "ev8c_t", 6.0, 1.9, 10.3, 120, "clear"),
         ("ev8f_t", "ev8t", -2.5, -8.5, 3.8, 48, "not clear"), ("ev9e_t", "ev8t", -1.1, -5.3, 3.1, 48, "not clear")]
def bad(r): return r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())
def load(b):
    best = {}
    for suf in ("", "_retry1"):
        p = S2 / "results/runs" / ("sb_" + b + suf) / "matches.jsonl"
        if not p.exists(): continue
        for l in p.read_text().splitlines():
            r = json.loads(l); k = (r["spec"]["tag"]["state_id"], r["spec"]["tag"]["seed"])
            if k not in best or (bad(best[k]) and not bad(r)): best[k] = r
    out = defaultdict(list); nbad = 0
    for (i, sd), r in best.items():
        if bad(r): nbad += 1
        else: out[i].append(r["chip_delta"]["hero"] / 200)
    return {i: statistics.fmean(v) for i, v in out.items() if len(v) == 2}, nbad
def wboot(d, w, idx, n=10000):
    rnd = random.Random(5); k = len(idx); vals = []
    for _ in range(n):
        s = [idx[rnd.randrange(k)] for _ in range(k)]; W = sum(w[i] for i in s)
        vals.append(sum(w[i] * d[i] for i in s) / W)
    vals.sort(); return vals[int(.025 * n)], vals[int(.975 * n) - 1]
def main():
    S = json.loads((HERE / "states.json").read_text())["states"]; w = {s["id"]: s["weight"] for s in S}; cell = {s["id"]: s for s in S}
    L, nb = {}, {}
    for b in BUILDS: L[b], nb[b] = load(b)
    print("states complete per build:", {b: len(L[b]) for b in BUILDS}, "unresolved bad matches:", nb)
    print("weighted level per build (BB/100): " + "  ".join("%s %+.1f" % (b, sum(w[i] * L[b][i] for i in L[b]) / sum(w[i] for i in L[b])) for b in BUILDS))
    print("\n%-16s %-28s %-24s %-8s %-8s %-9s %s" % ("pair", "state bench (weighted)", "standard play", "inside?", "clear?", "unweighted", "matches for +-5 (bench / standard / ratio)"))
    res = []
    for a, b, sp, slo, shi, seeds, note in PAIRS:
        idx = sorted(set(L[a]) & set(L[b])); d = {i: L[a][i] - L[b][i] for i in idx}; W = sum(w[i] for i in idx)
        m = sum(w[i] * d[i] for i in idx) / W; lo, hi = wboot(d, w, idx)
        inside = slo <= m <= shi; right = (m > 0) == (sp > 0) and (lo > 0 or hi < 0)
        hw = (hi - lo) / 2; mb = 2 * 96 * (hw / 5) ** 2
        shw = (shi - slo) / 2; ms = 2 * seeds * 6 * (shw / 5) ** 2
        res.append((a, b, inside, right, note, mb, ms))
        print("%-16s %+6.1f [%+6.1f, %+6.1f]      %+5.1f [%+5.1f, %+5.1f]    %-8s %-8s %+6.1f    %5.0f / %5.0f / %.2f" % (a + " - " + b, m, lo, hi, sp, slo, shi, inside, right if note == "clear" else "n/a", statistics.fmean(d.values()), mb, ms, mb / ms))
    clear = [r for r in res if r[4] == "clear"]
    print("\nKILL TEST (E55): inside the standard interval for %d of 5 (need 4); right sign and interval clear of zero for %d of 3 clear pairs (need 3); matches for +-5 at most 60%% of standard on %d of 5 pairs (ratios above)." % (sum(r[2] for r in res), sum(r[3] for r in clear), sum(1 for r in res if r[5] / r[6] <= 0.6)))
    print("\nPer cell (players dealt in), weighted mean difference within the cell, BB/100 (states in cell):")
    for a, b, *_ in PAIRS:
        idx = sorted(set(L[a]) & set(L[b])); out = []
        for n in (6, 5, 4, 3, 2):
            ii = [i for i in idx if cell[i]["n_in"] == n]
            if ii: out.append("%d in: %+.1f (%d)" % (n, sum(w[i] * (L[a][i] - L[b][i]) for i in ii) / sum(w[i] for i in ii), len(ii)))
        print("  %-16s " % (a + " - " + b) + "   ".join(out))
    print("\nPer stack band, same pair order:")
    for a, b, *_ in PAIRS:
        idx = sorted(set(L[a]) & set(L[b])); out = []
        for bd in ("<50", "50-80", "80-120", "120-200", ">200"):
            ii = [i for i in idx if cell[i]["band"] == bd]
            if ii: out.append("%s: %+.1f (%d)" % (bd, sum(w[i] * (L[a][i] - L[b][i]) for i in ii) / sum(w[i] for i in ii), len(ii)))
        print("  %-16s " % (a + " - " + b) + "   ".join(out))
    print("\nPer cell for ev8t - ev3g_t with interval (bootstrap over its states):")
    idx = sorted(set(L["ev8t"]) & set(L["ev3g_t"])); d = {i: L["ev8t"][i] - L["ev3g_t"][i] for i in idx}
    for n in (6, 5, 4, 3, 2):
        ii = [i for i in idx if cell[i]["n_in"] == n]
        if len(ii) > 2:
            m = sum(w[i] * d[i] for i in ii) / sum(w[i] for i in ii); lo, hi = wboot(d, w, ii)
            print("  %d dealt in, %d states, share of hands %.1f%%: %+.1f [%+.1f, %+.1f]" % (n, len(ii), 100 * sum(w[i] for i in ii), m, lo, hi))
main()
