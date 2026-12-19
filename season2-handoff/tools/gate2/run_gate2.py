"""Gate 2 match driver.  From season2-handoff/ (use run_gate2.sh, which sets PYTHONHASHSEED=0, the container shim PATH and nice):
  python -m tools.gate2.run_gate2 BUILD_FOLDER [--steps g21h,g21g,g21c,g22,g24b,g25] [--workers 6] [--plumbing]
BUILD_FOLDER = candidate bundle (results/experiments/ev3/frozen/<name>); its debug twin is <BUILD_FOLDER>_debug.  Reference = results/experiments/ev3/frozen/ev3g (its twin ev3g_debug).
Both arms are run as the DEBUG twins (counters), release twin checked separately (step twin).  Hero id "hero"; match id identical in both arms; six rotations (g25: one per seat).
Run ids (records in results/runs/<id>/matches.jsonl, resumable):  reference arm g2_ref_<unit> (shared by every candidate), candidate g2_<name>_<unit>;  g24b: g2_<name>_g24b_<habit hero>.
Plumbing (--plumbing): develop units only, one seed, 50 hands, BOTH arms = ev3g_debug under different run ids (prefix g2p_); the report must show every paired difference exactly 0.
Never opens a sealed scenario.  Validation units run only here, only with the named candidate and ev3g (the coordinator's go).  Load gate: before each batch of specs the 1-minute load must be below G2_GATE (default 22).
Workers: --workers (max 6; plumbing 3).  A step is skipped when its run already has every match ok."""
import argparse, json, os, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
from tools.gate2 import lib                                                 # noqa: E402
from bench import runner as R                                               # noqa: E402
from bench.runner import MatchSpec, run_specs                               # noqa: E402

GATE = float(os.environ.get("G2_GATE", "22"))
FCWORKER = S2 / "results/experiments/forecast/fcworker.py"
UNIT_ORDER = ["g21h", "g21g", "g21c", "g22", "g24b", "g25", "twin", "eg", "spar", "replay"]
FMT_WORKER = S2 / "results/experiments/fmt2/fmt_match_worker.py"


def patch_pool():
    def _ensure(self):
        if self.proc is None or self.proc.poll() is not None:
            env = {**self.env, "BENCH_POOL_LABEL": self.label, "BENCH_POOL_SHIM": str(self.run_dir / ("shim_" + self.label))}
            self.log = open(self.run_dir / ("poolworker_%s.log" % self.label), "a")
            self.proc = subprocess.Popen([sys.executable, str(FCWORKER)], cwd=str(S2), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log, text=True, start_new_session=True)
            self.seq = 0
    R._PoolSlot._ensure = _ensure


def wait_load():
    while float(open("/proc/loadavg").read().split()[0]) >= GATE:
        time.sleep(10)


def run_id_for(prefix, name, unit):
    return "%s_%s_%s" % (prefix, name, unit)


def done_count(rid):
    p = S2 / "results/runs" / rid / "matches.jsonl"
    if not p.exists():
        return 0
    ok = set()
    for l in p.read_text().splitlines():
        r = json.loads(l)
        if r.get("status") == "ok":
            ok.add(r["spec"]["match_id"])
    return len(ok)


def run_bench(specs, rid, workers, mode):
    for attempt in range(3):          # failed matches are re-run with the same spec (resume skips the ok ones)
        recs = None
        for i in range(0, len(specs), 60):
            wait_load()
            recs = run_specs([MatchSpec(**s) for s in specs[i:i + 60]], run_id=rid, workers=workers, mode=mode, progress=False)
        bad = [r for r in (recs or []) if r["status"] != "ok"]
        if done_count(rid) >= len({s["match_id"] for s in specs}):
            break
        print("  %s: %d not ok after attempt %d, re-running with the same specs" % (rid, len(bad), attempt + 1), flush=True)


