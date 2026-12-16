"""Paired A/B bench for the pushfold flag (copy of results/experiments/format/fmt_run.py). From season2-handoff/:
  .venv/bin/python results/experiments/solver/bench/pf_run.py VARIANT [--workers 6] [--chunk 12]   VARIANT in P6_8 P6_10 P4_8 V5 V0
Seeds 101-120, 6 develop tables (ghost x4, house x2), all rotations, 400 hands, subprocess mode, arms A and B = results/experiments/solver/bundles/{A,B}_debug.
Never runs validate_* or sealed_* scenarios."""
import argparse, gzip, hashlib, json, os, random, shutil, signal, subprocess, sys, time, uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, dedupe_ids          # noqa: E402
from bench.scenarios import lineup, load_registry       # noqa: E402

VARIANTS = {"P6_8": dict(engine="2026", hands=400, stack=800, n=6), "P6_10": dict(engine="2026", hands=400, stack=1000, n=6),
            "P4_8": dict(engine="2026", hands=400, stack=800, n=4), "V5": dict(engine="2026", hands=400, stack=2000, n=6),
            "V0": dict(engine="2026", hands=400, stack=None, n=6)}
GHOST = ["develop_ghost_field", "develop_ghost_loose", "develop_ghost_tight", "develop_ghost_aggressive"]
HOUSE = ["reference_bots", "develop_mixed"]
BUNDLES = S2 / "results/experiments/solver/bundles"
FROZEN = {"A": BUNDLES / "A_debug", "B": BUNDLES / "B_debug"}


def scenarios():
    out = {}
    for f in ("ghost_v0", "house_v0"):
        for s in json.load(open(S2 / "pool/scenarios" / (f + ".json")))["scenarios"]:
            out[s["name"]] = s
    return out


def build(variant, kind="main"):
    v = VARIANTS[variant]
    scn, reg = scenarios(), load_registry()
    names = GHOST + HOUSE
    seeds = range(101, 121)
    specs = []
    for ti, name in enumerate(names):
        assert not name.startswith(("validate_", "sealed_")) and scn[name]["split"] in ("develop", "reference"), name
        for seed in seeds:
            opp = [str((S2 / p).resolve()) for p in lineup(scn[name], seed, reg)]
            if v["n"] == 4:                       # drop two of the five opponents, chosen by (table, seed) only (as in the format runs)
                keep = sorted(random.Random("%s|%d" % (name, seed)).sample(range(5), 3))
                opp = [opp[i] for i in keep]
            oids = dedupe_ids([Path(o).name for o in opp])
            for rot in range(v["n"]):
                for arm in "AB":
                    specs.append(MatchSpec(
                        bots=opp[:rot] + [str(FROZEN[arm])] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=v["hands"], engine=v["engine"],
                        start_stacks=[v["stack"]] * v["n"] if v["stack"] else None,
                        match_id="pf_%s_%s_s%d_r%d" % (variant, name, seed, rot),
                        tag={"arm": arm, "table": ti, "scenario": name, "rot": rot, "hero": "hero", "seed": seed, "variant": variant,
                             "fmt": {"collect": True, "belief": False}}))
    return specs


def wait_load(limit=10**9):   # load gate removed by the coordinator (cap: 2 processes, nice 19)
    return

def _old_wait_load(limit=24):
    while float(open("/proc/loadavg").read().split()[0]) >= limit:
        print("load %s >= %d, waiting" % (open("/proc/loadavg").read().split()[0], limit), flush=True)
        time.sleep(30)


def run_one(spec, work_root, timeout_s=1800):
    spec = spec.resolved()
    key = spec.key()
    work = work_root / (key + "_" + uuid.uuid4().hex[:6])
    work.mkdir(parents=True)
    sp, op, lp = work / "spec.json", work / "result.json", work / "worker.log"
    sp.write_text(json.dumps(asdict(spec)))
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONPATH": str(S2)}
    env.pop("SKANT_MATCH_ID", None)
    t0, status, detail, body = time.time(), "ok", None, {}
    with open(lp, "w") as log:
        proc = subprocess.Popen([sys.executable, str(HERE / "pf_worker.py"), str(sp), str(op)], cwd=str(S2), env=env, stdout=log,
                                stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = proc.wait(timeout=timeout_s)
            if rc != 0 or not op.exists():
                status, detail = "failed", "worker exit code %s (see %s)" % (rc, lp)
        except subprocess.TimeoutExpired:
            status, detail = "timeout", "watchdog killed match after %.0fs" % timeout_s
        finally:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                proc.wait(timeout=10)
            except Exception:
                pass
    if status == "ok":
        body = json.loads(op.read_text())
        shutil.rmtree(work, ignore_errors=True)
    return {"key": key, "spec": asdict(spec), "mode": "subprocess", "status": status, "detail": detail, "wall_s": round(time.time() - t0, 2), **body}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", choices=list(VARIANTS)); ap.add_argument("kind", nargs="?", default="main")
    ap.add_argument("--workers", type=int, default=6); ap.add_argument("--chunk", type=int, default=12)
    a = ap.parse_args()
    run_id = "pf_%s" % a.variant
    rd = HERE / "runs" / run_id
    rd.mkdir(parents=True, exist_ok=True)
    jl = rd / "matches.jsonl"
    done = {}
    if jl.exists():
        for line in jl.read_text().splitlines():
            r = json.loads(line)
            if r["status"] == "ok" and not any(r["bot_errors"].values()):
                done[r["key"]] = r
    specs = build(a.variant, a.kind)
    todo = [s for s in specs if s.key() not in done]
    print(run_id, "specs", len(specs), "todo", len(todo), flush=True)
    wr = rd / "work"
    for i in range(0, len(todo), a.chunk):
        wait_load()
        with ThreadPoolExecutor(max_workers=min(a.workers, 2)) as ex:
            recs = list(ex.map(lambda s: run_one(s, wr), todo[i:i + a.chunk]))
        with open(jl, "a") as f:
            for r in recs:
                if r["status"] == "ok" and any(r["bot_errors"].values()):       # excluded; stays in todo for a re-run on the next pass
                    with open(rd / "excluded.jsonl", "a") as ef: ef.write(json.dumps({"key": r["key"], "errors": r["bot_errors"], "match_id": r["spec"]["match_id"], "arm": r["spec"]["tag"]["arm"]}) + "\n")
                    continue
                f.write(json.dumps(r) + "\n")
        print("chunk", i // a.chunk + 1, "of", -(-len(todo) // a.chunk), time.strftime("%H:%M:%S"), "bad", sum(r["status"] != "ok" for r in recs), flush=True)
    shutil.rmtree(wr, ignore_errors=True)
    allr = [json.loads(l) for l in jl.read_text().splitlines()]
    byk = {r["key"]: r for r in allr if r["status"] == "ok" and not any(r["bot_errors"].values())}
    with gzip.open(rd / "matches.jsonl.gz", "wt") as f:
        for r in byk.values():
            f.write(json.dumps(r) + "\n")
    print("DONE", run_id, len(byk), "ok of", len(specs))


if __name__ == "__main__":
    main()
