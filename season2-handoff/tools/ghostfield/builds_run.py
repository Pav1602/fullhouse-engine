"""Run ONE arm of a paired comparison on the develop_ghost_* scenarios (pool/scenarios/ghost_v0.json). From season2-handoff/:
  .venv/bin/python -m tools.ghostfield.builds_run NAME BOT_DIR ROLE [--seeds 1-20] [--hands 400] [--workers 8] [--collect ev|atlas|none]
ROLE B = base arm (hero = bots/variants/base_flags_off, no collectors); ROLE A = the build under test.  Specs: for every scenario (table index 0-3),
seed, rotation 0-5: the five ghosts of lineups[seed] (pool/scenarios lineup) plus the hero in seat `rot`; same decks (seed) in both arms, match id
gfb_<scenario>_s<seed>_r<rot>, tag {arm, table, rot, hero, seed}.  Subprocess mode only (our own code and our own ghosts).
Records: results/runs/gfb_NAME, gzip copy results/experiments/ghostfield/builds/NAME/matches.jsonl.gz."""
import argparse, gzip, json, os, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_specs, dedupe_ids          # noqa: E402
from bench.compare import hero_id                                    # noqa: E402

SCN = ["develop_ghost_field", "develop_ghost_loose", "develop_ghost_tight", "develop_ghost_aggressive"]


def build_specs(hero, role, seeds, hands):
    d = json.load(open(S2 / "pool/scenarios/ghost_v0.json"))
    by = {s["name"]: s for s in d["scenarios"]}
    specs = []
    for ti, name in enumerate(SCN):
        assert name.startswith("develop_ghost_") and by[name]["split"] == "develop"
        for seed in seeds:
            table = [str((S2 / p).resolve()) for p in by[name]["lineups"][str(seed)]]
            opp_ids = dedupe_ids([Path(t).name for t in table])
            hid = hero_id(hero, opp_ids)
            for rot in range(6):
                specs.append(MatchSpec(bots=table[:rot] + [hero] + table[rot:], ids=opp_ids[:rot] + [hid] + opp_ids[rot:], seed=seed, hands=hands,
                                       match_id="gfb_%s_s%d_r%d" % (name, seed, rot),
                                       tag={"arm": role, "table": ti, "rot": rot, "hero": hid, "seed": seed}))
    return specs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("bot"); ap.add_argument("role", choices=["A", "B"])
    ap.add_argument("--seeds", default="1-20"); ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--workers", type=int, default=8); ap.add_argument("--collect", default="none", choices=["ev", "atlas", "none"])
    a = ap.parse_args()
    lo, hi = [int(x) for x in a.seeds.split("-")]
    if a.collect != "none":
        os.environ["BENCH_COLLECT_DBG"] = "1"
        os.environ["BENCH_EV_COLLECT" if a.collect == "ev" else "BENCH_ATLAS_COLLECT"] = "1"
    specs = build_specs(str((S2 / a.bot).resolve()), a.role, list(range(lo, hi + 1)), a.hands)
    recs = run_specs(specs, run_id="gfb_" + a.name, workers=min(a.workers, 8), mode="subprocess", progress=False)
    bad = [r for r in recs if r["status"] != "ok"]
    out = S2 / "results/experiments/ghostfield/builds" / a.name
    out.mkdir(parents=True, exist_ok=True)
    with gzip.open(out / "matches.jsonl.gz", "wt") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    print("DONE", a.name, len(recs), "failed", len(bad), [(r["spec"]["match_id"], r.get("detail")) for r in bad][:3])