def run_fmt(specs, rid, workers):
    d = S2 / "results/runs" / rid
    (d / "work").mkdir(parents=True, exist_ok=True)
    jl = d / "matches.jsonl"
    done = {json.loads(l)["spec"]["match_id"] for l in jl.read_text().splitlines() if json.loads(l)["status"] == "ok"} if jl.exists() else set()
    todo = [s for s in specs if s["match_id"] not in done]
    lock = threading.Lock()

    def one(s):
        wait_load()
        w = d / "work" / s["match_id"]
        w.mkdir(parents=True, exist_ok=True)
        (w / "spec.json").write_text(json.dumps({"bots": s["bots"], "ids": s["ids"], "seed": s["seed"], "hands": s["hands"], "small_blind": 50, "big_blind": 100, "stack": 10000, "match_id": s["match_id"], "hero": "hero"}))
        env = {**os.environ, "PYTHONPATH": str(S2)}
        t0 = time.time()
        try:
            p = subprocess.run(["nice", "-n", "19", sys.executable, str(FMT_WORKER), str(w / "spec.json"), str(w / "out.json")], cwd=str(S2), env=env, capture_output=True, text=True, timeout=3600)
            body = json.loads((w / "out.json").read_text()) if p.returncode == 0 else {"status": "failed", "detail": p.stderr[-500:]}
        except Exception as e:
            body = {"status": "failed", "detail": repr(e)}
        rec = {"spec": {"match_id": s["match_id"], "seed": s["seed"], "hands": s["hands"], "tag": s["tag"], "engine": s["engine"]}, "mode": "fmt", "wall_s": round(time.time() - t0, 1), **body}
        with lock:
            with open(jl, "a") as f:
                f.write(json.dumps(rec) + "\n")
        return rec
    for attempt in range(2):
        with ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(one, todo))
        done = {json.loads(l)["spec"]["match_id"] for l in jl.read_text().splitlines() if json.loads(l)["status"] == "ok"}
        todo = [s for s in specs if s["match_id"] not in done]
        if not todo:
            break
        print("  %s: %d not ok, re-running" % (rid, len(todo)), flush=True)


def rerun_errors(rid):
    """Matches with any bot error or time-out are moved to errors_<n>.jsonl (kept) and re-run once with the same spec; count printed."""
    for suffix in ("", "_fmt"):
        p = S2 / "results/runs" / (rid + suffix) / "matches.jsonl"
        if not p.exists():
            continue
        keep, bad = [], []
        for l in p.read_text().splitlines():
            r = json.loads(l)
            (bad if r.get("status") == "ok" and any((r.get("bot_errors") or {}).values()) else keep).append(l)
        if bad:
            n = len(list(p.parent.glob("errors_*.jsonl")))
            (p.parent / ("errors_%d.jsonl" % n)).write_text("\n".join(bad) + "\n")
            p.write_text("\n".join(keep) + ("\n" if keep else ""))
            print("  %s: %d matches with a bot error or time-out set aside (errors_%d.jsonl), re-running" % (rid + suffix, len(bad), n), flush=True)
            return True
    return False


def run_unit(mode, unit, hero_dir, arm, rid, build_dir, workers, seeds_only=None):
    if unit in lib.CONTAINER_UNITS:
        workers = min(workers, 3)          # coordinator: another operator uses the container
    _run_unit(mode, unit, hero_dir, arm, rid, build_dir, workers, seeds_only)
    if rerun_errors(rid):
        _run_unit(mode, unit, hero_dir, arm, rid, build_dir, workers, seeds_only)


