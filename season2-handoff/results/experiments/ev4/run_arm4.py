"""One arm of the ev4 (formula corrections) tests. From season2-handoff/:
  nice -n 19 .venv/bin/python results/experiments/ev4/run_arm4.py ARM_ID HERO_DIR TABLES [--seeds 701-720] [--hands 400] [--chunk 48]
As results/experiments/ev3/run_arm3.py (same scenario files, hero id "hero", six rotations, subprocess mode, debug heroes run with the counter collectors), with:
  - ghost and shifted-ghost lineups for seeds 701-720 from results/experiments/ev4/scn_701.json (made by make_scn_701.py; the shared scenario files hold seeds 1-140 only);
  - match id e4_<table>_s<seed>_r<rot>, identical in every arm, so arms pair by (table, seed, rot) on the same decks;
  - the five-copy tables of ev5a2_debug / ev5a2m_debug from results/experiments/ev4/scn_mirror.json (the hero there is the crude squeezer or the base bot);
  - a fixed cap on matches in parallel and no load gate (the machine rule since 16 Dec, 15:20): the number is read before every chunk from results/experiments/ev4/workers.txt
    (1 to 3, never more than 3; 2 when the file is missing), so the cap can be lowered while something else of this worker runs. The first 912 matches (k_ev3g_shift, 192 of k_ev4_shift)
    ran under the old rule (4 in parallel, started only under a 1-minute load of 24);
  - a match in which any seat had a time-out or an error (status not ok, or a non-empty bot_errors list) is EXCLUDED and RE-RUN, at most twice; every excluded record is logged first
    in results/experiments/ev4/excluded.jsonl (arm, match id, status, errors), which the report counts;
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
    for s in json.load(open(S2 / "results/experiments/ev4/scn_mirror.json"))["scenarios"]:      # five copies of a build frozen for these tests (H1 of the squeezed-pot rule)
        assert s["name"] not in out
        out[s["name"]] = s
    return out


WORKERS_FILE = S2 / "results/experiments/ev4/workers.txt"
EXCLUDED = S2 / "results/experiments/ev4/excluded.jsonl"
CAP = 3


def workers_now():
    try:
        return max(1, min(CAP, int(WORKERS_FILE.read_text().split()[0])))
    except Exception:
        return 2


def is_bad(r):
    return r.get("status") != "ok" or any(v for v in (r.get("bot_errors") or {}).values())


def run_clean(specs, arm):
    """run_specs for one chunk; a match with a seat time-out or error is logged, dropped from the stored records and re-run (at most twice). Records come back in the order of `specs`."""
    run_id = "ev4_" + arm
    recs = run_specs(specs, run_id=run_id, workers=workers_now(), mode="subprocess", progress=False)
    for _attempt in range(2):
        bad = [i for i, r in enumerate(recs) if is_bad(r)]
        if not bad:
            break
        keys = {recs[i]["key"] for i in bad}
        with open(EXCLUDED, "a") as f:
            for i in bad:
                r = recs[i]
                f.write(json.dumps({"arm": arm, "match_id": r["spec"]["match_id"], "status": r.get("status"), "detail": r.get("detail"),
                                    "bot_errors": {b: e for b, e in (r.get("bot_errors") or {}).items() if e}, "time": time.strftime("%H:%M:%S")}) + "\n")
        jl = S2 / "results/runs" / run_id / "matches.jsonl"
        kept = [ln for ln in open(jl) if json.loads(ln)["key"] not in keys]
        tmp = jl.with_suffix(".jsonl.tmp")
        tmp.write_text("".join(kept))
        os.replace(tmp, jl)
        new = run_specs([specs[i] for i in bad], run_id=run_id, workers=workers_now(), mode="subprocess", progress=False)
        for i, r in zip(bad, new):
            recs[i] = r
        print("re-ran", len(bad), "matches with a seat time-out or error", flush=True)
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm"); ap.add_argument("hero"); ap.add_argument("tables")
    ap.add_argument("--seeds", default="701-720"); ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--chunk", type=int, default=48)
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
        recs += run_clean(specs[i:i + a.chunk], a.arm)
        tmp = out / (a.arm + ".jsonl.gz.tmp")
        with gzip.open(tmp, "wt") as f:
            for r in recs:
                f.write(json.dumps(r) + "\n")
        os.replace(tmp, out / (a.arm + ".jsonl.gz"))
        print("chunk", i // a.chunk + 1, "of", -(-len(specs) // a.chunk), time.strftime("%H:%M:%S"), flush=True)
    bad = [r for r in recs if is_bad(r)]
    print("DONE", a.arm, len(recs), "failed", len(bad), [(r["spec"]["match_id"], r.get("detail")) for r in bad][:3])


main()
