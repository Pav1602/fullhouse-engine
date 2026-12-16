"""make_jobs.py cf [--n N]   -> jobs_cf.json  (one forced-cautious re-run per sampled fatal hand + control re-runs)
make_jobs.py rules          -> jobs_rule_<which>_<info>.json (re-runs only for matches whose original path hits >= 1 veto; the rest are identical by construction)"""
import gzip, json, sys, random, glob
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
from rules import rule_eval
specs = {j["name"]: j["spec"] for j in json.load(open(BUST / "jobs_record.json"))}
what = sys.argv[1]
if what == "cf":
    rows = [json.loads(l) for l in open(BUST / "fatal.jsonl")]
    rows = [r for r in rows if r["cls"] != "no_decision" and r["a"] > 0]
    nmax = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 10 ** 9
    rng = random.Random(11); rows.sort(key=lambda r: r["hid"])
    pick = rows if len(rows) <= nmax else rng.sample(rows, nmax)
    jobs = []
    for r in pick:
        jobs.append({"name": "cf_%s_h%04d" % (r["mid"], r["hand"]), "spec": specs[r["mid"]],
                     "mode": {"force": {"hand_id": r["hid"], "k": r["k"], "expect_action": r["act"], "expect_stack": r["stack"]}}})
    ms = [json.loads(l) for l in open(BUST / "matches.jsonl")]
    rng2 = random.Random(3)
    for m in rng2.sample(ms, 24): jobs.append({"name": "ctl_" + m["mid"], "spec": specs[m["mid"]], "mode": {}})
    json.dump(jobs, open(BUST / "jobs_cf.json", "w")); print(len(rows), "eligible fatal hands;", len(pick), "forced +", 24, "control jobs")
elif what == "rules":
    fv = json.load(open(BUST / "fv.json")); fvj = {"by_seed": fv["by_seed"]}
    files = sorted(glob.glob(str(BUST / "raw/*.json.gz")))
    for which in "ab":
        for info in ("true", "bot"):
            jobs, first = [], {}
            for f in files:
                m = json.load(gzip.open(f)); tab = fv["by_seed"][str(m["seed"] % 2)]; hit = None
                for h in m["hands"]:
                    for d in h["dec"]:
                        r = rule_eval(d, which, info, tab, h["n"])
                        if r and r["veto"]: hit = (d["hid"], d["k"]); break
                    if hit: break
                if hit:
                    first[m["match_id"]] = hit
                    jobs.append({"name": "rule%s%s_%s" % (which, info, m["match_id"]), "spec": specs[m["match_id"]], "mode": {"rule": {"which": which, "info": info, "fv": fvj}}})
            json.dump(jobs, open(BUST / ("jobs_rule_%s_%s.json" % (which, info)), "w")); json.dump(first, open(BUST / ("first_veto_%s_%s.json" % (which, info)), "w"))
            print(which, info, len(jobs), "of", len(files), "matches touched")
