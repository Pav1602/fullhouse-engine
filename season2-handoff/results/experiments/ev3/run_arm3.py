"""One arm of the ev3 tests. From season2-handoff/:
  .venv/bin/python results/experiments/ev3/run_arm3.py ARM_ID HERO_DIR TABLES [--seeds 21-40] [--hands 400] [--workers 6] [--chunk 12]
TABLES = comma list of scenario names (mirror_v0 / mirror_v1 / ghost_v0 / house_v0 json files in pool/scenarios), or a group: ghost4, house5ref (= develop_one_{neutral,tight,loose,aggressive},
develop_mixed, reference_bots). validate_* and sealed_* names are refused. Hero id is always "hero"; match id e3_<table>_s<seed>_r<rot> (identical in every arm, so arms pair
by (table, seed, rot) on the same decks); six rotations; subprocess mode (all bots are our own code).
Before every chunk of matches the 1-minute load must be under 24 (waits inside this process). Hero dirs ending in _debug run with the counter collectors.
Records: results/runs/ev3_<ARM_ID> and gz copy results/experiments/ev3/runs/<ARM_ID>.jsonl.gz."""
import argparse, gzip, json, os, sys, time
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_specs, dedupe_ids      # noqa: E402
from bench.scenarios import lineup, load_registry              # noqa: E402

FILES = ["mirror_v0", "mirror_v1", "ghost_v0", "house_v0", "ghost_shift_v0", "forecast_ev7_v0"]
MIRROR_FIXED = {"develop_mirror_ev2g", "develop_mirror_atlas_reraise", "develop_mirror_atlas_fourbet", "develop_mirror_defender_call", "develop_mirror_defender_raise", "develop_mirror_atlas_steal_all", "develop_mirror_base_flags_off", "develop_mirror_sticky_reraiser", "develop_mirror_ev3_rr_min_ind_debug", "develop_mirror_ev3g_debug", "develop_mirror_ev5a_debug", "develop_mirror_ev5b_debug", "develop_mirror_ev6_debug", "develop_mirror_ev6b_debug", "develop_mirror_ev7_debug", "develop_mirror_ev7b_debug"}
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


def wait_load(limit=24, log=sys.stderr):
    if os.environ.get("ARM_NO_GATE"):          # fixed cap per worker (2 matches), no load gate
        return
    while float(open("/proc/loadavg").read().split()[0]) >= limit:
        print("load %s >= %d, waiting" % (open("/proc/loadavg").read().split()[0], limit), file=log, flush=True)
        time.sleep(30)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm"); ap.add_argument("hero"); ap.add_argument("tables")
    ap.add_argument("--seeds", default="21-40"); ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--workers", type=int, default=6); ap.add_argument("--chunk", type=int, default=12)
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
            opp = [str((S2 / p).resolve()) for p in lineup(scn[n], (seed if n not in MIRROR_FIXED else 1), reg)]   # mirror tables hold one lineup for all seeds (checked: 1 distinct lineup of 40); the deck seed still varies
            oids = dedupe_ids([Path(o).name for o in opp])
            for rot in range(6):
                specs.append(MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=a.hands,
                                       match_id="e3_%s_s%d_r%d" % (n, seed, rot),
                                       tag={"table": n, "seed": seed, "rot": rot, "hero": "hero", "arm": a.arm}))
    recs = []
    for i in range(0, len(specs), a.chunk):
        wait_load()
        recs += run_specs(specs[i:i + a.chunk], run_id="ev3_" + a.arm, workers=min(a.workers, 6), mode="subprocess", progress=False)
        print("chunk", i // a.chunk + 1, "of", -(-len(specs) // a.chunk), time.strftime("%H:%M:%S"), flush=True)
    bad = [r for r in recs if r["status"] != "ok"]
    out = S2 / "results/experiments/ev3/runs"; out.mkdir(parents=True, exist_ok=True)
    with gzip.open(out / (a.arm + ".jsonl.gz"), "wt") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    print("DONE", a.arm, len(recs), "failed", len(bad), [(r["spec"]["match_id"], r.get("detail")) for r in bad][:3])


main()
