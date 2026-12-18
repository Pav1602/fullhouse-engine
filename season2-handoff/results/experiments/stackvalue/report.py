"""Print the tables for the note from bc_<build>.json.  nice -n 19 ../../../.venv/bin/python report.py [build_suffix]"""
import json, sys
from pathlib import Path
import common as C
HERE = Path(__file__).resolve().parent
tag = sys.argv[1] if len(sys.argv) > 1 else "ev8b"
d = json.load(open(HERE / ("bc_%s.json" % tag)))
f = lambda v, p=2: "%.*f [%.*f, %.*f]" % (p, v[0], p, v[1], p, v[2])
for fld in C.FIELDS:
    x = d[fld]; print("\n##", fld, x["n_matches"], "matches"); cv = x["cv"]
    print("CV rmse(BB) chips %.0f const %.0f binned %.0f gbm %.0f ; R2(V) gbm %.3f const %.3f binned %.3f ; states %d" % (cv["chips"]["rmse"], cv["const_rate"]["rmse"], cv["binned"]["rmse"], cv["gbm"]["rmse"], cv["r2_V_gbm"], cv["r2_V_const_rate"], cv["r2_V_binned"], cv["n_states"]))
    print("calib(pred,obs V):", " ".join("%d/%d" % (round(a), round(b)) for a, b in cv["calibration_decile"]))
    for b in ("1-50", "51-150", "151-400"):
        q = x["q"][b]
        print(b, "V", f(q["V"], 0), "KO", f(q["ko"], 1), "| cover.25", f(q["be_cover0.25"]), "cover.5", f(q["be_cover0.5"]), "allin", f(q["be_allin"]), "| full-stack: c.25", f(q["be_cover0.25_full"]), "c.5", f(q["be_cover0.5_full"]), "allin", f(q["be_allin_full"]), "n3", "%.2f" % q["frac_n3"][0])
