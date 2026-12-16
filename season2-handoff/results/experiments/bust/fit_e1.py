"""Generator of the E1 calibration table and the preflop population rates (E4), one per FITTING family, from the phase-2 records raw2/ (seeds 201-212, hero ev3g_debug, all cards known).
E1 rows: every post-flop hero decision with chips put in (call / bet / raise); target = hero's true equity vs the actual live hands at that point.
Output: e1_<fam>.json = {"shape": [8,3,4,5,2,6], "k": 8, "val": flat array of shrunk means (the table), "n": flat counts, "global": mean, "rows": n}, rates_<fam>.json.
Axes: made-hand class (8), street (3), opponent bets/raises this hand (<=1,2,3,4+), size band faced (none,<.4,<.8,<1.3,more/all-in), HU/multi-way, band of the bot's raw eq (none,<.2,<.4,<.6,<.8,>=.8).
Shrinkage chain (cell -> parent): drop eq band, multi-way, size, aggression, street, class, global; v = (sum + 8 v_parent)/(n + 8)."""
import gzip, json, glob, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
import est
rows = {"ghost": [], "house": []}; raws = {"ghost": [], "house": []}
for f in sorted(glob.glob(str(BUST / "raw2/*.json.gz"))):
    m = json.load(gzip.open(f)); fam = m["tag"]["family"]; raws[fam].append(m)
    for h in m["hands"]:
        for d in h["dec"]:
            if "e1key" in d and "p_true" in d: rows[fam].append((d["e1key"], d["p_true"]))
for fam in rows:
    val, N, g = est.fit_e1(rows[fam])
    json.dump({"shape": list(est.SHAPE), "k": 8, "val": [round(float(x), 5) for x in val.ravel()], "n": [int(x) for x in N.ravel()], "global": g, "rows": len(rows[fam]), "matches": len(raws[fam])}, open(BUST / ("e1_%s.json" % fam), "w"))
    rt = est.pf_rates(raws[fam]); json.dump(rt, open(BUST / ("rates_%s.json" % fam), "w"))
    print(fam, "matches", len(raws[fam]), "rows", len(rows[fam]), "cells filled", int((N > 0).sum()), "of", N.size, "global mean eq", round(g, 3), "rates", {k: (round(v, 3) if not isinstance(v, dict) else v) for k, v in rt.items()})
