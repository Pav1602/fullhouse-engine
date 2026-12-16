"""Run a list of match specs in parallel worker processes (subprocess mode), at most --workers at once.

  .venv/bin/python -m tools.ghostfield.run_matches SPECS.json OUTDIR --workers 6 [--timeout 3600]

SPECS.json: list of {name, bots, ids, seed, hands, match_id, tag}.  OUTDIR/<name>.json per match (resume: existing files are skipped).
Each worker is its own process group; on timeout or Ctrl-C only those groups are killed (by PID).
"""
import argparse, json, os, signal, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]


def run_all(specs, outdir, workers=6, timeout=3600.0, py=sys.executable, log=sys.stderr):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    live = {}
    done = [0]
    t0 = time.time()

    def one(spec):
        out = outdir / (spec["name"] + ".json")
        if out.exists():
            return "skip"
        sp = outdir / (spec["name"] + ".spec")
        sp.write_text(json.dumps(spec))
        env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2)}
        env.pop("SKANT_MATCH_ID", None)
        tmp_out = str(out) + ".part"
        with open(str(out) + ".log", "w") as lg:
            p = subprocess.Popen([py, "-m", "tools.ghostfield.worker", str(sp), tmp_out], cwd=str(S2), env=env,
                                 stdout=lg, stderr=subprocess.STDOUT, start_new_session=True)
            live[spec["name"]] = p
            status = "ok"
            try:
                rc = p.wait(timeout=timeout)
                if rc != 0 or not os.path.exists(tmp_out):
                    status = "failed rc=%s" % rc
            except subprocess.TimeoutExpired:
                status = "timeout"
            finally:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
                live.pop(spec["name"], None)
        if status == "ok":
            os.replace(tmp_out, out)
            try:
                os.remove(str(out) + ".log")
            except OSError:
                pass
        done[0] += 1
        print("[%d/%d] %s %s %.0fs" % (done[0], len(specs), spec["name"], status, time.time() - t0), file=log, flush=True)
        return status

    try:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            return list(ex.map(one, specs))
    except KeyboardInterrupt:
        for p in list(live.values()):
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except Exception:
                pass
        raise


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("specs")
    ap.add_argument("outdir")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--timeout", type=float, default=3600.0)
    a = ap.parse_args()
    r = run_all(json.load(open(a.specs)), a.outdir, a.workers, a.timeout)
    print({s: r.count(s) for s in set(r)})
