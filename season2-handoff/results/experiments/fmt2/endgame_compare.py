"""Paired comparison of a build against ev3g on the endgame forecast runs (same seeds, orders, match ids).  Usage: endgame_compare.py BUILD_NAME [BASE_NAME=ev3g]   (records in endgame/matches.jsonl; writes endgame/compare_<BUILD>.json)
Level = BB/100 per nominal hand; unit = seed (mean over seat orders); 95% bootstrap over seeds, 5,000 resamples."""
import json, random, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import endgame_run as E
B = sys.argv[1]
BASE = sys.argv[2] if len(sys.argv) > 2 else "ev3g"
ok = {}
for l in (E.OUT / "matches.jsonl").read_text().splitlines():
    r = json.loads(l)
    if r["ok"]:
        ok[r["key"]] = r
rng = random.Random(11)


def ci(v):
    m = sorted(statistics.mean(rng.choice(v) for _ in v) for _ in range(5000))
    return statistics.mean(v), m[125], m[4875]


def seeds_vals(fmt, opps, hero):
    f = E.FORMATS[fmt]; out = {}
    for s in f["seeds"]:
        v = []
        for o in opps:
            for order in range(f["n"]):
                r = ok.get("%s|%s|o%d|s%d|%s" % (fmt, o, order, s, hero))
                if r is None:
                    return None if False else out
                v.append(r["chip_delta"]["hero"] / 200.0)
        out[s] = statistics.mean(v)
    return out


def cell(fmt, opps):
    a, b = seeds_vals(fmt, opps, B), seeds_vals(fmt, opps, BASE)
    ss = sorted(set(a) & set(b))
    if not ss:
        return None
    busts = [sum(ok["%s|%s|o%d|s%d|%s" % (fmt, o, od, s, h)]["final_stacks"]["hero"] == 0 for o in opps for od in range(E.FORMATS[fmt]["n"]) for s in E.FORMATS[fmt]["seeds"] if "%s|%s|o%d|s%d|%s" % (fmt, o, od, s, h) in ok) for h in (B, BASE)]
    return {"n_seeds": len(ss), "build": ci([a[s] for s in ss]), "base": ci([b[s] for s in ss]), "diff": ci([a[s] - b[s] for s in ss]), "hero_busts_build_base": busts}


res = {}
for fmt in E.FORMATS:
    tabs = E.T3[:2] if fmt == "t3" else [(o,) for o in E.FC]
    res[fmt] = {"+".join(t): cell(fmt, ["+".join(t)]) for t in tabs}
    res[fmt]["pooled"] = cell(fmt, ["+".join(t) for t in tabs])
json.dump(res, open(E.OUT / ("compare_%s_vs_%s.json" % (B, BASE)), "w"), indent=1)
f = lambda t: "%+.1f [%+.0f,%+.0f]" % t
for fmt, d in res.items():
    print("==", fmt)
    for o, c in d.items():
        if c:
            print("  %-22s %s: %s | %s %s | diff %s | busts %s" % (o, B, f(c["build"]), BASE, f(c["base"]), f(c["diff"]), c["hero_busts_build_base"]))
