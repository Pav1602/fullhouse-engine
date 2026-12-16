"""Pre-screen and job lists for the phase-2 pricing. Matches whose original path (seeds 201-206) meets no veto are identical by construction and are not re-run.
Direction: a match of family F uses the E1 table and preflop rates fitted on the OTHER family's records; the FV margin is the by-seed-parity one of phase 1."""
import gzip, json, sys, glob
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
import est, rules2
VARIANTS = {"a_true": {"a": "true"}, "b_true": {"b": "true"}, "c_true": {"c": "true"}, "abc_true": {"a": "true", "b": "true", "c": "true"},
            "a_E1": {"a": "E1"}, "b_E1": {"b": "E1"}, "a_E2": {"a": "E2"}, "b_E2": {"b": "E2"}, "a_E3": {"a": "E3"}, "b_E3": {"b": "E3"}, "c_E4": {"c": "E4"},
            "abc_E1": {"a": "E1", "b": "E1", "c": "E4"}, "abc_E3": {"a": "E3", "b": "E3", "c": "E4"}, "abc_E2": {"a": "E2", "b": "E2", "c": "E4"}}
OTHER = {"ghost": "house", "house": "ghost"}
specs = {j["name"]: j["spec"] for j in json.load(open(BUST / "jobs_record2.json"))}
fv = json.load(open(BUST / "fv.json")); FV = {"by_seed": fv["by_seed"]}
E1 = {f: json.load(open(BUST / ("e1_%s.json" % f))) for f in ("ghost", "house")}; RT = {f: json.load(open(BUST / ("rates_%s.json" % f))) for f in ("ghost", "house")}
tabs = {"fv": FV, "e1": {fam: E1[OTHER[fam]]["val"] for fam in E1}, "rates": {fam: RT[OTHER[fam]] for fam in RT}}
arr = {fam: np.array(tabs["e1"][fam]).reshape(est.SHAPE) for fam in E1}
files = sorted(glob.glob(str(BUST / "raw2/*.json.gz")))
ms = []
for f in files:
    m = json.load(gzip.open(f))
    if m["seed"] <= 206: ms.append(m)
if __name__ == "__main__":
    for name, rules in VARIANTS.items():
        jobs, first = [], {}
        for m in ms:
            fam = m["tag"]["family"]; fvt = fv["by_seed"][str(m["seed"] % 2)]; hit = None
            for h in m["hands"]:
                for d in h["dec"]:
                    for which, e in rules.items():
                        r = rules2.eval_rule(d, which, e, fvt, arr[fam], RT[OTHER[fam]], h["n"])
                        if r:
                            if r["veto"]: hit = (d["hid"], d["k"])
                            break
                    if hit: break
                if hit: break
            if hit:
                first[m["match_id"]] = hit
                jobs.append({"name": "%s__%s" % (name, m["match_id"]), "spec": specs[m["match_id"]], "mode": {"rules": rules, "tabs": tabs}})
        json.dump(jobs, open(BUST / ("jobs2_%s.json" % name), "w")); json.dump(first, open(BUST / ("first2_%s.json" % name), "w"))
        print(name, len(jobs), "of", len(ms), "matches touched")
