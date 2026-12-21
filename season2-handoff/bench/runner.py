"""Parallel match runner on top of the vendored official engine (sandbox/match.py).

Each match runs in its own worker process (`python -m bench.runner --worker ...`)
started in its own session. A pool of manager threads keeps `workers` of them going
and kills the whole process group (worker + bot processes) if a match exceeds
`timeout_s` (match.py has no wall-clock limit: readline() blocks, match.py:161).

Mode: "subprocess" (official default) or "docker" (sets USE_DOCKER=true in the worker,
which is how sandbox/match.py switches, match.py:32). Default comes from $BENCH_MODE.
Opt-in extras (all off by default): mode "inproc" (six bots in the worker process, bench/inproc.py), BENCH_ONE_THREAD=1
(numeric-library thread variables = 1 in the worker's environment), BENCH_SLOTS=<N> (machine-wide cap of live matches, bench/slots.py).

Output: results/runs/<run_id>/matches.jsonl, one line per finished (or failed) match.
"""
import argparse
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, asdict
from pathlib import Path

from . import S2_ROOT

RUNS_ROOT = S2_ROOT / "results" / "runs"
ENGINE_2027_ROOT = S2_ROOT / "engine_2027"
ENGINES = ("2026", "2027")
SANDBOX_IMAGES = {"2026": "fullhouse-sandbox:latest", "2027": "fullhouse-sandbox:2027"}
STARTING_STACK = 10_000


@dataclass
class MatchSpec:
    bots: list                 # six bot directories, seat order
    seed: int
    hands: int
    match_id: str = None       # engine hand_id prefix; bots may hash it, so keep it stable across paired matches
    tag: dict = field(default_factory=dict)   # free-form (arm, table, rotation...), stored verbatim
    shim: bool = True          # seed the bots' own randomness (seedshim)
    ids: list = None           # explicit bot ids (default: directory names, deduped)
    engine: str = "2026"       # "2026" = engine/ + sandbox/ (a80b269); "2027" = engine_2027/ (organiser branch)
    stable_decks: bool = False # EXPLORATION ONLY, not the official dealing: seat-stable decks (bench/stable_engine.py)
    start_stacks: list = None  # short-handed starts: starting stack per seat (chips), hand 0 only; default None = 10,000 each (bench/short_start.py)

    def resolved(self):
        bots = [str(Path(b).resolve()) for b in self.bots]
        ids = self.ids or dedupe_ids([Path(b).name for b in bots])
        mid = self.match_id or "m%d_%s" % (self.seed, hashlib.sha1("|".join(bots).encode()).hexdigest()[:8])
        return MatchSpec(bots, self.seed, self.hands, mid, dict(self.tag), self.shim, ids, self.engine, self.stable_decks, self.start_stacks)

    def key(self):
        r = self.resolved()
        parts = [r.bots, r.ids, r.seed, r.hands, r.match_id, r.shim, r.tag]
        if r.engine != "2026" or r.stable_decks:      # defaults keep the old keys (resume of old runs still works)
            parts += [r.engine, r.stable_decks]
        if r.start_stacks is not None:
            parts += ["start_stacks", list(r.start_stacks)]
        return hashlib.sha1(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16]


def dedupe_ids(names):
    seen, out = {}, []
    for n in names:
        if n in seen:
            seen[n] += 1
            out.append("%s_%d" % (n, seen[n]))
        else:
            seen[n] = 1
            out.append(n)
    return out


