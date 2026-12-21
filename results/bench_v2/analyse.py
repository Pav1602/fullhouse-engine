"""SE of the paired difference under official vs stable dealing + card pairing from the same runs."""
import json, statistics, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
from bench import pairing

SUF = sys.argv[1] if len(sys.argv) > 1 else ""      # "" = 10 seeds, "40" = supplementary 40 seeds
out = {}
for mode in ("official", "stable"):
    rep = json.load(open(S2 / "results/bench_v2" / (mode + SUF) / "compare.json"))
    recs = pairing.load(S2 / "results/runs" / ("v2_measure" + SUF + "_" + mode) / "matches.jsonl")
    o = rep["overall"]
    d = rep["paired_match_diffs_chips"]            # per (table/seed/rot): A - B chips, 400 hands
    v = list(d.values())
    # cluster = seed: mean over 6 rotations of (A-B)/hands
    cl = {}
    for k, x in d.items():
        t, s, r = k.split("/")
        cl.setdefault(s, []).append(x / 400.0)
    cv = [statistics.fmean(x) for x in cl.values()]
    pr = pairing.pairing(recs, 400, stable=(mode == "stable"))
    out[mode] = {"n_matches": rep["n_matches"], "n_failed": rep["n_failed"], "A_bb100": o["A_bb100"], "B_bb100": o["B_bb100"],
                 "diff_bb100": o["diff_bb100"], "diff_ci95": o["diff_ci95"],
                 "SE_diff_bb100_over_seed_clusters": statistics.stdev(cv) / len(cv) ** 0.5,
                 "SE_diff_bb100_over_60_pairs": statistics.stdev([x / 400.0 for x in v]) / len(v) ** 0.5,
                 "sd_pair_diff_chips": statistics.stdev(v),
                 "pairing_overall": pr["overall"], "same_board_and_hero_among_both_played": pr["same_board_and_hero_cards_among_hands_both_played"],
                 "errors": {k: (b["errors"], b["timeouts"]) for k, b in rep["bots"].items() if b["errors"] or b["timeouts"]},
                 "bust_rate": {k: round(b["bust_rate"], 3) for k, b in rep["bots"].items()}}
for key in ("SE_diff_bb100_over_seed_clusters", "SE_diff_bb100_over_60_pairs"):
    out["ratio_" + key] = {"SE_official/SE_stable": out["official"][key] / out["stable"][key],
                           "hands_needed_official/stable (=ratio^2)": (out["official"][key] / out["stable"][key]) ** 2}
Path(S2 / ("results/bench_v2/measure%s_summary.json" % SUF)).write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
