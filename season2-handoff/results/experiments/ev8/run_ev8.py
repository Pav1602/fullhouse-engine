"""ev8 runner: one script, a list of build folders. From season2-handoff/ (everything under nice -n 19, at most 3 matches at once):
  nice -n 19 .venv/bin/python results/experiments/ev8/run_ev8.py --field rival --seeds 501-548 --builds ev3g=results/experiments/ev3/frozen/ev3g ev8a=results/experiments/ev3/frozen/ev8a
Fields: rival (forecast_dev_v1 rule, develop bots t01,t03,t05,t06,t08,t09,t11,t12 of pool/forecast), ghost4 and house5ref (run_arm3.py's units, scenario tables from pool/scenarios).
Same match_id and seed in every build => same decks; six seat rotations. Subprocess mode (all bots are our own code). Records: results/runs/ev8_<field>_<build>[_retryN]/matches.jsonl.
A match with status != ok or any bot_errors entry at any seat is excluded and re-run (up to --retries rounds); counts in results/experiments/ev8/exclusions_<field>_<build>.json.
Builds ending _debug turn on the counter collectors (BENCH_COLLECT_DBG)."""
import argparse, hashlib, json, os, random, sys, time
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "results/experiments/ev3"))
from bench.runner import MatchSpec, run_specs, dedupe_ids   # noqa: E402

DEV = ["t01_theory", "t03_rebuild", "t05_antiaggro", "t06_equity", "t08_tables", "t09_pressure", "t11_weekend_a", "t12_weekend_b"]
OUT = S2 / "results/experiments/ev8"


def rival_lineup(seed):
    r = random.Random(int(hashlib.sha256(("forecast_dev_v1|%d" % seed).encode()).hexdigest()[:8], 16))
    return ["pool/forecast/" + n for n in r.sample(sorted(DEV), 5)]


def unit_tables(field):
    sys.argv = [sys.argv[0]]
    import importlib.util
    src = (S2 / "results/experiments/ev3/run_arm3.py").read_text().replace("\nmain()\n", "\n")     # reuse scenarios() and GROUPS without running main
    ns = {"__file__": str(S2 / "results/experiments/ev3/run_arm3.py"), "__name__": "run_arm3"}
    exec(compile(src, "run_arm3.py", "exec"), ns)
    return ns["GROUPS"][field], ns["scenarios"](), ns["MIRROR_FIXED"]


def make_specs(field, seeds, hero, build):
    specs = []
    if field == "rival":
        for s in seeds:
            opp = [str((S2 / p).resolve()) for p in rival_lineup(s)]
            oids = dedupe_ids([Path(o).name for o in opp])
            for rot in range(6):
                specs.append(MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=s, hands=400, match_id="e8_rival_s%d_r%d" % (s, rot),
                                       tag={"table": "rival", "seed": s, "rot": rot, "arm": build}))
    else:
        from bench.scenarios import lineup, load_registry
        names, scn, _ = unit_tables(field)
        reg = load_registry()
        for n in names:
            assert scn[n]["split"] in ("develop", "reference") and not n.startswith(("validate_", "sealed_")), n
            for s in seeds:
                try:
                    lu = lineup(scn[n], s, reg)
                except KeyError:                  # precomputed ('listed') ghost tables only reach seed 160: lineup of seed s-480 (21-40 for 501-520), deck seed s
                    lu = lineup(scn[n], s - 480, reg)
                opp = [str((S2 / p).resolve()) for p in lu]
                oids = dedupe_ids([Path(o).name for o in opp])
                for rot in range(6):
                    specs.append(MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=s, hands=400, match_id="e3_%s_s%d_r%d" % (n, s, rot),
                                           tag={"table": n, "seed": s, "rot": rot, "arm": build}))
    return specs


def bad(r):
    return r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--field", required=True, choices=["rival", "ghost4", "house5ref"])
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--builds", nargs="+", required=True, help="name=dir (dir relative to season2-handoff)")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--block", type=int, default=4, help="seeds per call")
    ap.add_argument("--retries", type=int, default=2)
    a = ap.parse_args()
    cap_file = OUT / 'cap.txt'     # if present, its integer (1-8) overrides --workers before every block, so the cap can be changed without restarting
    assert a.workers <= 8
    lo, hi = [int(x) for x in a.seeds.split("-")]
    seeds = list(range(lo, hi + 1))
    builds = [b.split("=", 1) for b in a.builds]
    if any(n.endswith("_debug") for n, _ in builds):
        os.environ["BENCH_COLLECT_DBG"] = "1"; os.environ["BENCH_EV_COLLECT"] = "1"
    stats = {n: {"first_pass_bad": 0, "rerun": 0, "still_bad": 0, "matches": 0} for n, _ in builds}
    for i in range(0, len(seeds), a.block):
        blk = seeds[i:i + a.block]
        if cap_file.exists(): a.workers = max(1, min(8, int(cap_file.read_text().split()[0])))
        for name, d in builds:
            hero = str((S2 / d).resolve()); specs = make_specs(a.field, blk, hero, name)
            rid = "ev8_%s_%s" % (a.field, name)
            recs = run_specs(specs, run_id=rid, workers=a.workers, mode="subprocess", progress=False)
            stats[name]["matches"] += len(recs)
            todo = [(s, r) for s, r in zip(specs, recs) if bad(r)]
            stats[name]["first_pass_bad"] += len(todo)
            for k in range(1, a.retries + 1):
                if not todo: break
                rr = run_specs([s for s, _ in todo], run_id=rid + "_retry%d" % k, workers=a.workers, mode="subprocess", progress=False)
                stats[name]["rerun"] += len(todo)
                todo = [(s, r) for (s, _), r in zip(todo, rr) if bad(r)]
            stats[name]["still_bad"] += len(todo)
            print(time.strftime("%H:%M:%S"), a.field, name, "seeds", blk[0], "-", blk[-1], "load", os.getloadavg()[0], flush=True)
    for name, _ in builds:
        p = OUT / ("exclusions_%s_%s.json" % (a.field, name)); old = json.loads(p.read_text()) if p.exists() else {}
        old[a.seeds] = stats[name]; p.write_text(json.dumps(old, indent=1))
    print("DONE", json.dumps(stats))


main()