def _summarize(spec, res, timing):
    start = dict(zip(spec.ids, spec.start_stacks)) if spec.start_stacks else {b: STARTING_STACK for b in spec.ids}
    prev = dict(start)
    per_hand = {b: [] for b in spec.ids}
    for h in res["hands"]:
        fs = h["final_stacks"]
        for b in spec.ids:
            if b in fs:
                per_hand[b].append(fs[b] - prev[b])
                prev[b] = fs[b]
            else:
                per_hand[b].append(0)
    showdowns = sum(1 for h in res["hands"] if h.get("showdown"))
    return {
        "status": "ok",
        "n_hands_played": res["n_hands"],
        "duration_s": res["duration_s"],
        "chip_delta": res["chip_delta"] if not spec.start_stacks else {b: res["final_stacks"][b] - start[b] for b in spec.ids},
        "final_stacks": res["final_stacks"],
        "bot_errors": res["bot_errors"],
        "per_hand_net": per_hand,
        "showdowns": showdowns,
        "decision_time": timing,
    }


# ---------------------------------------------------------------------------
# Worker (one match, own process)
# ---------------------------------------------------------------------------

def _worker(spec_path, out_path, mode):
    if mode == "docker":
        os.environ["USE_DOCKER"] = "true"
    else:
        os.environ["USE_DOCKER"] = "false"
    spec = MatchSpec(**json.loads(Path(spec_path).read_text()))
    assert spec.engine in ENGINES, spec.engine
    sys.path.insert(0, str(S2_ROOT))
    if spec.engine == "2027":
        # engine/ and sandbox/ now resolve to engine_2027/ (organiser branch, vendored copy)
        sys.path.insert(0, str(ENGINE_2027_ROOT))
    import sandbox.match as match_mod
    from sandbox.match import run_match
    from .seedshim import make_shim, read_timing
    if mode == "inproc":                              # opt-in: bots run inside this process, bench/inproc.py (before any collector wraps BotProcess.act)
        from .inproc import install as _install_inproc
        _install_inproc(match_mod, spec)
    probe_fired = None
    if os.environ.get("BENCH_EV_COLLECT"):             # per-opportunity evidence for ev_reraise, bench/evcollect.py (same ordering rule)
        from . import evcollect as probecollect
        probe_fired = probecollect.install()
    elif os.environ.get("BENCH_PROBE_COLLECT") or os.environ.get("BENCH_ATLAS_COLLECT"):        # per-hand probe evidence; must wrap act() before dbgcollect, see bench/probecollect.py (BENCH_ATLAS_COLLECT: bench/atlascollect.py)
        if os.environ.get("BENCH_ATLAS_COLLECT"):
            from . import atlascollect as probecollect
        else:
            from . import probecollect
        probe_fired = probecollect.install()
    collector = None
    if os.environ.get("BENCH_COLLECT_DBG"):          # debug-build counters, see bench/dbgcollect.py
        from .dbgcollect import install
        collector = install()
    assert Path(match_mod.__file__).resolve().parent.parent == (ENGINE_2027_ROOT if spec.engine == "2027" else S2_ROOT), match_mod.__file__
    if spec.stable_decks:
        from .stable_engine import install
        install(match_mod, spec.ids)
    if spec.start_stacks:                            # short-handed start with unequal stacks (bench/short_start.py); official engine otherwise
        assert spec.engine == "2026" and not spec.stable_decks and len(spec.start_stacks) == len(spec.ids)
        from .short_start import install as _install_start
        _install_start(match_mod, dict(zip(spec.ids, spec.start_stacks)))
    tmp = Path(out_path).parent / ("tmp_" + spec.match_id)
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        paths, shim_dirs = {}, {}
        for bid, bdir in zip(spec.ids, spec.bots):
            if spec.shim:
                d = make_shim(bdir, bid, spec.seed, tmp, copy_real=(mode == "docker"))
                paths[bid] = str(d)
                shim_dirs[bid] = d
            else:
                paths[bid] = bdir
        res = run_match(spec.match_id, paths, n_hands=spec.hands, seed=spec.seed)
        timing = {b: read_timing(d) for b, d in shim_dirs.items()}
        out = _summarize(spec, res, timing)
        if os.environ.get("BENCH_SHORT_STATS"):          # heads-up behaviour counters from the engine events (bench/short_start.py)
            from .short_start import hand_stats
            out["short_stats"] = hand_stats(res)
        if probe_fired is not None:
            out["probe"] = probecollect.summarize(res, probe_fired)
        if collector is not None:
            out["dbg"] = collector.summary()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    Path(out_path).write_text(json.dumps(out))


