"""Paired ev8b - ev3g per seed, reset vs standard. .venv/bin/python results/experiments/reset/halfwidth.py
Seed cluster = mean over the unit's tables and six rotations of hero chips/400 (BB/100). d_s = ev8b - ev3g on the same seed. SD = SD of d_s over seeds.
Half-width at n seeds = 1.96*SD/sqrt(n) (normal; t for small n is wider). Seeds for a 95% half-width <= 5 BB/100: (1.96*SD/5)^2. Seeds to detect a true +5 with 80% power at 5% two-sided: ((1.96+0.84)*SD/5)^2.
Reset: results/runs/reset_<field>_<build>{,_retry1}, seeds 1501+ (only seeds complete for both builds). Standard: stored ev8_<field>_<build> (seeds 501+), all complete seeds."""
import json, math, statistics, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
NT = {"rival": 1, "ghost4": 4, "house5ref": 6}
def bad(r): return r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())
def lv(prefix, field, b, sufs):
    best = {}
    for suf in sufs:
        p = S2 / "results/runs" / ("%s_%s_%s%s" % (prefix, field, b, suf)) / "matches.jsonl"
        if not p.exists(): continue
        for l in p.read_text().splitlines():
            r = json.loads(l); t = r["spec"]["tag"]; k = (t["table"], t["seed"], t["rot"])
            if k not in best or (bad(best[k]) and not bad(r)): best[k] = r
    c = defaultdict(list)
    for (tb, s, rot), r in best.items():
        if not bad(r): c[s].append(r["chip_delta"]["hero"] / 400)
    return {s: statistics.fmean(v) for s, v in c.items() if len(v) == 6 * NT[field]}
def main():
    print("%-10s %-9s %5s %12s %9s %10s %12s %14s" % ("unit", "mode", "seeds", "paired mean", "SD/seed", "half-w@n", "seeds->+-5", "seeds->80%pow"))
    for field in NT:
        for mode, prefix, sufs in (("reset", "reset", ("", "_retry1")), ("standard", "ev8", ("", "_retry1", "_retry2"))):
            a, b = lv(prefix, field, "ev8b", sufs), lv(prefix, field, "ev3g", sufs)
            ks = sorted(set(a) & set(b))
            if len(ks) < 3: continue
            d = [a[k] - b[k] for k in ks]; sd = statistics.stdev(d); n = len(d)
            print("%-10s %-9s %5d %+12.1f %9.1f %10.1f %12.0f %14.0f" % (field, mode, n, statistics.fmean(d), sd, 1.96 * sd / math.sqrt(n), (1.96 * sd / 5) ** 2, (2.8 * sd / 5) ** 2))
main()
