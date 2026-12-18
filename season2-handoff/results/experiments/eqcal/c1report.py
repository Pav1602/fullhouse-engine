"""USAGE (standard tool, with c1real.py): realised result of the added calls per 100 hero hands by unit, street and f/v band, bootstrap over
(table, seed) clusters. Reads results/runs/ev8_<field>_<SUFFIX>/matches.jsonl (SUFFIX below; c1real.py --suffix).
  .venv/bin/python results/experiments/eqcal/c1report.py [SUFFIX]       (default ev9bd)

C1 for ev9b: realised result of the calls the rule added (from results/runs/ev8_<field>_ev9bd/matches.jsonl, c1real.py).

  .venv/bin/python results/experiments/eqcal/c1report.py            -> c1_realised.json and a printed table
Per hand, only the first added call counts (its net, hero's stack after the hand minus the stack at that decision, already contains any
later added call in the same hand). BB/100 = (sum of nets / 100) per 100 hero hands (hands until hero busts or the match ends).
Interval: bootstrap over (table, seed) clusters, 10,000 draws, 95%. Bands of f/v at the first added call; "unmixed" = the mixture did not
apply (a raise faced, a bet under a third of the pot, or several bets).
"""
import collections, json, random, sys
from pathlib import Path

S2 = Path(__file__).resolve().parents[3]
FIELDS = ("rival", "ghost4", "house5ref")
SUFFIX = sys.argv[1] if len(sys.argv) > 1 else "ev9bd"


def band(fv):
    if fv is None:
        return "unmixed"
    return "<=1" if fv <= 1000 else ("1-1.5" if fv <= 1500 else ("1.5-2" if fv <= 2000 else ">2"))


def hero_hands(r):
    stack, n = 10000, 0
    for x in r["per_hand_net"]["hero"]:
        if stack <= 0:
            break
        n += 1
        stack += x
    return n


def boot(cl, key, n=10000, seed=7):
    ks = sorted(cl)
    num = [cl[k].get(key, 0.0) for k in ks]
    den = [cl[k]["hands"] for k in ks]
    pt = sum(num) / max(1, sum(den)) * 100
    rng = random.Random(seed)
    bs = []
    for _ in range(n):
        idx = [rng.randrange(len(ks)) for _ in ks]
        bs.append(sum(num[i] for i in idx) / max(1, sum(den[i] for i in idx)) * 100)
    bs.sort()
    return [round(pt, 2), round(bs[int(.025 * n)], 2), round(bs[int(.975 * n) - 1], 2)]


def main():
    out = {}
    for f in FIELDS:
        p = S2 / "results/runs" / ("ev8_%s_%s" % (f, SUFFIX)) / "matches.jsonl"
        if not p.exists():
            continue
        cl = collections.defaultdict(lambda: collections.defaultdict(float))
        n_calls = n_hands_first = 0
        cnt = collections.Counter()
        seen_ids = set()
        for l in p.read_text().splitlines():
            r = json.loads(l)
            if r.get("status") != "ok" or any(v for v in (r.get("bot_errors") or {}).values()):
                continue
            if r["spec"]["match_id"] in seen_ids:          # a resumed run can write a match twice (identical); count it once
                continue
            seen_ids.add(r["spec"]["match_id"])
            t = r["spec"]["tag"]
            c = cl[(t["table"], t["seed"])]
            c["hands"] += hero_hands(r)
            c["matches"] += 1
            seen = set()
            for a in r.get("added", []):
                n_calls += 1
                if a["hand"] in seen or a["net"] is None:
                    continue
                seen.add(a["hand"])
                n_hands_first += 1
                v = a["net"] / 100.0
                for k in ("all", "st_" + a["street"], "fv_" + band(a["fv"])):
                    c[k] += v
                    c["n_" + k] += 1
                    cnt[k] += 1
        H = sum(c["hands"] for c in cl.values())
        o = {"matches": int(sum(c["matches"] for c in cl.values())), "hero_hands": int(H), "calls": n_calls, "hands_with_call": n_hands_first,
             "calls_per100": round(n_calls / max(1, H) * 100, 2)}
        for k in ["all"] + ["st_" + s for s in ("flop", "turn", "river")] + ["fv_" + b for b in ("<=1", "1-1.5", "1.5-2", ">2", "unmixed")]:
            o[k] = {"n": cnt[k], "bb100": boot(cl, k), "bb_per_call": round(sum(c[k] for c in cl.values()) / max(1, cnt[k]), 2)}
        out[f] = o
    json.dump(out, open(Path(__file__).resolve().parent / "c1_realised.json", "w"), indent=1)
    for f, o in out.items():
        print(f, {k: v for k, v in o.items() if not isinstance(v, dict)})
        for k, v in o.items():
            if isinstance(v, dict):
                print("   %-12s n=%-5d %s  per call %+.2f BB" % (k, v["n"], v["bb100"], v["bb_per_call"]))


if __name__ == "__main__":
    main()
