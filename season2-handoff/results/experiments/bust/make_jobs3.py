"""Pre-screen and job lists for the addendum variants (own-bet rule d, estimators E1c / E5, combinations), from the phase-2 re-records raw3/ (seeds 201-206 with E5 cells).  Edit VARIANTS3 and re-run: existing job files are rewritten, finished outputs are kept by the driver."""
import gzip, json, sys, glob
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
import est, rules3
NEW = {   # priced with and without the survival margin
    "d_true_check": ({"d": "true"}, "check"), "d_true_cut": ({"d": "true"}, "cut"),
    "d_bot_check": ({"d": "bot"}, "check"), "d_bot_cut": ({"d": "bot"}, "cut"),
    "d_E1c_check": ({"d": "E1c"}, "check"), "d_E1c_cut": ({"d": "E1c"}, "cut"),
    "d_E3c_check": ({"d": "E3c"}, "check"), "d_E3c_cut": ({"d": "E3c"}, "cut"),
    "a_E5": ({"a": "E5"}, "check"), "b_E5": ({"b": "E5"}, "check"),
}
OLD_NM = {   # already priced with the margin (rules2); priced here without it
    "a_true": {"a": "true"}, "b_true": {"b": "true"}, "c_true": {"c": "true"}, "abc_true": {"a": "true", "b": "true", "c": "true"},
    "a_bot": {"a": "bot"}, "b_bot": {"b": "bot"},
    "a_E1": {"a": "E1"}, "b_E1": {"b": "E1"}, "a_E2": {"a": "E2"}, "b_E2": {"b": "E2"}, "a_E3": {"a": "E3"}, "b_E3": {"b": "E3"}, "c_E4": {"c": "E4"},
    "abc_E1": {"a": "E1", "b": "E1", "c": "E4"}, "abc_E2": {"a": "E2", "b": "E2", "c": "E4"}, "abc_E3": {"a": "E3", "b": "E3", "c": "E4"},
}
VARIANTS3 = {}
for k, (r, alt) in NEW.items():
    VARIANTS3[k] = (r, alt, True); VARIANTS3[k + "_nm"] = (r, alt, False)
for k, r in OLD_NM.items(): VARIANTS3[k + "_nm"] = (r, "check", False)
PRUNE = {'d_bot_cut','d_bot_cut_nm','d_E3c_cut','d_E3c_cut_nm','d_true_cut_nm','d_E1c_cut_nm','a_bot_nm','a_true_nm','b_true_nm','c_true_nm'}
for k in PRUNE: VARIANTS3.pop(k, None)
EXTRA = Path(__file__).resolve().parent / "variants3_extra.json"
if EXTRA.exists():
    for k, v in json.load(open(EXTRA)).items(): VARIANTS3[k] = (v[0], v[1], v[2])
OTHER = {"ghost": "house", "house": "ghost"}
specs = {j["name"]: j["spec"] for j in json.load(open(BUST / "jobs_record2.json"))}
fv = json.load(open(BUST / "fv.json")); FV = {"by_seed": fv["by_seed"]}
ld = lambda n, f: json.load(open(BUST / ("%s_%s.json" % (n, f))))
E1 = {f: ld("e1", f) for f in OTHER}; E1C = {f: ld("e1c", f) for f in OTHER}; RT = {f: ld("rates", f) for f in OTHER}; E5 = {f: ld("e5", f) for f in OTHER}
tabs = {"fv": FV, "e1": {f: E1[OTHER[f]]["val"] for f in OTHER}, "e1c": {f: E1C[OTHER[f]]["val"] for f in OTHER}, "rates": {f: RT[OTHER[f]] for f in OTHER},
        "e5": {"val": {f: E5[OTHER[f]]["val"] for f in OTHER}, "pop": {f: E5[OTHER[f]]["pop"] for f in OTHER}}}
arr = {f: np.array(tabs["e1"][f]).reshape(est.SHAPE) for f in OTHER}; arrc = {f: np.array(tabs["e1c"][f]).reshape(est.SHAPE) for f in OTHER}
arr5 = {f: np.array(tabs["e5"]["val"][f]).reshape(3, 4, 4, 10) for f in OTHER}
ms = []
for f in sorted(glob.glob(str(BUST / "raw3/*.json.gz"))):
    m = json.load(gzip.open(f)); ms.append(m)
ORDER = ("a", "b", "b2", "c", "d")
def first_veto(m, rules, margin=True):
    fam = m["tag"]["family"]; fvt = fv["by_seed"][str(m["seed"] % 2)]
    for h in m["hands"]:
        for d in h["dec"]:
            for which in ORDER:
                if which not in rules: continue
                r = rules3.eval_rule(d, which, rules[which], fvt, arr[fam], RT[OTHER[fam]], h["n"], arrc[fam], arr5[fam], margin)
                if r:
                    if r["veto"]: return (d["hid"], d["k"])
                    break
    return None
if __name__ == "__main__":
    for name, (rules, alt, margin) in VARIANTS3.items():
        jobs, first = [], {}
        for m in ms:
            hit = first_veto(m, rules, margin)
            if hit:
                first[m["match_id"]] = hit
                jobs.append({"name": "%s__%s" % (name, m["match_id"]), "spec": specs[m["match_id"]], "mode": {"rules": rules, "alt": alt, "margin": margin, "tabs": tabs}})
        json.dump(jobs, open(BUST / ("jobs3_%s.json" % name), "w")); json.dump(first, open(BUST / ("first3_%s.json" % name), "w"))
        print(name, len(jobs), "of", len(ms), "matches touched")
