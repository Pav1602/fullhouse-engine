"""Endgame bench tables from endgame/matches.jsonl. Level = hero chip delta / 200 nominal hands / 100 chips * 100 = BB/100 (a bust ends the match, unplayed hands count 0). Unit = seed (mean of the seat orders);
95% bootstrap over seeds (5,000 resamples).  Writes endgame/summary.json and prints the tables."""
import json, random, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import endgame_run as E
OUT = E.OUT
rows = [json.loads(l) for l in (OUT / "matches.jsonl").read_text().splitlines()]
ok = {r["key"]: r for r in rows if r["ok"]}
bad = [r for r in rows if not r["ok"]]
rng = random.Random(7)


def ci(v):
    if len(v) < 2:
        return (v[0] if v else float("nan"),) * 3
    m = sorted(statistics.mean(rng.choice(v) for _ in v) for _ in range(5000))
    return statistics.mean(v), m[125], m[4875]


def f(t):
    return "%+.1f [%+.1f, %+.1f]" % t


def per_seed(fmt, opps, hero):
    """seed -> level (mean over orders and opponents in `opps`), plus bust counts."""
    f_ = E.FORMATS[fmt]
    lv, hb, ob, n = {}, 0, 0, 0
    for s in f_["seeds"]:
        vals = []
        for o in opps:
            for order in range(f_["n"]):
                r = ok.get("%s|%s|o%d|s%d|%s" % (fmt, o, order, s, hero))
                if r is None:
                    continue
                vals.append(r["chip_delta"]["hero"] / 200.0)
                n += 1
                hb += r["final_stacks"]["hero"] == 0
                ob += any(v == 0 for k, v in r["final_stacks"].items() if k != "hero")
        if vals:
            lv[s] = statistics.mean(vals)
    return lv, hb, ob, n


def cell(fmt, opps):
    a, hba, oba, n = per_seed(fmt, opps, "ev3g")
    b, hbb, obb, _ = per_seed(fmt, opps, "skb8")
    seeds = sorted(set(a) & set(b))
    if not seeds:
        return None
    d = [a[s] - b[s] for s in seeds]
    return {"ev3g": ci([a[s] for s in seeds]), "skb8": ci([b[s] for s in seeds]), "diff": ci(d), "matches_each": n, "hero_busts_ev3g_skb8": [hba, hbb], "opp_busts_ev3g_skb8": [oba, obb]}


out = {}
for fmt in E.FORMATS:
    tabs = E.T3 if fmt == "t3" else [(o,) for o in E.FC + E.GH + E.REF + E.HOUSE]
    out[fmt] = {"per": {}, "family": {}}
    for t in tabs:
        c = cell(fmt, ["+".join(t)])
        if c:
            out[fmt]["per"]["+".join(t)] = c
    fams = {"all": sorted({"+".join(t) for t in tabs})} if fmt == "t3" else {fam: [o for o in E.FAMILY if E.FAMILY[o] == fam] for fam in ("forecast", "ghost", "reference", "house")}
    if fmt != "t3":
        fams["all"] = [o for o in E.FAMILY]
    for fam, opps in fams.items():
        c = cell(fmt, opps)
        if c:
            out[fmt]["family"][fam] = c
json.dump({"failed_matches": len(bad), "excluded_attempts": len((OUT / "excluded.jsonl").read_text().splitlines()) if (OUT / "excluded.jsonl").exists() else 0, "data": out}, open(OUT / "summary.json", "w"), indent=1)
print("matches ok", len(ok), "failed after 3 attempts", len(bad), "excluded attempts", json.load(open(OUT / "summary.json"))["excluded_attempts"])
for fmt, d in out.items():
    print("\n==", fmt)
    for fam, c in d["family"].items():
        print("  family %-9s ev3g %s | skb8 %s | diff %s" % (fam, f(c["ev3g"]), f(c["skb8"]), f(c["diff"])))
    for o, c in d["per"].items():
        flag = ("BEATS-ev3g " if c["ev3g"][2] < 0 else "") + ("SKB8-BETTER " if c["diff"][2] < 0 else "") + ("skb8>ev3g(point) " if c["diff"][0] < 0 else "")
        print("  %-26s ev3g %s | skb8 %s | diff %s | busts hero %s opp %s %s" % (o, f(c["ev3g"]), f(c["skb8"]), f(c["diff"]), c["hero_busts_ev3g_skb8"], c["opp_busts_ev3g_skb8"], flag))
