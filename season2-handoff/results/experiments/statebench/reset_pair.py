"""Reset mode, full table: ev8t (stored arms results/runs/reset_<field>_ev8t) against ev3g_t (results/runs/reset_<field>_ev3g_t), seeds complete for both (six rotations x tables).
Level = mean over tables and rotations of chips/400 (BB/100); seed = cluster; t interval over seeds (and bootstrap for the pair). .venv/bin/python results/experiments/statebench/reset_pair.py"""
import json, math, random, statistics
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
NT = {"rival": 1, "ghost4": 4, "house5ref": 6}
T = {3: 3.18, 5: 2.57, 7: 2.36, 11: 2.20, 23: 2.07}
def tq(df): return 1.96 if df > 23 else T[min(k for k in T if k >= df)] if df <= 23 else 1.96
def bad(r): return r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())
def lv(field, b):
    best = {}
    for suf in ("", "_retry1"):
        p = S2 / "results/runs" / ("reset_%s_%s%s" % (field, b, suf)) / "matches.jsonl"
        if not p.exists(): continue
        for l in p.read_text().splitlines():
            r = json.loads(l); t = r["spec"]["tag"]; k = (t["table"], t["seed"], t["rot"])
            if k not in best or (bad(best[k]) and not bad(r)): best[k] = r
    c = defaultdict(list)
    for (tb, s, rot), r in best.items():
        if not bad(r): c[s].append(r["chip_delta"]["hero"] / 400)
    return {s: statistics.fmean(v) for s, v in c.items() if len(v) == 6 * NT[field]}
def ci(v):
    n = len(v); m = statistics.fmean(v); se = statistics.stdev(v) / math.sqrt(n); t = tq(n - 1); return m, m - t * se, m + t * se
def main():
    for field in NT:
        a, b = lv(field, "ev8t"), lv(field, "ev3g_t"); ks = sorted(set(a) & set(b))
        if len(ks) < 3: print(field, "seeds complete for both:", len(ks)); continue
        d = [a[k] - b[k] for k in ks]
        print("%-10s %2d seeds  ev8t %+.1f [%+.1f, %+.1f]  ev3g_t %+.1f [%+.1f, %+.1f]  ev8t - ev3g_t %+.1f [%+.1f, %+.1f]" % ((field, len(ks)) + ci([a[k] for k in ks]) + ci([b[k] for k in ks]) + ci(d)))
main()
