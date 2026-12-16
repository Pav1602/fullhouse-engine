"""Stage 1c/1d: base arm on the heads-up short starts. Run from S2: .venv/bin/python results/experiments/short/analyze_base.py [run_id]
Writes results/experiments/short/base_hu.json and base_hu.md (base_3h.* for run short_base_3h). BB/100 per hero hand PLAYED (comparable to the phase tables of the
full matches) and per nominal hand (200). Interval: bootstrap over (scenario, seed) clusters, ratio of sums, 5000 resamples."""
import json, random, sys, collections
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
rid = sys.argv[1] if len(sys.argv) > 1 else "short_base_hu"
TAG = "hu" if rid == "short_base_hu" else "3h"
recs = [json.loads(l) for l in open(S2 / "results/runs" / rid / "matches.jsonl")]
recs = [r for r in recs if r["status"] == "ok"]
assert all(not any(v for v in r["bot_errors"].values()) for r in recs), "bot errors"
FAM = lambda n: n.split("_")[3]
STK = lambda n: "/".join(n.split("_")[4:])

def boot(clusters, n=5000, seed=1):
    """clusters: list of (chips, hands, nominal). returns ratio of sums per 100 BB-hands with 95% CI, both bases"""
    rng = random.Random(seed)
    def est(cs):
        c = sum(x[0] for x in cs); h = sum(x[1] for x in cs); nom = sum(x[2] for x in cs)
        return (100.0 * c / h if h else float("nan")), 100.0 * c / nom
    pt = est(clusters)
    ps, ns = [], []
    for _ in range(n):
        e = est([clusters[rng.randrange(len(clusters))] for _ in clusters])
        ps.append(e[0]); ns.append(e[1])
    ps.sort(); ns.sort()
    q = lambda v, p: v[int(p * len(v))]
    return {"played": pt[0], "played_ci": [q(ps, .025), q(ps, .975)], "nominal": pt[1], "nominal_ci": [q(ns, .025), q(ns, .975)], "clusters": len(clusters)}

cl = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0]))   # key -> (scenario,seed) -> sums
for r in recs:
    t = r["spec"]["tag"]; h = t["hero"]
    c = cl[(t["scenario"])][(t["scenario"], t["seed"])]
    c[0] += r["chip_delta"][h] / 100.0; c[1] += r["n_hands_played"]; c[2] += r["spec"]["hands"]
def pool(keys):
    cs = []
    for k in keys:
        cs += [tuple(v) for v in cl[k].values()]
    return boot(cs)
scn = sorted(cl)
out = {"run": rid, "matches": len(recs), "by_scenario": {s: pool([s]) for s in scn}}
out["by_family"] = {f: pool([s for s in scn if FAM(s) == f]) for f in ("neutral", "tight", "loose", "aggressive", "reference")}
out["by_stacks"] = {k: pool([s for s in scn if STK(s) == k and FAM(s) != "reference"]) for k in sorted({STK(s) for s in scn})}
house = [s for s in scn if FAM(s) != "reference"]
out["house_pooled"] = pool(house)
out["reference_pooled"] = pool([s for s in scn if FAM(s) == "reference"])
# by family x stacks, house
out["by_family_stacks"] = {"%s %s" % (f, k): pool([s for s in scn if FAM(s) == f and STK(s) == k]) for f in ("neutral", "tight", "loose", "aggressive") for k in sorted({STK(s) for s in scn})}
# match length / ends
ends = collections.Counter()
for r in recs:
    t = r["spec"]["tag"]; ends["ended_early" if r["n_hands_played"] < r["spec"]["hands"] else "full_200"] += 1
    ends["hero_busted"] += int(r["final_stacks"][t["hero"]] == 0); ends["hero_won_all"] += int(r["final_stacks"][t["hero"]] == 60000)
out["ends"] = dict(ends)
# behaviour table (1d)
beh = collections.defaultdict(lambda: collections.Counter())
for r in recs:
    t = r["spec"]["tag"]; hero = t["hero"]
    for b, s in r["short_stats"].items():
        who = "base" if b == hero else "opp:" + FAM(t["scenario"])
        beh[who].update(s)
def pct(a, b): return None if not b else round(100.0 * a / b, 1)
rows = {}
for who, s in sorted(beh.items()):
    rows[who] = {"hands": s["hands"], "btn_raise%": pct(s["btn_raise"], s["btn_n"]), "btn_limp%": pct(s["btn_limp"], s["btn_n"]), "btn_fold%": pct(s["btn_fold"], s["btn_n"]),
                 "bb_vs_raise_n": s["bb_vs_raise_n"], "bb_fold%": pct(s["bb_fold"], s["bb_vs_raise_n"]), "bb_call%": pct(s["bb_call"], s["bb_vs_raise_n"]), "bb_reraise%": pct(s["bb_reraise"], s["bb_vs_raise_n"]),
                 "pfr_flop_n": s["pfr_flop_n"], "pfr_flop_bet%": pct(s["pfr_flop_bet"], s["pfr_flop_n"]),
                 "face_flop_n": s["face_flop_n"], "face_flop_fold%": pct(s["face_flop_fold"], s["face_flop_n"]), "face_flop_call%": pct(s["face_flop_call"], s["face_flop_n"]), "face_flop_raise%": pct(s["face_flop_raise"], s["face_flop_n"])}
out["behaviour"] = rows
(S2 / ("results/experiments/short/base_%s.json" % TAG)).write_text(json.dumps(out, indent=1))
f = lambda d: "%.1f [%.1f, %.1f]" % (d["played"], d["played_ci"][0], d["played_ci"][1])
g = lambda d: "%.1f [%.1f, %.1f]" % (d["nominal"], d["nominal_ci"][0], d["nominal_ci"][1])
L = ["# Base, heads-up short starts (%s, %d matches)" % (rid, len(recs)), "", "BB/100 per hero hand played [95% bootstrap over (scenario, seed) clusters]; nominal = per 200 hands", "",
     "| group | clusters | per hand played | per nominal hand |", "|---|---|---|---|"]
for name, d in [("house pooled", out["house_pooled"]), ("reference_bots", out["reference_pooled"])] + [("family " + k, v) for k, v in out["by_family"].items() if k != "reference"] + [("stacks " + k, v) for k, v in out["by_stacks"].items()]:
    L.append("| %s | %d | %s | %s |" % (name, d["clusters"], f(d), g(d)))
L += ["", "| family x stacks (BB, hero/opp) | per hand played |", "|---|---|"] + ["| %s | %s |" % (k, f(v)) for k, v in out["by_family_stacks"].items()]
L += ["", "ends: %s" % json.dumps(out["ends"]), "", "## Behaviour (heads-up hands)", ""]
cols = ["hands", "btn_raise%", "btn_limp%", "btn_fold%", "bb_vs_raise_n", "bb_fold%", "bb_call%", "bb_reraise%", "pfr_flop_n", "pfr_flop_bet%", "face_flop_n", "face_flop_fold%", "face_flop_call%", "face_flop_raise%"]
L += ["| who | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)] + ["| %s | %s |" % (w, " | ".join(str(r[c]) for c in cols)) for w, r in rows.items()]
(S2 / ("results/experiments/short/base_%s.md" % TAG)).write_text("\n".join(L) + "\n")
print("\n".join(L))