def _pool_worker():
    """Persistent worker for mode docker-pool. Reads {"spec":..,"out":..} lines on stdin, writes one line per job.
    Official sandbox/match.py runs unmodified; only BotProcess._start is replaced (from outside) so the runner
    starts with `docker exec` in a long-lived, reset container instead of `docker run`."""
    os.environ["USE_DOCKER"] = "true"
    sys.path.insert(0, str(S2_ROOT))
    import atexit
    from sandbox import match as M
    from .pool import ContainerPool, exec_cmd
    from .seedshim import base_seed, make_generic_shim

    label = os.environ["BENCH_POOL_LABEL"]
    pool = ContainerPool(label)           # token, owner record and arm come from BENCH_POOL_TOKEN / _OWNER / _ARM (set by run_specs)
    pool.install_exit_cleanup()           # containers are removed on normal exit, exceptions and SIGTERM
    shim_dir = make_generic_shim(Path(os.environ["BENCH_POOL_SHIM"]))
    ctx = {}

    def _start(self):
        name, env = ctx[self.bot_id]
        return subprocess.Popen(exec_cmd(name, env), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)
    M.BotProcess._start = _start

    try:
        for line in sys.stdin:
            job = json.loads(line)
            reply = {"ok": True}
            try:
                spec = MatchSpec(**json.loads(Path(job["spec"]).read_text()))
                assert spec.engine == "2026" and not spec.stable_decks and not spec.start_stacks, "docker-pool supports the 2026 engine with official dealing only"
                real = [str(Path(b).resolve()) for b in spec.bots]
                t_acq = time.time()
                held = pool.acquire(real, str(shim_dir))
                acq_s = time.time() - t_acq
                try:
                    ctx.clear()
                    for bid, (d, name) in zip(spec.ids, held):
                        env = {"BOT_PATH": "/shim/bot.py" if spec.shim else "/bot/bot.py",
                               "BOT_DATA_DIR": "/bot/data", "ACTION_TIMEOUT": str(M.ACTION_TIMEOUT)}
                        if spec.shim:
                            env["BENCH_SHIM_BASE"] = str(base_seed(spec.seed, bid))
                            env["BENCH_SHIM_REAL"] = "/bot/bot.py"
                        ctx[bid] = (name, env)
                    t_run = time.time()
                    res = M.run_match(spec.match_id, dict(zip(spec.ids, real)), n_hands=spec.hands, seed=spec.seed)
                    out = _summarize(spec, res, {b: {"n": 0, "mean_s": None, "max_s": None} for b in spec.ids})
                    out["acquire_s"] = round(acq_s, 2)
                    out["match_s"] = round(time.time() - t_run, 2)      # includes runner start via exec, hands, stop
                finally:
                    t_rel = time.time()
                    pool.release(held)
                    rel_s = round(time.time() - t_rel, 2)
                out["release_s"] = rel_s
                Path(job["out"]).write_text(json.dumps(out))
            except Exception:
                traceback.print_exc()
                reply = {"ok": False}
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()
    finally:
        pool.close()      # containers are removed when the worker exits


# ---------------------------------------------------------------------------
# Parent side
# ---------------------------------------------------------------------------

def _kill_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    try:
        proc.wait(timeout=10)
    except Exception:
        pass


_THIRD_PARTY_DIRS = ("/pool/candidates/", "/pool/staged/", "/pool/staged_husky/", "/pool/src/", "/pool/qual/", "/pool/adapters/")


def fast_path_ok(spec: MatchSpec) -> bool:
    """True if this spec can run in-process (bench/inproc.py): 2026 engine, seeded shim, no third-party code (those run only in a container)."""
    if spec.engine != "2026" or not spec.shim:
        return False
    for b in spec.bots:
        p = str(Path(b).resolve()) + "/"
        if any(d in p for d in _THIRD_PARTY_DIRS):
            return False
    return True


