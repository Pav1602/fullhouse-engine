"""Task A: reproduce the earlier survival-margin figures (forecast/autopsy/f1_value.py e*, hero ev3g) without rewriting its outputs.
  cd season2-handoff && nice -n 19 .venv/bin/python results/experiments/stackvalue/a_reproduce.py   -> a_reproduce.json
Method (f1_value.py): V = mean final stack (BB) of hero among matches where, in the hand band, hero had a stack in the band (first entry per match per cell);
e* = V(stack band s)/V(stack band 2s) = break-even equity of an all-in for s against a cover; bootstrap 400 over matches."""
import importlib.util, json, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("f1v", S2 / "results/experiments/forecast/autopsy/f1_value.py")
f1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(f1)
R = f1.R
P = {k: f1.load_matches(R / ("%s/matches.jsonl.gz" % d)) for k, d in (("fp2", "fp2_ev3g"), ("fp4", "fp4_ev3g"))}
P["real"] = f1.load_matches(S2 / "results/experiments/realcode2/ev3g_dbg_develop_strong/matches.jsonl.gz")
hero = lambda b: b == "hero"
out = {}
for name, M in (("fp2", P["fp2"]), ("fp4", P["fp4"]), ("fp2+fp4 (rival forecast fields)", P["fp2"] + P["fp4"]), ("real tough table, ev3g", P["real"])):
    V = f1.Val(M, hero)
    out[name] = {"n_matches": len(M)}
    for hb in ("0-49", "50-99", "100-149"):
        out[name][hb] = {"s50": V.estar(hb, "25-60", "90-110"), "s100": V.estar(hb, "90-110", "160-250"),
                         "n_cells": [V.cnt((hb, "90-110", None)), V.cnt((hb, "160-250", None))]}
    print(name, len(M), json.dumps(out[name]))
json.dump(out, open(Path(__file__).parent / "a_reproduce.json", "w"), indent=1)
