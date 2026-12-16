"""One arm at one shift s on the develop_shift<s>_* scenarios (pool/scenarios/ghost_shift_v0.json), 4 scenarios x seeds x 6 rotations, 400 hands.
  .venv/bin/python -m tools.ghostfield.shift_run ARM BOT_DIR S [--seeds 1-10] [--collect ev|none] [--workers 6]
Match ids shift_s<S>_<scenario>_s<seed>_r<rot> (identical across arms at one S -> same decks, same ghost randomness).  Subprocess mode.
Records: results/runs/shift_<ARM>_s<S>, gzip copy results/experiments/shift/<ARM>_s<S>/matches.jsonl.gz."""
import argparse, gzip, json, os, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_specs, dedupe_ids          # noqa: E402
from bench.compare import hero_id                                    # noqa: E402

NAMES = ["field", "loose", "tight", "aggressive"]


def build_specs(hero, s, seeds, hands):
    by = {x["name"]: x for x in json.load(open(S2 / "pool/scenarios/ghost_shift_v0.json"))["scenarios"]}
    specs = []
    for ti, nm in enumerate(NAMES):
        scn = by["develop_shift%d_%s" % (s, nm)]
        assert scn["split"] == "develop"
        for seed in seeds:
            table = [str((S2 / p).resolve()) for p in scn["lineups"][str(seed)]]
            assert all("/ghosts_shifted/s%d/" % s in t for t in table)
            oid = dedupe_ids([Path(t).name for t in table]); hid = hero_id(hero, oid)
            for rot in range(6):
                specs.append(MatchSpec(bots=table[:rot] + [hero] + table[rot:], ids=oid[:rot] + [hid] + oid[rot:], seed=seed, hands=hands,
                                       match_id="shift_s%d_%s_s%d_r%d" % (s, nm, seed, rot),
                                       tag={"arm": None, "s": s, "table": ti, "rot": rot, "hero": hid, "seed": seed}))
    return specs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("arm"); ap.add_argument("bot"); ap.add_argument("s", type=int)
    ap.add_argument("--seeds", default="1-10"); ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--workers", type=int, default=6); ap.add_argument("--collect", default="none", choices=["ev", "none"])
    a = ap.parse_args()
    lo, hi = [int(x) for x in a.seeds.split("-")]
    if a.collect == "ev":
        os.environ["BENCH_COLLECT_DBG"] = "1"; os.environ["BENCH_EV_COLLECT"] = "1"
    specs = build_specs(str((S2 / a.bot).resolve()), a.s, list(range(lo, hi + 1)), a.hands)
    for sp in specs:
        sp.tag["arm"] = a.arm
    recs = run_specs(specs, run_id="shift_%s_s%d" % (a.arm, a.s), workers=min(a.workers, 6), mode="subprocess", progress=False)
    bad = [r for r in recs if r["status"] != "ok"]
    out = S2 / "results/experiments/shift" / ("%s_s%d" % (a.arm, a.s))
    out.mkdir(parents=True, exist_ok=True)
    with gzip.open(out / "matches.jsonl.gz", "wt") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    print("DONE", a.arm, a.s, len(recs), "failed", len(bad), [(r["spec"]["match_id"], r.get("detail")) for r in bad][:3])
