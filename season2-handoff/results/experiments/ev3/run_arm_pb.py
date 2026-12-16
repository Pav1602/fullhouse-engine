"""One arm of the postflop-rule tests (docs/season2/notes/ev-postflop-v1.md). From season2-handoff/:
  nice -n 19 .venv/bin/python results/experiments/ev3/run_arm_pb.py ARM_ID HERO_DIR TABLES [--seeds 601-620] [--hands 400] [--workers 3] [--chunk 12]
Same as run_arm3.py (hero id "hero", match id e3_<table>_s<seed>_r<rot> identical in every arm so arms pair on the same decks, six rotations, subprocess mode, validate_/sealed_ refused) with these differences:
  * at most 3 matches in parallel, and a chunk only starts while the 1-minute load is under 24 (waits inside this process);
  * seeds 601-620 have no precomputed lineup in the "listed" ghost tables (they hold seeds 1-140): the lineup of seed s is then the one of seed s - 600; the DECKS (seed 601 ...) are new. House tables draw their lineup from (name, seed) as always;
  * extra table files: pool/scenarios/pb_v0.json (develop_mirror_ev3sc_debug, develop_nfac) next to the old ones; the two mirror tables and develop_nfac use one lineup for all seeds.
Records: results/runs/ev3_<ARM_ID> and gz copy results/experiments/ev3/runs/<ARM_ID>.jsonl.gz."""
import argparse, gzip, json, os, sys, time
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_specs, dedupe_ids      # noqa: E402
from bench.scenarios import lineup, load_registry              # noqa: E402

FILES = ["mirror_v0", "mirror_v1", "ghost_v0", "house_v0", "ghost_shift_v0", "pb_v0"]
FIXED_LINEUP = {"develop_mirror_ev3g_debug", "develop_mirror_ev3sc_debug"}      # one lineup (seed 1) for every deck seed
GROUPS = {"shift123": ["develop_shift%d_%s" % (k, n) for k in (1, 2, 3) for n in ("field", "loose", "tight", "aggressive")],
          "ghost4": ["develop_ghost_field", "develop_ghost_loose", "develop_ghost_tight", "develop_ghost_aggressive"],
          "house5ref": ["develop_one_neutral", "develop_one_tight", "develop_one_loose", "develop_one_aggressive", "develop_mixed", "reference_bots"]}


def scenarios():
    out = {}
    for f in FILES:
        p = S2 / "pool/scenarios" / (f + ".json")
        if p.exists():
            for s in json.load(open(p))["scenarios"]:
                out[s["name"]] = s
    return out


CAP = 2                                           # matches in parallel, no load gate (coordinator rule)


def wait_load(limit=24, log=sys.stderr):
    while float(open("/proc/loadavg").read().split()[0]) >= limit:
        print("load %s >= %d, waiting" % (open("/proc/loadavg").read().split()[0], limit), file=log, flush=True)
        time.sleep(30)


def lineup_seed(scn, seed):
    if scn["name"] in FIXED_LINEUP:
        return 1
    if scn["kind"] == "listed" and str(seed) not in scn["lineups"]:
        return seed - 600
    return seed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm"); ap.add_argument("hero"); ap.add_argument("tables")
    ap.add_argument("--seeds", default="601-620"); ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--workers", type=int, default=3); ap.add_argument("--chunk", type=int, default=12)
    a = ap.parse_args()
    names = []
    for t in a.tables.split(","):
        names += GROUPS.get(t, [t])
    scn = scenarios()
    for n in names:
        assert n in scn and not n.startswith(("validate_", "sealed_")) and (not n.startswith("develop_shift") or int(a.seeds.split("-")[0]) >= 41) and scn[n]["split"] in ("develop", "reference"), n
    lo, hi = [int(x) for x in a.seeds.split("-")]
    hero = str((S2 / a.hero).resolve())
    if a.arm.startswith("h_"):
        os.environ["BENCH_HAND_ROWS"] = "1"
    if a.hero.rstrip("/").endswith("_debug") or "debug" in a.tables:
        os.environ["BENCH_COLLECT_DBG"] = "1"; os.environ["BENCH_EV_COLLECT"] = "1"
    reg = load_registry()
    specs = []
    for n in names:
        for seed in range(lo, hi + 1):
            opp = [str((S2 / p).resolve()) for p in lineup(scn[n], lineup_seed(scn[n], seed), reg)]
            oids = dedupe_ids([Path(o).name for o in opp])
            for rot in range(6):
                specs.append(MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=a.hands,
                                       match_id="e3_%s_s%d_r%d" % (n, seed, rot),
                                       tag={"table": n, "seed": seed, "rot": rot, "hero": "hero", "arm": a.arm}))
    recs = []
    excluded = 0
    for i in range(0, len(specs), a.chunk):
        part = run_specs(specs[i:i + a.chunk], run_id="ev3_" + a.arm, workers=min(a.workers, CAP), mode="subprocess", progress=False)
        for attempt in range(1, 4):                       # a match in which any seat had a time-out or an error is excluded and re-run (fresh run dir: the resume file would reuse it)
            badi = [j for j, r in enumerate(part) if r["status"] != "ok" or any(r.get("bot_errors", {}).values())]
            if not badi:
                break
            excluded += len(badi)
            print("excluded %d matches (time-out or error), re-run %d: %s" % (len(badi), attempt, [part[j]["spec"]["match_id"] for j in badi][:4]), flush=True)
            redo = run_specs([specs[i + j] for j in badi], run_id="ev3_%s_retry%d_c%d" % (a.arm, attempt, i // a.chunk), workers=min(a.workers, CAP), mode="subprocess", progress=False, resume=False)
            for j, r in zip(badi, redo):
                part[j] = r
        recs += part
        print("chunk", i // a.chunk + 1, "of", -(-len(specs) // a.chunk), time.strftime("%H:%M:%S"), flush=True)
    bad = [r for r in recs if r["status"] != "ok"]
    out = S2 / "results/experiments/ev3/runs"; out.mkdir(parents=True, exist_ok=True)
    with gzip.open(out / (a.arm + ".jsonl.gz"), "wt") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    json.dump({"arm": a.arm, "excluded_and_rerun": excluded, "still_bad_after_3_reruns": len([r for r in recs if r["status"] != "ok" or any(r.get("bot_errors", {}).values())])}, open(out / (a.arm + ".excluded.json"), "w"))
    print("DONE", a.arm, len(recs), "failed", len(bad), [(r["spec"]["match_id"], r.get("detail")) for r in bad][:3])


main()
