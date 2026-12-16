"""Re-run the first N seeds x 6 rotations of develop_* and reference_bots from the base400 specs (exact same MatchSpec).
Usage: run_sample.py [N=25] [workers=6]. Output: results/autopsy/raw/<match_id>.json (resumable)."""
import json, subprocess, sys, os, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
N = int(sys.argv[1]) if len(sys.argv) > 1 else 25
W = min(6, int(sys.argv[2])) if len(sys.argv) > 2 else 6
raw = S2 / "results/autopsy/raw"; raw.mkdir(parents=True, exist_ok=True)
(S2 / "results/autopsy/specs").mkdir(exist_ok=True)
jobs = []
for line in open(S2 / "results/runs/base400/matches.jsonl"):
    r = json.loads(line)
    t = r["spec"]["tag"]
    if not (t["scenario"].startswith("develop_") or t["scenario"] == "reference_bots") or t["seed"] > N or r["status"] != "ok":
        continue
    assert not t["scenario"].startswith("validate_")
    jobs.append(r["spec"])
print(len(jobs), "matches", file=sys.stderr)
env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2)}
env.pop("SKANT_MATCH_ID", None)
def go(spec):
    mid = spec["match_id"]; out = raw / (mid + ".json")
    if out.exists(): return
    sp = S2 / "results/autopsy/specs" / (mid + ".json"); sp.write_text(json.dumps(spec))
    p = subprocess.run([sys.executable, str(S2 / "experiments/autopsy/worker.py"), str(sp), str(out)], cwd=str(S2), env=env,
                       capture_output=True, text=True, timeout=1800)
    if p.returncode: print("FAIL", mid, p.stderr[-500:], file=sys.stderr)
t0 = time.time()
with ThreadPoolExecutor(W) as ex:
    list(ex.map(go, jobs))
print("done %.0fs" % (time.time() - t0), file=sys.stderr)
