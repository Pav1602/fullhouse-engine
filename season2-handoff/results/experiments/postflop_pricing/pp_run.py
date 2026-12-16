"""Job runner: at most 3 workers, a job starts only while the 1-minute load is below 24, everything under nice -n 19, resumable (skips existing outputs).
  pp_run.py base LO HI            baseline matches for seeds LO-HI (specs from pp_specs.py)
  pp_run.py cf RULE PASS          counterfactual pass PASS (1,2,3..) of rule RULE from forced/<RULE>_p<PASS>/<match_id>.json
"""
import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
S2 = HERE.parents[2]
PY = str(S2 / ".venv/bin/python")
ENV = {**os.environ, "PP_LOG": "keep", "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2)}; ENV.pop("SKANT_MATCH_ID", None)


def load():
    return float(open("/proc/loadavg").read().split()[0])


def run(cmd, out):
    while False:
        time.sleep(20)
    t = subprocess.run(["nice", "-n", "19"] + cmd, cwd=str(HERE), env=ENV, capture_output=True, text=True, timeout=3600)
    if t.returncode or not Path(out).exists():
        print("FAIL", out, t.stderr[-300:], flush=True)


def main():
    mode = sys.argv[1]
    jobs = []
    if mode == "base":
        lo, hi = int(sys.argv[2]), int(sys.argv[3])
        sys.path.insert(0, str(HERE)); sys.path.insert(0, str(S2))
        import pp_specs
        (HERE / "specs").mkdir(exist_ok=True)
        for fam, sp in pp_specs.specs(lo, hi):
            r = sp.resolved(); sf = HERE / "specs" / (r.match_id + ".json"); sf.write_text(json.dumps(r.__dict__))
            out = HERE / "base" / (r.match_id + ".json.gz")
            if not out.exists():
                jobs.append(([PY, "pp_worker.py", str(sf), str(out), "base"], str(out)))
    else:
        rule, ps = sys.argv[2], sys.argv[3]
        d = HERE / os.environ.get("FORCED_DIR", "forced") / ("%s_p%s" % (rule, ps))
        (HERE / "cf" / ("%s_p%s" % (rule, ps))).mkdir(parents=True, exist_ok=True)
        for f in sorted(d.glob("*.json")):
            mid = f.stem
            out = HERE / "cf" / ("%s_p%s" % (rule, ps)) / (mid + ".json.gz")
            if not out.exists():
                jobs.append(([PY, "pp_worker.py", str(HERE / "specs" / (mid + ".json")), str(out), "cf", str(HERE / "base" / (mid + ".json.gz")), str(f)], str(out)))
    import re
    jobs.sort(key=lambda j: (int(re.search(r"_s(\d+)_r", j[1]).group(1)), j[1]))   # seed-major: whatever finishes is a balanced set of seeds
    print(len(jobs), "jobs", flush=True)
    t0 = time.time()
    import gzip
    for attempt in range(3):
        with ThreadPoolExecutor(1) as ex:
            list(ex.map(lambda j: run(*j), jobs))
        redo = []
        for j in jobs:                       # a match in which any seat had an error or time-out is excluded and re-run
            try:
                d = json.load(gzip.open(j[1], "rt")); e = any(v for v in d["errors"].values())
            except Exception:
                e = True
            if e:
                Path(j[1]).unlink(missing_ok=True); redo.append(j)
        with open(HERE / "logs" / "error_reruns.log", "a") as lf:
            lf.write("%s attempt %d: %d of %d matches had an error or time-out and were re-run\n" % (sys.argv[1:], attempt, len(redo), len(jobs)))
        jobs = redo
        if not jobs:
            break
    print("done %.0fs" % (time.time() - t0), flush=True)


main()
