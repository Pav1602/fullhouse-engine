"""One arm of the ev4 (formula corrections) tests. From season2-handoff/:
  nice -n 19 .venv/bin/python results/experiments/ev4/run_arm4.py ARM_ID HERO_DIR TABLES [--seeds 701-720] [--hands 400] [--workers 4] [--chunk 24]
As results/experiments/ev3/run_arm3.py (same scenario files, hero id "hero", six rotations, subprocess mode, debug heroes run with the counter collectors), with:
  - ghost and shifted-ghost lineups for seeds 701-720 from results/experiments/ev4/scn_701.json (made by make_scn_701.py; the shared scenario files hold seeds 1-140 only);
  - match id e4_<table>_s<seed>_r<rot>, identical in every arm, so arms pair by (table, seed, rot) on the same decks;
  - at most 4 matches in parallel; before every chunk the 1-minute load must be under 24 (waits inside this process);
  - records in results/runs/ev4_<ARM_ID> (resumable) and a gz copy results/experiments/ev4/runs/<ARM_ID>.jsonl.gz rewritten after every chunk.
TABLES = comma list of scenario names or groups shift123, ghost4, house5ref, mir5 (five-of-us mirror, crude re-raisers, both defenders, sticky re-raiser), steal2 (the two mirror tables of finding 3).
validate_* and sealed_* names are refused; third-party bots are never run."""
import argparse, gzip, json, os, sys, time
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_specs, dedupe_ids      # noqa: E402
from bench.scenarios import lineup, load_registry              # noqa: E402

FILES = ["mirror_v0", "mirror_v1", "ghost_v0", "house_v0", "ghost_shift_v0"]
GROUPS = {"shift123": ["develop_shift%d_%s" % (k, n) for k in (1, 2, 3) for n in ("field", "loose", "tight", "aggressive")],
          "ghost4": ["develop_ghost_field", "develop_ghost_loose", "develop_ghost_tight", "develop_ghost_aggressive"],
          "house5ref": ["develop_one_neutral", "develop_one_tight", "develop_one_loose", "develop_one_aggressive", "develop_mixed", "reference_bots"],
          "mir5": ["develop_mirror_ev3g_debug", "develop_mirror_atlas_reraise", "develop_mirror_defender_call", "develop_mirror_defender_raise", "develop_mirror_sticky_reraiser"],
          "steal2": ["develop_mirror_ev2g", "develop_mirror_atlas_reraise"]}


def scenarios():
    out = {}
    for f in FILES:
        for s in json.load(open(S2 / "pool/scenarios" / (f + ".json")))["scenarios"]:
            out[s["name"]] = s
    for s in json.load(open(S2 / "results/experiments/ev4/scn_701.json"))["scenarios"]:
        base = dict(out[s["name"]])
        assert not set(base["lineups"]) & set(s["lineups"])
        base["lineups"] = dict(base["lineups"], **s["lineups"])
        out[s["name"]] = base
    return out


def wait_load(limit=24, log=sys.stderr):
    while float(open("/proc/loadavg").read().split()[0]) >= limit:
        print("load %s >= %d, waiting" % (open("/proc/loadavg").read().split()[0], limit), file=log, flush=True)
        time.sleep(30)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm"); ap.add_argument("hero"); ap.add_argument("tables")
    ap.add_argument("--seeds", default="701-720"); ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--workers", type=int, default=4); ap.add_argument("--chunk", type=int, default=24)
    a = ap.parse_args()
    names = []
    for t in a.tables.split(","):
        names += GROUPS.get(t, [t])
    scn = scenarios()
    for n in names:
        assert n in scn and not n.startswith(("validate_", "sealed_")) and scn[n]["split"] in ("develop", "reference"), n
    lo, hi = [int(x) for x in a.seeds.split("-")]
    assert lo >= 701, "the ev4 tests use fresh seeds 701 and up"
    hero = str((S2 / a.hero).resolve())
    assert (Path(hero) / "bot.py").exists(), hero
    if a.hero.rstrip("/").endswith("_debug"):
        os.environ["BENCH_COLLECT_DBG"] = "1"; os.environ["BENCH_EV_COLLECT"] = "1"
    reg = load_registry()
    specs = []
    for n in names:
        for seed in range(lo, hi + 1):
            mirror = n.startswith("develop_mirror_")         # mirror tables hold one lineup for all seeds (five copies of one bot); the deck seed still varies
            opp = [str((S2 / p).resolve()) for p in lineup(scn[n], (1 if mirror else seed), reg)]
            oids = dedupe_ids([Path(o).name for o in opp])
            for rot in range(6):
                specs.append(MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=a.hands,
                                       match_id="e4_%s_s%d_r%d" % (n, seed, rot),
                                       tag={"table": n, "seed": seed, "rot": rot, "hero": "hero", "arm": a.arm}))
    out = S2 / "results/experiments/ev4/runs"; out.mkdir(parents=True, exist_ok=True)
    recs = []
    for i in range(0, len(specs), a.chunk):
        wait_load()
        recs += run_specs(specs[i:i + a.chunk], run_id="ev4_" + a.arm, workers=min(a.workers, 4), mode="subprocess", progress=False)
        tmp = out / (a.arm + ".jsonl.gz.tmp")
        with gzip.open(tmp, "wt") as f:
            for r in recs:
                f.write(json.dumps(r) + "\n")
        os.replace(tmp, out / (a.arm + ".jsonl.gz"))
        print("chunk", i // a.chunk + 1, "of", -(-len(specs) // a.chunk), time.strftime("%H:%M:%S"), flush=True)
    bad = [r for r in recs if r["status"] != "ok"]
    print("DONE", a.arm, len(recs), "failed", len(bad), [(r["spec"]["match_id"], r.get("detail")) for r in bad][:3])


main()
