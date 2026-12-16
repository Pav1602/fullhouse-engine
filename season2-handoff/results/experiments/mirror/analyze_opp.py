"""Opponent-side counters of the five ev2g_debug in the 5-seed re-runs (O_* runs). From season2-handoff/: .venv/bin/python results/experiments/mirror/analyze_opp.py"""
import json, statistics, sys
from pathlib import Path
src = open(Path(__file__).with_name("analyze.py")).read().replace("\nmain()\n", "\n")
g = {"__file__": str(Path(__file__).with_name("analyze.py"))}; exec(compile(src, "a", "exec"), g)
out = {}
for h in ["atlas_reraise_debug", "atlas_fourbet_debug", "defender_raise"]:
    recs = g["load"]("O_" + h); assert recs and g["check"](recs, 30) == 0
    hero = lambda r: r["spec"]["tag"]["hero"]
    who = lambda b, r: b.startswith("ev2g_debug")
    row = {}
    for kind in ("rr", "steal"):
        row[kind] = [g["band_rate"](recs, kind, lo, hi, who) for lo, hi in ((0, 100), (300, 400))]
    # opponents' decisions facing the hero's lone open (rung-one rows whose opener is the hero)
    rows = [p for r, p in g["ev_rows"](recs, who) if p.get("kind") != "steal" and p.get("opener") == hero(r)]
    row["lone_open_by_hero"] = {"n": len(rows), "opp_fold": statistics.fmean(p["our"] == "fold" for p in rows) if rows else None}
    out[h] = row
    print(h, json.dumps(row, default=str))
json.dump(out, open(Path(__file__).with_name("summary_opp.json"), "w"), indent=1, default=str)
