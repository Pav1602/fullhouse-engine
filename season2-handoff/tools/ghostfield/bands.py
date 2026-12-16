"""Scouting rehearsal, Part 2: arm minus base by hundred-hand band, from existing paired runs (no new matches).
  .venv/bin/python -m tools.ghostfield.bands -> results/experiments/scouting/bands.json
Per band, BB/100 of an arm = sum of the hero's net chips / sum of hands dealt to the hero in that band (BB = 100 chips) over its matches, hero's hand i (0-based) is 'dealt' if
the hero still had chips (i < hand of its last chip change when it busted, else all hands played).  Arm minus base: same (scenario, seed, rotation) pairs, cluster = seed;
95% bootstrap over seeds (10,000), pooled ratios inside every resample.  'Before first bust': only hands before the first bust of ANY seat at that table (bust = cumulative
net <= -10,000), counted separately for every match of each arm.  Gap = band 4 minus band 1; ceiling = gap / 4 (400-hand match) or gap / 8 (800-hand match), i.e. only the
first hundred hands are lifted to the level of the last band.
Sources (hero = tag 'hero'):  ghost tables: results/experiments/shift/{ev2g,control}_s0 (ev2g_debug vs base_flags_off, 4 develop_ghost tables via the shift-0 mirror, seeds 1-10);
ghost tables 20 seeds: results/experiments/ghostfield/builds/{ev2,base} (ev2_debug); tough table: results/runs/rc_{ev2,base}[_ext]_develop_strong (seeds 1-48)."""
import gzip, json, os, random, statistics, sys
from collections import defaultdict
import numpy as np
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BANDS = [(0, 100), (100, 200), (200, 300), (300, 400)]
START = 10000


def gz(p):
    return [json.loads(l) for l in gzip.open(os.path.join(S2, p), "rt")]


def jl(p):
    return [json.loads(l) for l in open(os.path.join(S2, p))]


def keyer(r):
    t = r["spec"]["tag"]
    return (t.get("scenario", t.get("table")), t["seed"], t["rot"])


def prep(r):
    h = r["spec"]["tag"]["hero"]
    pn = {b: np.array(v, float) for b, v in r["per_hand_net"].items()}
    n = len(pn[h])
    alive_final = r["final_stacks"].get(h, 0) > 0
    nz = np.nonzero(pn[h])[0]
    dealt = n if alive_final else (int(nz[-1]) + 1 if len(nz) else 0)
    fb = n
    for b, v in pn.items():
        c = np.nonzero(np.cumsum(v) <= -START)[0]
        if len(c):
            fb = min(fb, int(c[0]))
    alive_at = []
    for lo, hi in BANDS:
        alive_at.append(sum(1 for b, v in pn.items() if lo < len(v) and np.cumsum(v)[lo - 1 if lo else 0] > -START or lo == 0))
    return {"net": pn[h], "dealt": dealt, "fb": fb, "alive": alive_at, "n": n}


def band_stats(P, first_bust):
    out = []
    for lo, hi in BANDS:
        net = hands = 0.0
        for p in P:
            end = min(p["dealt"], hi, p["fb"] if first_bust else 10 ** 9)
            if end > lo:
                net += p["net"][lo:end].sum(); hands += end - lo
        out.append((net, hands))
    return out