def run_one(spec: MatchSpec, run_dir: Path, mode: str, timeout_s: float) -> dict:
    """Mode "subprocess" runs in-process with the thread variables pinned (identical results, tools/bench_equiv.py) unless BENCH_FAST=0 or the spec
    is not supported there (falls back to the process-per-bot path). Every record says which ran: "runner_path". A slot is held for the match
    (BENCH_SLOTS, default 20, 0 = off; bench/slots.py)."""
    from .slots import hold
    with hold():
        if mode == "subprocess" and os.environ.get("BENCH_FAST") != "0" and fast_path_ok(spec.resolved()):
            rec = _run_one(spec, run_dir, mode, timeout_s, worker_mode="inproc")
            rec["runner_path"] = "inproc"
        else:
            rec = _run_one(spec, run_dir, mode, timeout_s)
            rec["runner_path"] = {"subprocess": "subprocess", "inproc": "inproc"}.get(mode, mode)
        return rec


def _run_one(spec: MatchSpec, run_dir: Path, mode: str, timeout_s: float, worker_mode: str = None) -> dict:
    spec = spec.resolved()
    key = spec.key()
    work = run_dir / "work" / (key + "_" + uuid.uuid4().hex[:6])
    work.mkdir(parents=True, exist_ok=True)
    spec_path, out_path, log_path = work / "spec.json", work / "result.json", work / "worker.log"
    spec_path.write_text(json.dumps(asdict(spec)))
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2_ROOT)}
    env.pop("SKANT_MATCH_ID", None)
    if os.environ.get("BENCH_ONE_THREAD") == "1" or worker_mode == "inproc":      # BENCH_ONE_THREAD opt-in; always on the fast path: the numeric libraries start one helper thread, not one per core
        for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
            env[_k] = "1"
    if mode == "docker":
        # our wrapper -> sandbox_local/docker (rootless podman shim); official match.py runs unmodified
        env["PATH"] = str(S2_ROOT / "bench" / "container") + os.pathsep + env["PATH"]
        env["SANDBOX_IMAGE"] = SANDBOX_IMAGES[spec.engine]     # match.py reads it (SANDBOX_IMAGE)
    t0 = time.time()
    status, detail, body = "ok", None, {}
    with open(log_path, "w") as log:
        proc = subprocess.Popen(
            [sys.executable, "-m", "bench.runner", "--worker", str(spec_path), str(out_path), "--mode", worker_mode or mode],
            cwd=str(S2_ROOT), env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = proc.wait(timeout=timeout_s)
            if rc != 0 or not out_path.exists():
                status, detail = "failed", "worker exit code %s (see %s)" % (rc, log_path)
        except subprocess.TimeoutExpired:
            status, detail = "timeout", "watchdog killed match after %.0fs" % timeout_s
        finally:
            _kill_group(proc)      # also reaps any bot processes left behind
    shutil.rmtree(work / ("tmp_" + spec.match_id), ignore_errors=True)
    if status == "ok":
        body = json.loads(out_path.read_text())
    wall = time.time() - t0
    rec = {"key": key, "spec": asdict(spec), "mode": mode, "status": status, "detail": detail,
           "wall_s": round(wall, 2), **body}
    if status == "ok":
        shutil.rmtree(work, ignore_errors=True)
    return rec


class _PoolSlot:
    """One persistent docker-pool worker process (own session) plus the containers it owns (label)."""

    def __init__(self, label, run_dir, mode_env):
        self.label, self.run_dir, self.env, self.proc, self.seq = label, run_dir, mode_env, None, 0

    def _ensure(self):
        if self.proc is None or self.proc.poll() is not None:
            env = {**self.env, "BENCH_POOL_LABEL": self.label, "BENCH_POOL_SHIM": str(self.run_dir / ("shim_" + self.label))}
            self.log = open(self.run_dir / ("poolworker_%s.log" % self.label), "a")
            self.proc = subprocess.Popen([sys.executable, "-m", "bench.runner", "--pool-worker"], cwd=str(S2_ROOT), env=env,
                                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log, text=True,
                                         start_new_session=True)
            self.seq = 0

    def kill(self):
        if self.proc is not None:
            _kill_group(self.proc)
            self.proc = None
        from .pool import remove_by_label
        remove_by_label(self.label, token=self.env.get("BENCH_POOL_TOKEN"))      # only this run's containers of this label

    def close(self):
        if self.proc is not None:
            try:
                self.proc.stdin.close()
                self.proc.wait(timeout=400)
            except Exception:
                pass
        self.kill()

    def run(self, spec, timeout_s):
        import select
        spec = spec.resolved()
        key = spec.key()
        work = self.run_dir / "work" / (key + "_" + uuid.uuid4().hex[:6])
        work.mkdir(parents=True, exist_ok=True)
        sp, op = work / "spec.json", work / "result.json"
        sp.write_text(json.dumps(asdict(spec)))
        self._ensure()
        self.seq += 1
        seq = self.seq
        t0 = time.time()
        status, detail, body = "ok", None, {}
        try:
            self.proc.stdin.write(json.dumps({"spec": str(sp), "out": str(op)}) + "\n")
            self.proc.stdin.flush()
            ready, _, _ = select.select([self.proc.stdout], [], [], timeout_s)
            if not ready:
                status, detail = "timeout", "watchdog killed match after %.0fs" % timeout_s
                self.kill()
            else:
                line = self.proc.stdout.readline()
                if not line or not json.loads(line).get("ok") or not op.exists():
                    status, detail = "failed", "pool worker failed (see poolworker_%s.log)" % self.label
                    self.kill()
        except Exception as e:
            status, detail = "failed", "pool worker error: %r" % (e,)
            self.kill()
        if status == "ok":
            body = json.loads(op.read_text())
        wall = time.time() - t0
        shutil.rmtree(work, ignore_errors=True)
        return {"key": key, "spec": asdict(spec), "mode": "docker-pool", "status": status, "detail": detail,
                "wall_s": round(wall, 2), "slot": self.label, "seq_in_worker": seq, **body}


def run_specs(specs, run_id=None, workers=None, mode=None, timeout_s=1800.0, resume=True, progress=True):
    """Run all specs; returns the list of records (also persisted). Order of records matches `specs`."""
    mode = mode or os.environ.get("BENCH_MODE", "subprocess")
    assert mode in ("subprocess", "docker", "docker-pool", "inproc")
    workers = workers or (min(10, max(1, (os.cpu_count() or 2) - 2)) if mode not in ("subprocess", "inproc") else max(1, (os.cpu_count() or 2) - 2))
    run_id = run_id or time.strftime("run_%Y%m%d_%H%M%S")
    run_dir = RUNS_ROOT / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    jl = run_dir / "matches.jsonl"
    done = {}
    if resume and jl.exists():
        for line in jl.read_text().splitlines():
            r = json.loads(line)
            if r["status"] == "ok":
                done[r["key"]] = r
    (run_dir / "run_meta.json").write_text(json.dumps(
        {"run_id": run_id, "mode": mode, "workers": workers, "timeout_s": timeout_s, "n_specs": len(specs),
         "python": sys.version, "started": time.time()}, indent=1))
    lock = threading.Lock()
    results, counter = {}, [0]
    slots = []
    if mode == "docker-pool":
        import queue
        from . import pool as _pool
        penv = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2_ROOT),
                "PATH": str(S2_ROOT / "bench" / "container") + os.pathsep + os.environ["PATH"],
                "BENCH_POOL_TOKEN": _pool.new_token(), "BENCH_POOL_OWNER": _pool.owner_record(),
                "BENCH_POOL_ARM": os.environ.get("BENCH_ARM") or run_id}
        try:
            _pool.reap_orphans()
        except Exception as e:
            print("pool: reap failed: %r" % (e,), file=sys.stderr, flush=True)
        free = queue.Queue()
        for i in range(workers):
            sl = _PoolSlot("%s_w%d" % (run_id, i), run_dir, penv)
            slots.append(sl)
            free.put(sl)
    t_start = time.time()

    def task(i, spec):
        k = spec.key()
        if k in done:
            results[i] = done[k]
            return
        if mode == "docker-pool":
            from .slots import hold                      # container matches count against the machine-wide cap too (bench/slots.py)
            sl = free.get()
            try:
                with hold():
                    rec = sl.run(spec, timeout_s)
                    rec["runner_path"] = "docker-pool"
            finally:
                free.put(sl)
        else:
            rec = run_one(spec, run_dir, mode, timeout_s)
        with lock:
            with open(jl, "a") as f:
                f.write(json.dumps(rec) + "\n")
            results[i] = rec
            counter[0] += 1
            if progress:
                print("[%d/%d] %s %s %.1fs" % (counter[0], len(specs), rec["spec"]["match_id"], rec["status"], rec["wall_s"]),
                      file=sys.stderr, flush=True)

    _old, ok = {}, False
    if slots and threading.current_thread() is threading.main_thread():
        for sg in (signal.SIGTERM, signal.SIGHUP):
            if signal.getsignal(sg) == signal.SIG_DFL:
                from .pool import _exit_on_signal
                _old[sg] = signal.signal(sg, _exit_on_signal)
    ex = ThreadPoolExecutor(max_workers=workers)
    try:
        futs = [ex.submit(task, i, s) for i, s in enumerate(specs)]
        for f in futs:
            f.result()
        ok = True
    finally:
        ex.shutdown(wait=ok, cancel_futures=not ok)
        for sl in slots:             # also on an exception or SIGTERM: stop the workers and remove this run's containers
            sl.close() if ok else sl.kill()
        for sg, h in _old.items():
            signal.signal(sg, h)
    wall = time.time() - t_start
    recs = [results[i] for i in range(len(specs))]
    hands = sum(r.get("n_hands_played", 0) for r in recs if r["key"] not in done)
    (run_dir / "run_summary.json").write_text(json.dumps(
        {"wall_s": wall, "hands_played_this_session": hands, "hands_per_s": hands / wall if wall else None,
         "failed": [r["spec"]["match_id"] for r in recs if r["status"] != "ok"]}, indent=1))
    shutil.rmtree(run_dir / "work", ignore_errors=True)
    return recs


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="internal: --worker SPEC OUT. Single match: --bots d1 ... d6 --seed N --hands N")
    ap.add_argument("--worker", nargs=2, metavar=("SPEC", "OUT"))
    ap.add_argument("--mode", default=None, choices=["subprocess", "docker", "docker-pool", "inproc"])
    ap.add_argument("--pool-worker", action="store_true", help="internal: persistent worker for mode docker-pool")
    ap.add_argument("--bots", nargs="+", help="bot directories in seat order (single-match mode)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--engine", default="2026", choices=list(ENGINES), help="2026 = official a80b269 (default); 2027 = engine_2027/")
    ap.add_argument("--stable-decks", action="store_true",
                    help="EXPLORATION ONLY: not the official dealing. Each original seat keeps its two deck positions and the board its five, whoever has busted")
    a = ap.parse_args()
    if a.pool_worker:
        _pool_worker()
    elif a.worker:
        try:
            _worker(a.worker[0], a.worker[1], a.mode or "subprocess")
        except Exception:
            traceback.print_exc()
            sys.exit(2)
    elif a.bots:
        r = run_specs([MatchSpec(bots=a.bots, seed=a.seed, hands=a.hands, engine=a.engine, stable_decks=a.stable_decks)],
                      mode=a.mode, workers=1, progress=False)[0]
        print(json.dumps({k: r.get(k) for k in ("status", "detail", "n_hands_played", "chip_delta", "bot_errors")}, indent=1))
