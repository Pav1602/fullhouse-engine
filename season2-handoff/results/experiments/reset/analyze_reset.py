"""Analysis. .venv/bin/python results/experiments/reset/analyze_reset.py > results/experiments/reset/analysis.txt
Reset arms : results/runs/reset_<field>_<build>{,_retry1}/matches.jsonl, seeds 1501+ (a clean record = status ok and no bot_errors at any seat is preferred).
Standard   : results/runs/ev8_<field>_<build>{,_retry1,_retry2}/matches.jsonl (stored arms, seeds 501+, same unit definitions, same n seeds as the reset arm: first n seeds).
Level = BB/100 (chips/400 per 400-hand match; 1 BB = 100 chips). Cluster = seed: mean over all tables of the unit and the six rotations. Interval: t-based 95% over seeds
(bootstrap shown for the paired difference). SD per hand = SD of hero per-hand result (BB) over hands where the hero is alive. SE per 100,000 hero hands: (a) iid = SD*100/sqrt(1e5);
(b) empirical = SD of seed levels * sqrt(hero hands per seed / 1e5) (includes correlation between hands)."""
import json, math, random, statistics, sys
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
T95 = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26, 10: 2.23, 11: 2.20, 12: 2.18, 13: 2.16, 14: 2.14, 15: 2.13, 16: 2.12, 17: 2.11, 18: 2.10, 19: 2.09, 20: 2.09, 21: 2.08, 22: 2.07, 23: 2.07, 24: 2.06}
def bad(r): return r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())
def load(prefix, field, build, sufs):
    best = {}
    for suf in sufs:
        p = S2 / "results/runs" / ("%s_%s_%s%s" % (prefix, field, build, suf)) / "matches.jsonl"
        if not p.exists(): continue
        for l in p.read_text().splitlines():
            r = json.loads(l); t = r["spec"]["tag"]; k = (t["table"], t["seed"], t["rot"])
            if k not in best or (bad(best[k]) and not bad(r)): best[k] = r
    return best
def seed_clusters(D, ntab):
    c = defaultdict(dict)
    for (tb, s, rot), r in D.items():
        if not bad(r): c[s][(tb, rot)] = r
    return {s: v for s, v in c.items() if len(v) == 6 * ntab}
def alive_hero_hands(r):
    ids = list(r["per_hand_net"]); st = {b: 10000 for b in ids}; out = []
    if r.get("reset"): return [x / 100 for x in r["per_hand_net"]["hero"]]
    for h in range(len(r["per_hand_net"]["hero"])):
        if st["hero"] > 0 and sum(1 for b in ids if st[b] > 0) >= 2: out.append(r["per_hand_net"]["hero"][h] / 100)
        for b in ids: st[b] += r["per_hand_net"][b][h]
    return out
def ci(v):
    n = len(v); m = statistics.fmean(v); se = statistics.stdev(v) / math.sqrt(n) if n > 1 else float("nan")
    t = T95.get(n - 1, 1.96); return m, m - t * se, m + t * se, se
def boot(v, n=10000):
    r = random.Random(7); k = len(v); m = sorted(statistics.fmean(v[r.randrange(k)] for _ in range(k)) for _ in range(n)); return statistics.fmean(v), m[int(.025 * n)], m[int(.975 * n) - 1]
UNITS = [("rival", "rival", 1), ("ghost4", "ghost", 4), ("house5ref", "house+ref", 6)]
HEROES = ["ev3g", "ev8b", "ev8t", "skantbot8"]
SEEDLO = {"reset": 1501, "std": 501}
def main():
    out = {}
    for field, label, ntab in UNITS:
        res = {}
        for mode, prefix, sufs in (("reset", "reset", ("", "_retry1")), ("std", "ev8", ("", "_retry1", "_retry2"))):
            for h in HEROES:
                D = load(prefix, field, h, sufs)
                if D: res[(mode, h)] = seed_clusters(D, ntab)
        for h in HEROES:
            if ("reset", h) not in res: continue
            ns = sorted(res[("reset", h)])
            nseed = len(ns)
            for mode in ("reset", "std"):
                if (mode, h) not in res: continue
                C = res[(mode, h)]
                ks = sorted(C)[:nseed] if mode == "std" else ns
                lv = [statistics.fmean(r["chip_delta"]["hero"] / 400 for r in C[s].values()) for s in ks]
                hh = [x for s in ks for r in C[s].values() for x in alive_hero_hands(r)]
                sd = statistics.pstdev(hh); per_seed_hands = len(hh) / len(ks)
                m, lo, hi, se = ci(lv)
                se_a = sd * 100 / math.sqrt(1e5); sd_lv = statistics.stdev(lv); se_b = sd_lv * math.sqrt(per_seed_hands / 1e5)
                out[(field, h, mode)] = dict(n=len(ks), m=m, lo=lo, hi=hi, sd_hand=sd, se_a=se_a, se_b=se_b, lv=dict(zip(ks, lv)))
                print("%-10s %-10s %-6s n=%2d seeds  level %+6.1f [%+6.1f, %+6.1f] BB/100   SD/hand %5.2f BB   SE/100k hands: iid %.2f  empirical %.2f BB/100" % (label, h, mode, len(ks), m, lo, hi, sd, se_a, se_b))
        for mode in ("reset", "std"):
            if (field, "ev3g", mode) in out and (field, "ev8b", mode) in out:
                a, b = out[(field, "ev8b", mode)]["lv"], out[(field, "ev3g", mode)]["lv"]
                ks = sorted(set(a) & set(b)); d = [a[k] - b[k] for k in ks]
                if mode == "std": ks = ks; 
                m, lo, hi, _ = ci(d); bm, bl, bh = boot(d)
                print("%-10s ev8b - ev3g %-6s paired over %d seeds: %+6.1f [t %+6.1f, %+6.1f]  [bootstrap %+6.1f, %+6.1f]" % (label, mode, len(ks), m, lo, hi, bl, bh))
        print()
    # ratios for reading (ii)
    print("Reading (ii): reset / standard ratio of SE per 100k hero hands (empirical, iid) and of SD per hand")
    for field, label, _ in UNITS:
        for h in HEROES:
            if (field, h, "reset") in out and (field, h, "std") in out:
                r, s = out[(field, h, "reset")], out[(field, h, "std")]
                print("  %-10s %-10s empirical %.2f   iid %.2f   SD/hand %.2f" % (label, h, r["se_b"] / s["se_b"], r["se_a"] / s["se_a"], r["sd_hand"] / s["sd_hand"]))
main()