def _run_unit(mode, unit, hero_dir, arm, rid, build_dir, workers, seeds_only=None):
    specs = lib.build_specs(mode, unit, hero_dir, arm, build_dir)
    if seeds_only:
        specs = [s for s in specs if s["tag"]["seed"] in seeds_only]
    want = len({s["match_id"] for s in specs})
    have = done_count(rid)
    if have >= want:
        print("%s: complete (%d matches)" % (rid, have), flush=True)
        return
    t0 = time.time()
    print("%s: %d matches (%d done) workers=%d load1=%.1f" % (rid, want, have, workers, os.getloadavg()[0]), flush=True)
    os.environ["BENCH_COLLECT_DBG"] = "1"
    os.environ.pop("BENCH_EV_COLLECT", None)
    if unit in lib.CONTAINER_UNITS:
        patch_pool()
        run_bench(specs, rid, workers, "docker-pool")
    elif unit == "g25":
        sub = [s for s in specs if s["tag"]["g25"] not in ("S8", "S10")]
        fm = [s for s in specs if s["tag"]["g25"] in ("S8", "S10")]
        run_bench(sub, rid, workers, "subprocess")
        run_fmt(fm, rid + "_fmt", workers)
    else:
        run_bench(specs, rid, workers, "subprocess")
    print("%s: done in %.0fs, ok %d of %d" % (rid, time.time() - t0, done_count(rid) + (done_count(rid + "_fmt") if unit == "g25" else 0), want), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build"); ap.add_argument("--steps", default=",".join(UNIT_ORDER)); ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--plumbing", action="store_true"); ap.add_argument("--ref", default=str(lib.REF))
    a = ap.parse_args()
    build = Path(a.build).resolve()
    ref = Path(a.ref).resolve()
    name = build.name
    assert a.workers <= 6 and (build / "bot.py").exists() and (Path(str(build) + "_debug") / "bot.py").exists(), "need build and build_debug folders"
    mode = "plumbing" if a.plumbing else "real"
    if a.plumbing:
        a.workers = min(a.workers, 3)
        assert name == "ev3g", "plumbing check is ev3g against itself"
    cand_dbg, ref_dbg = str(build) + "_debug", str(ref) + "_debug"
    steps = [s for s in a.steps.split(",") if s]
    assert all(s in UNIT_ORDER + ["g22x"] for s in steps), steps
    pre_ref, pre_c = ("g2p_ref", "g2p") if a.plumbing else (lib.PRE_REF, lib.PRE)
    for unit in [u for u in UNIT_ORDER if u in steps] + (["g22x"] if "g22x" in steps else []):
        if unit == "g24b":
            heroes = [(h, h) for h in lib.HABITS] if not a.plumbing else [("base_flags_off", "base_flags_off"), ("base_flags_off", "ctlcopy")]
            for hero, tag in heroes:      # table = five copies of the candidate (plain release folder); hero = crude-habit bot, control first (plumbing: the control twice)
                run_unit(mode, unit, str(lib.MIRROR / hero), tag, "%s_%s_g24b_%s" % (pre_c, name, tag), (str(build) + "_debug") if lib.ATTEMPT == 2 else str(build), a.workers)
            continue
        if unit == "eg":
            subprocess.run([sys.executable, "-m", "tools.gate2.endgame_g2", str(build), "--workers", str(a.workers)], cwd=str(S2), check=True)
            continue
        if unit == "replay":
            subprocess.run([sys.executable, "-m", "tools.gate2.lvkeys_replay_g2", str(build)], cwd=str(S2), check=True)
            continue
        if unit == "spar":      # first sparring bot (x01) vs five copies of the candidate and of ev3g, fresh seeds 101-120 (table a); the operator's script, records under mirror_x01/records/g2b_*
            for b in (build, ref):
                subprocess.run([sys.executable, str(S2 / "results/experiments/mirror_x01/mirror.py"), "g2b_%s_h0" % b.name, str(b), "a", "101", "120", "--jobs", "2"], cwd=str(S2), check=True)
            continue
        if unit == "twin":      # release build vs its debug twin on seeds 101-102 of the house validate scenarios: chip results must be identical
            run_unit(mode, "g21h", str(build), "twin", "%s_%s_twin_g21h" % (pre_c, name), None, a.workers, seeds_only=tuple(list(lib.seeds(mode, "g21h"))[:2]))
            continue
        run_unit(mode, unit, ref_dbg, "ref", run_id_for(pre_ref, ref.name, unit), None, a.workers)
        run_unit(mode, unit, cand_dbg, "cand", run_id_for(pre_c, name, unit), None, a.workers)
        if unit == "g22" and "g22x" not in steps and not a.plumbing:        # one extension, decided by the fixed rule (see gate2-plan.md)
            from tools.gate2 import gate2_report as G
            if G.g22_needs_extension(name):
                print("G2-2: interval straddles the bar after 48 seeds; running the single extension g22x (seeds of g22x)", flush=True)
                run_unit(mode, "g22x", ref_dbg, "ref", run_id_for(pre_ref, ref.name, "g22x"), None, a.workers)
                run_unit(mode, "g22x", cand_dbg, "cand", run_id_for(pre_c, name, "g22x"), None, a.workers)
    print("RUN_DONE", name, flush=True)


if __name__ == "__main__":
    main()
