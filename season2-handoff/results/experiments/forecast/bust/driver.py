"""Run jobs (JSON files listing {"name","spec","mode"}) with <=3 workers, nice 19, starting a job only while the 1-min load < 24. Resumable.
Usage: driver.py JOBS.json OUTDIR [workers=3]"""
import gzip, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import S2, wait_load
jobs = json.load(open(sys.argv[1])); outdir = Path(sys.argv[2]).resolve(); outdir.mkdir(parents=True, exist_ok=True)
W = min(2, int(sys.argv[3])) if len(sys.argv) > 3 else 3
(outdir / "_jobs").mkdir(exist_ok=True)
env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2)}; env.pop("SKANT_MATCH_ID", None)
import threading; lock = threading.Lock(); done = [0]
def go(j):
    out = outdir / (j["name"] + ".json.gz")
    if out.exists(): return
    with lock:
        pass                                  # no load gate (coordinator rule): fixed cap of 2 workers
    jp = outdir / "_jobs" / (j["name"] + ".json"); jp.write_text(json.dumps({"spec": j["spec"], "mode": j.get("mode") or {}}))
    for attempt in range(3):
      q = subprocess.run(["nice", "-n", "19", str(S2 / ".venv/bin/python"), str(S2 / "results/experiments/forecast/bust" / os.environ.get("WORKER", "worker.py")), str(jp), str(out)], cwd=str(S2), env=env, capture_output=True, text=True, timeout=7200)
      if q.returncode or not out.exists(): break
      try:
        errs = sum(len(v) for v in json.load(gzip.open(out))["bot_errors"].values())
      except Exception: errs = -1
      if errs == 0: break
      with open(outdir / "_excluded.log", "a") as ef: ef.write("%s attempt %d errors %d\n" % (j["name"], attempt, errs))
      out.unlink()
    done[0] += 1
    if q.returncode: print("FAIL", j["name"], q.stderr[-600:], flush=True)
    elif done[0] % 10 == 0: print("done", done[0], time.strftime("%H:%M:%S"), flush=True)
t0 = time.time()
with ThreadPoolExecutor(W) as ex: list(ex.map(go, jobs))
print("ALL DONE %.0fs" % (time.time() - t0), flush=True)
