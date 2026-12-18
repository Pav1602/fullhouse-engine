"""T3: reset mode, ev8t minus ev8b, rival develop field, seeds 1501-1508, six rotations. Stored ev8b arm results/runs/reset_rival_ev8b (+_retry1), ev8t arm results/runs/reset_rival_ev8t.
Level = BB/100 = hero chips per 400-hand match / 400, mean of the six rotations per seed; difference paired by (seed, rotation) (same decks); 95% interval = t over the 8 seeds (bootstrap shown too)."""
import json, math, random, statistics as st
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]
def load(name):
    best = {}
    for suf in ("", "_retry1"):
        p = S2 / "results/runs" / ("reset_rival_%s%s" % (name, suf)) / "matches.jsonl"
        if not p.exists(): continue
        for l in p.read_text().splitlines():
            r = json.loads(l); t = r["spec"]["tag"]; k = (t["seed"], t["rot"]); bad = r["status"] != "ok" or any(r["bot_errors"].values())
            if t["seed"] <= 1508 and (k not in best or (best[k][1] and not bad)): best[k] = (r, bad)
    return best
A, B = load("ev8b"), load("ev8t")
keys = sorted(set(A) & set(B)); seeds = sorted({k[0] for k in keys})
assert len(keys) == 48 and all(not A[k][1] and not B[k][1] for k in keys), (len(keys), sum(A[k][1] or B[k][1] for k in keys))
lv = lambda D, s: st.fmean(D[(s, r)][0]["chip_delta"]["hero"] / 400 for r in range(6))
a = [lv(A, s) for s in seeds]; b = [lv(B, s) for s in seeds]; d = [y - x for x, y in zip(a, b)]
T = {7: 2.365}
def ci(v): m = st.fmean(v); se = st.stdev(v) / math.sqrt(len(v)); return m, m - T[len(v) - 1] * se, m + T[len(v) - 1] * se
rng = random.Random(7); bs = sorted(st.fmean(d[rng.randrange(8)] for _ in range(8)) for _ in range(10000))
rot = {r: st.fmean(B[(s, r)][0]["chip_delta"]["hero"] / 400 - A[(s, r)][0]["chip_delta"]["hero"] / 400 for s in seeds) for r in range(6)}
out = {"seeds": seeds, "matches_per_arm": len(keys), "ev8b_level": ci(a), "ev8t_level": ci(b), "paired_diff_ev8t_minus_ev8b": ci(d), "boot95": (bs[250], bs[9749]),
       "per_seed_diff": [round(x, 2) for x in d], "per_rotation_diff": {str(k): round(v, 2) for k, v in rot.items()}, "worst_seed_diff": min(d), "worst_rotation_diff": min(rot.values()),
       "bust_free_note": "reset mode: nobody busts"}
print(json.dumps(out, indent=1)); (Path(__file__).parent / "t3_report.json").write_text(json.dumps(out, indent=1))
