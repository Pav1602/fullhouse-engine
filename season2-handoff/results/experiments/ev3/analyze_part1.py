"""Part 1 bars. From season2-handoff/: .venv/bin/python results/experiments/ev3/analyze_part1.py  -> stdout + results/experiments/ev3/part1_summary.json
ev3s_debug minus ev2g_debug (both heroes with id "hero", identical match ids and seeds), BB/100 = hero chips / 400 hands / 100; cluster = (table, seed), mean over 6 rotations;
95% bootstrap (10,000) over clusters. Firings per 100 hero hands: rows of kind steal with fired, hand_num in [lo, hi), hero hands = hands in which the hero had chips."""
import json, sys
sys.path.insert(0, "results/experiments/ev3")
from lib3 import *
SETS = {"S1": ("P1A", {"develop_mirror_ev2g"}), "S2": ("P1A", {"develop_mirror_atlas_reraise"}),
        "S3a": ("P1B", {"develop_ghost_field", "develop_ghost_loose", "develop_ghost_tight", "develop_ghost_aggressive"}),
        "S3b": ("P1C", {"develop_one_neutral", "develop_one_tight", "develop_one_loose", "develop_one_aggressive", "develop_mixed", "reference_bots"})}
BARS = {"S1": lambda t: t[0] >= 3 and t[1] > 0, "S2": lambda t: t[0] >= -2, "S3a": lambda t: t[0] >= -1.5, "S3b": lambda t: t[0] >= -1.5}
BASE, NEW = sys.argv[1] if len(sys.argv) > 1 else "base_", sys.argv[2] if len(sys.argv) > 2 else "s_"
out = {}
print("| set | tables | new - ev2g [95%] | bar | verdict | level ev2g -> new | bust ev2g -> new |\n|---|---|---|---|---|---|---|")
for k, (arm, tabs) in SETS.items():
    A, B = load(NEW + arm), load(BASE + arm)
    if A is None or B is None:
        print("|", k, "not run |"); continue
    assert check(A) + check(B) == 0
    d = paired(A, B, tabs)
    ok = BARS[k](d)
    out[k] = {"diff": d, "pass": bool(ok), "level_base": level(B, tabs), "level_new": level(A, tabs), "bust_base": bust(B, tabs), "bust_new": bust(A, tabs)}
    print("| %s | %s | %s | %s | %s | %s -> %s | %.3f -> %.3f |" % (k, ",".join(sorted(t.replace("develop_", "") for t in tabs)), ci(d), {"S1": ">= +3, lower > 0", "S2": ">= -2", "S3a": ">= -1.5", "S3b": ">= -1.5"}[k],
                                                                    "PASS" if ok else "FAIL", f1(level(B, tabs)[0]), f1(level(A, tabs)[0]), bust(B, tabs), bust(A, tabs)))
print("\nSteal firings per 100 hero hands (fired / opportunities where the rule was evaluated), hands 1-100 and 301-400; ev2g -> new")
print("| table | ev2g 1-100 | new 1-100 | ev2g 301-400 | new 301-400 |\n|---|---|---|---|---|")
fr = {}
for k, (arm, tabs) in SETS.items():
    A, B = load(NEW + arm), load(BASE + arm)
    if A is None or B is None: continue
    groups = [(t, {t}) for t in sorted(tabs)] if k in ("S1", "S2") else [(k + " pooled", tabs)] + [(t, {t}) for t in sorted(tabs)]
    for lab, T in groups:
        cells = []
        for recs in (B, A):
            for lo, hi in ((0, 100), (300, 400)):
                rate, n, hh = band_rate(recs, "steal", lo, hi, T)
                cells.append((rate, n, hh))
        order = [0, 2, 1, 3]
        fr[lab] = [cells[i] for i in order]
        print("| %s | %s |" % (lab, " | ".join("%.2f (%d/%d)" % cells[i] for i in order)))
out["firings"] = fr
json.dump(out, open("results/experiments/ev3/part1_summary.json", "w"), indent=1, default=str)
