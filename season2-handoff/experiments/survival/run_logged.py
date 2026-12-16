"""Re-run, with full logging, seeds LO-HI x 6 rotations x tables 0-5 (5 develop house + reference_bots) for hero arms base_flags_off and ev2.
Specs are the stored ones (results/runs/ev2_base, ev2_ev2) with the ev2_debug bot dir swapped for bots/variants/ev2 (ids kept: the seed shim seeds by bot id).
Usage: run_logged.py LO HI [workers=3]   Output: results/experiments/survival/raw/<arm>__<match_id>__t<table>.json.gz (resumable). nice -n 10, subprocess mode."""
import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
LO, HI = int(sys.argv[1]), int(sys.argv[2]); W = min(3, int(sys.argv[3])) if len(sys.argv) > 3 else 3
raw = S2 / "results/experiments/survival/raw"; specs_dir = S2 / "results/experiments/survival/specs"
jobs = []
for run, arm in (("ev2_base", "base"), ("ev2_ev2", "ev2")):
    for line in open(S2 / "results/runs" / run / "matches.jsonl"):
        r = json.loads(line); sp = r["spec"]; t = sp["tag"]
        if r["status"] != "ok" or t["table"] > 5 or not (LO <= t["seed"] <= HI): continue
        assert not any("validate_" in b or "sealed" in b for b in sp["bots"])
        if arm == "ev2":
            sp["bots"] = [b.replace("variants/ev2_debug", "variants/ev2") for b in sp["bots"]]
            assert any(b.endswith("variants/ev2") for b in sp["bots"])
        name = "%s__%s__t%d" % (arm, sp["match_id"], t["table"])
        jobs.append((name, sp))
print(len(jobs), "matches", file=sys.stderr)
env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2)}; env.pop("SKANT_MATCH_ID", None)
def go(j):
    name, sp = j; out = raw / (name + ".json.gz")
    if out.exists(): return
    p = specs_dir / (name + ".json"); p.write_text(json.dumps(sp))
    q = subprocess.run(["nice", "-n", "10", sys.executable, str(S2 / "experiments/survival/worker.py"), str(p), str(out)], cwd=str(S2), env=env,
                       capture_output=True, text=True, timeout=3600)
    if q.returncode: print("FAIL", name, q.stderr[-400:], file=sys.stderr)
t0 = time.time()
with ThreadPoolExecutor(W) as ex: list(ex.map(go, jobs))
print("done %.0fs" % (time.time() - t0), file=sys.stderr)
