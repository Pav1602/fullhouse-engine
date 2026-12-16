"""Part 4: fixed table = the five develop bots ranked highest in Part 3 (t02 is validation, excluded): t09_pressure, t08_tables, t03_rebuild, t01_theory, t06_equity. Seeds 301-324, six rotations, two hero arms (separate run ids)."""
import json
from pathlib import Path
T = ["t09_pressure", "t08_tables", "t03_rebuild", "t01_theory", "t06_equity"]
H = {"ev3g": "results/experiments/ev3/frozen/ev3g_debug", "base": "results/gate1/frozen/ev2g_debug"}
for a, hp in H.items():
    sp = []
    for s in range(301, 325):
        for rot in range(6):
            o = ["pool/forecast/" + n for n in T]
            sp.append({"bots": o[:rot] + [hp] + o[rot:], "ids": T[:rot] + ["hero"] + T[rot:], "seed": s, "match_id": "fp4_s%d_r%d" % (s, rot), "tag": {"seed": s, "rot": rot, "arm": a}})
    Path(__file__).with_name("specs_part4_%s.json" % a).write_text(json.dumps(sp))
