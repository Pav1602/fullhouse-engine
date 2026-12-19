"""Reset-stacks measurement. From season2-handoff/, under nice, 2 matches at once:
  PYTHONHASHSEED=0 nice -n 19 .venv/bin/python results/experiments/reset/run_reset.py --field rival --seeds 1501-1524 --builds ev3g=results/experiments/ev3/frozen/ev3g ev8b=...
Same line-ups and rotations as results/experiments/ev8/run_ev8.py (copied: that file runs main() on import). Records results/runs/reset_<field>_<build>[_retryN]/matches.jsonl.
Bad = status != ok or any bot_errors at any seat; re-run once (--retries 1); counts in results/experiments/reset/exclusions_<field>_<build>.json."""
import argparse, os, hashlib, json, random, sys, time
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "results/experiments/ev3"))
from bench.runner import MatchSpec, dedupe_ids          # noqa: E402
from bench.reset_runner import run_specs_reset          # noqa: E402

DEV = ["t01_theory", "t03_rebuild", "t05_antiaggro", "t06_equity", "t08_tables", "t09_pressure", "t11_weekend_a", "t12_weekend_b"]   # develop bots only
OUT = S2 / "results/experiments/reset"


def rival_lineup(seed):
    r = random.Random(int(hashlib.sha256(("forecast_dev_v1|%d" % seed).encode()).hexdigest()[:8], 16))
    return ["pool/forecast/" + n for n in r.sample(sorted(DEV), 5)]


def unit_tables(field):
    sys.argv = [sys.argv[0]]
    src = (S2 / "results/experiments/ev3/run_arm3.py").read_text().replace("\nmain()\n", "\n")
    ns = {"__file__": str(S2 / "results/experiments/ev3/run_arm3.py"), "__name__": "run_arm3"}
    exec(compile(src, "run_arm3.py", "exec"), ns)
    return ns["GROUPS"][field], ns["scenarios"]()


def make_specs(field, seeds, hero, build):
    specs = []
    if field == "rival":
        for s in seeds:
            opp = [str((S2 / p).resolve()) for p in rival_lineup(s)]
            oids = dedupe_ids([Path(o).name for o in opp])
            for rot in range(6):
                specs.append(MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=s, hands=400, match_id="rs_rival_s%d_r%d" % (s, rot),
                                       tag={"table": "rival", "seed": s, "rot": rot, "arm": build}))
    else:
        from bench.scenarios import lineup, load_registry
        names, scn = unit_tables(field)
        reg = load_registry()
        for n in names:
            assert scn[n]["split"] in ("develop", "reference") and not n.startswith(("validate_", "sealed_")), n
            for s in seeds:
                try:
                    lu = lineup(scn[n], s, reg)
                except KeyError:        # precomputed ghost tables stop at seed 160: line-up index s-1480 (21-32 for 1501-1512); deck seed stays s
                    lu = lineup(scn[n], s - 1480, reg)
                opp = [str((S2 / p).resolve()) for p in lu]
                oids = dedupe_ids([Path(o).name for o in opp])
                for rot in range(6):
                    specs.append(MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=s, hands=400, match_id="rs_%s_s%d_r%d" % (n, s, rot),
                                           tag={"table": n, "seed": s, "rot": rot, "arm": build}))
    return specs


def bad(r):
    return r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())


def main():
    os.environ["BENCH_RESET_STATS"] = "1"       # every record carries hero_rows (position / VPIP / PFR / result per hand)
    ap = argparse.ArgumentParser()
    ap.add_argument("--field", required=True, choices=["rival", "ghost4", "house5ref"])
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--builds", nargs="+", required=True)
    ap.add_argument("--block", type=int, default=4)
    ap.add_argument("--retries", type=int, default=1)
    ap.add_argument("--std", action="store_true", help="standard loop (stacks carry over, busts out) with the same worker: runs results/runs/stdloop_<field>_<build>")
    a = ap.parse_args()
    lo, hi = [int(x) for x in a.seeds.split("-")]
    seeds = list(range(lo, hi + 1))
    builds = [b.split("=", 1) for b in a.builds]
    stats = {n: {"first_pass_bad": 0, "rerun": 0, "still_bad": 0, "matches": 0} for n, _ in builds}
    for i in range(0, len(seeds), a.block):
        blk = seeds[i:i + a.block]
        for name, d in builds:
            hero = str((S2 / d).resolve()); specs = make_specs(a.field, blk, hero, name)
            rid = ("stdloop_%s_%s" if a.std else "reset_%s_%s") % (a.field, name)
            recs = run_specs_reset(specs, rid, reset=not a.std, workers=6)
            stats[name]["matches"] += len(recs)
            todo = [(s, r) for s, r in zip(specs, recs) if bad(r)]
            stats[name]["first_pass_bad"] += len(todo)
            for k in range(1, a.retries + 1):
                if not todo: break
                rr = run_specs_reset([s for s, _ in todo], rid + "_retry%d" % k, reset=not a.std, workers=6)
                stats[name]["rerun"] += len(todo)
                todo = [(s, r) for (s, _), r in zip(todo, rr) if bad(r)]
            stats[name]["still_bad"] += len(todo)
            print(time.strftime("%H:%M:%S"), a.field, name, "seeds", blk[0], "-", blk[-1], flush=True)
    for name, _ in builds:
        p = OUT / ("exclusions_%s%s_%s.json" % ("std_" if a.std else "", a.field, name)); old = json.loads(p.read_text()) if p.exists() else {}
        old[a.seeds] = stats[name]; p.write_text(json.dumps(old, indent=1))
    print("DONE", json.dumps(stats))


main()