def analyse(A, B, name, nboot=10000):
    a = {keyer(r): r for r in A if r["status"] == "ok"}
    b = {keyer(r): r for r in B if r["status"] == "ok"}
    ks = sorted(set(a) & set(b), key=str)
    seeds = sorted({k[1] for k in ks})
    PA = defaultdict(list); PB = defaultdict(list)
    for k in ks:
        PA[k[1]].append(prep(a[k])); PB[k[1]].append(prep(b[k]))
    res = {"name": name, "pairs": len(ks), "seeds": len(seeds)}
    rng = random.Random(5)
    for fb in (False, True):
        per = {s: (band_stats(PA[s], fb), band_stats(PB[s], fb)) for s in seeds}

        def est(ss):
            ra = [sum(per[s][0][j][0] for s in ss) / max(1.0, sum(per[s][0][j][1] for s in ss)) for j in range(4)]
            rb = [sum(per[s][1][j][0] for s in ss) / max(1.0, sum(per[s][1][j][1] for s in ss)) for j in range(4)]
            d = [x - y for x, y in zip(ra, rb)]
            return ra, rb, d, d[3] - d[0]
        ra, rb, d, gap = est(seeds)
        bs = [est([seeds[rng.randrange(len(seeds))] for _ in seeds]) for _ in range(nboot)]
        ci = lambda xs: [float(np.percentile(xs, 2.5)), float(np.percentile(xs, 97.5))]
        res["before_first_bust" if fb else "all_hands"] = {
            "arm": ra, "base": rb, "diff": d, "diff_ci": [ci([x[2][j] for x in bs]) for j in range(4)], "gap_b4_minus_b1": gap, "gap_ci": ci([x[3] for x in bs]),
            "ceiling_400": gap / 4, "ceiling_400_ci": [c / 4 for c in ci([x[3] for x in bs])], "ceiling_800": gap / 8, "ceiling_800_ci": [c / 8 for c in ci([x[3] for x in bs])],
            "hands_dealt_per_match_band_arm": [sum(per[s][0][j][1] for s in seeds) / len(ks) for j in range(4)],
            "hands_dealt_per_match_band_base": [sum(per[s][1][j][1] for s in seeds) / len(ks) for j in range(4)]}
    res["players_alive_at_band_start_arm"] = [float(np.mean([p["alive"][j] for s in seeds for p in PA[s]])) for j in range(4)]
    res["hero_bust_arm_base"] = [float(np.mean([p["dealt"] < p["n"] or p["n"] < 400 for s in seeds for p in PA[s]])), float(np.mean([p["dealt"] < p["n"] or p["n"] < 400 for s in seeds for p in PB[s]]))]
    res["matches_ended_early_arm"] = float(np.mean([p["n"] < 400 for s in seeds for p in PA[s]]))
    return res


def main():
    out = {}
    out["ghost_ev2g_s0"] = analyse(gz("results/experiments/shift/ev2g_s0/matches.jsonl.gz"), gz("results/experiments/shift/control_s0/matches.jsonl.gz"), "ev2g_debug minus base_flags_off, develop_ghost tables (shift-0 mirror), seeds 1-10")
    out["ghost_ev2_20"] = analyse(gz("results/experiments/ghostfield/builds/ev2/matches.jsonl.gz"), [r for r in gz("results/experiments/ghostfield/builds/base/matches.jsonl.gz")], "ev2_debug minus base_flags_off, develop_ghost tables, seeds 1-20")
    A = jl("results/runs/rc_ev2_develop_strong/matches.jsonl") + jl("results/runs/rc_ev2_ext_develop_strong/matches.jsonl")
    B = jl("results/runs/rc_base_develop_strong/matches.jsonl") + jl("results/runs/rc_base_ext_develop_strong/matches.jsonl")
    out["tough_ev2"] = analyse(A, B, "ev2 minus base_flags_off, develop_strong (real entries), seeds 1-48")
    json.dump(out, open(os.path.join(S2, "results/experiments/scouting/bands.json"), "w"), indent=1)
    f = lambda v: "%+.1f" % v
    for k, r in out.items():
        print(k, r["name"], r["pairs"], "pairs", r["seeds"], "seeds; alive at band start", [round(x, 2) for x in r["players_alive_at_band_start_arm"]], "early-ended", round(r["matches_ended_early_arm"], 2))
        for m in ("all_hands", "before_first_bust"):
            x = r[m]
            print("  ", m, "arm", [round(v, 1) for v in x["arm"]], "base", [round(v, 1) for v in x["base"]])
            print("     diff", " | ".join("%s [%s,%s]" % (f(x["diff"][j]), f(x["diff_ci"][j][0]), f(x["diff_ci"][j][1])) for j in range(4)))
            print("     gap %s [%s,%s]  ceiling400 %s [%s,%s]  ceiling800 %s [%s,%s]  hands/match arm %s" % (f(x["gap_b4_minus_b1"]), f(x["gap_ci"][0]), f(x["gap_ci"][1]), f(x["ceiling_400"]), f(x["ceiling_400_ci"][0]), f(x["ceiling_400_ci"][1]), f(x["ceiling_800"]), f(x["ceiling_800_ci"][0]), f(x["ceiling_800_ci"][1]), [round(v) for v in x["hands_dealt_per_match_band_arm"]]))


if __name__ == "__main__":
    main()
