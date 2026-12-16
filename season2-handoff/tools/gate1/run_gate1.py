"""Gate 1 match driver (subprocess mode or docker mode).  From season2-handoff/:
  .venv/bin/python -m tools.gate1.run_gate1 --family house|ghost --arm skb8|ev2g|twin --seeds 201-240 [--scenarios a,b] [--runid-tag ext] [--workers 10]
        [--mode subprocess|docker] [--only scenario:seed:rot,...] [--ghost-root DIR]
Heroes are the FROZEN copies (results/gate1/frozen/): skb8 = skantbot8, ev2g = ev2g_debug (debug counters collected), twin = ev2g (release).
Hero id is always "hero"; match id g1_<scenario>_s<seed>_r<rot> (same in both arms); tag {scenario, seed, rot, hero, arm}; 400 hands; all six rotations.
Run id g1_<sub|sbx>_<tag>_<family> (tag = arm, or ext_<arm> with --runid-tag ext).  One batch per scenario; the 1-minute load is read before each batch
(10 workers, 6 if load > 22).  Only validate_* scenarios are accepted (never sealed_*, never develop_*)."""
import argparse, json, os, shutil, sys, time
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_specs, dedupe_ids          # noqa: E402
from bench.scenarios import lineup, load_registry                  # noqa: E402

FROZEN = S2 / "results" / "gate1" / "frozen"
HEROES = {"skb8": "skantbot8", "ev2g": "ev2g_debug", "twin": "ev2g"}


def scenarios(family):
    f = "pool/scenarios/house_v0.json" if family == "house" else "pool/scenarios/ghost_validate_v0.json"
    pre = "validate_" if family == "house" else "validate_ghost_"
    out = [s for s in json.load(open(S2 / f))["scenarios"] if s["name"].startswith(pre)]
    for s in out:
        assert s["split"] == "validate" and not s["name"].startswith("sealed_"), s["name"]
    return out


def opp_dirs(scn, seed, reg, ghost_root=None):
    paths = lineup(scn, seed, reg)
    out = []
    for p in paths:
        if ghost_root and "ghosts/bots/" in p:
            out.append(str((Path(ghost_root) / Path(p).name).resolve()))
        else:
            out.append(str((S2 / p).resolve()))
    return out


def build(scn, hero, arm, seeds, hands, reg, ghost_root=None, only=None):
    specs = []
    for seed in seeds:
        opp = opp_dirs(scn, seed, reg, ghost_root)
        oids = dedupe_ids([Path(o).name for o in opp])
        for rot in range(6):
            if only is not None and (scn["name"], seed, rot) not in only:
                continue
            specs.append(MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=hands,
                                   match_id="g1_%s_s%d_r%d" % (scn["name"], seed, rot),
                                   tag={"scenario": scn["name"], "seed": seed, "rot": rot, "hero": "hero", "arm": arm}))
    return specs


BACKUP = S2 / "results" / "gate1" / "backup"


def backup(rid):
    src = S2 / "results" / "runs" / rid / "matches.jsonl"
    if src.exists():
        BACKUP.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, BACKUP / (rid + ".jsonl"))


def restore(rid):
    """results/runs/<rid>/matches.jsonl is rebuilt from the backup copy when it is missing or shorter (resume then skips finished matches)."""
    b = BACKUP / (rid + ".jsonl")
    dst = S2 / "results" / "runs" / rid / "matches.jsonl"
    if b.exists() and (not dst.exists() or dst.stat().st_size < b.stat().st_size):
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(b, dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", required=True, choices=["house", "ghost"]); ap.add_argument("--arm", required=True, choices=list(HEROES))
    ap.add_argument("--seeds", required=True); ap.add_argument("--scenarios", default=None); ap.add_argument("--runid-tag", default="")
    ap.add_argument("--workers", type=int, default=10); ap.add_argument("--mode", default="subprocess", choices=["subprocess", "docker"])
    ap.add_argument("--only", default=None); ap.add_argument("--ghost-root", default=None); ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--runid", default=None)
    a = ap.parse_args()
    lo, hi = [int(x) for x in a.seeds.split("-")]
    assert a.workers <= 10
    hero = str(FROZEN / HEROES[a.arm])
    assert (Path(hero) / "bot.py").exists()
    scns = scenarios(a.family)
    if a.scenarios:
        want = a.scenarios.split(",")
        assert all(w in {s["name"] for s in scns} for w in want), want
        scns = [s for s in scns if s["name"] in want]
    only = None
    if a.only:
        only = {(x.split(":")[0], int(x.split(":")[1]), int(x.split(":")[2])) for x in a.only.split(",")}
    reg = load_registry()
    rid = a.runid or ("g1_%s_%s_%s" % ("sub" if a.mode == "subprocess" else "sbx", ("%s_" % a.runid_tag if a.runid_tag else "") + a.arm, a.family))
    if a.arm == "ev2g":
        os.environ["BENCH_COLLECT_DBG"] = "1"
    else:
        os.environ.pop("BENCH_COLLECT_DBG", None)
    os.environ.pop("BENCH_EV_COLLECT", None)
    for scn in scns:
        specs = build(scn, hero, a.arm, range(lo, hi + 1), a.hands, reg, a.ghost_root, only)
        if not specs:
            continue
        load = os.getloadavg()[0]
        w = min(a.workers, 6) if load > 22 else a.workers
        print("%s batch %s n=%d workers=%d load1=%.1f" % (rid, scn["name"], len(specs), w, load), flush=True)
        recs = None
        for attempt in range(4):
            restore(rid)
            try:
                recs = run_specs(specs, run_id=rid, workers=w, mode=a.mode, progress=False)
                break
            except Exception as e:           # e.g. another job removed results/runs/g1_* under us (happened once, 02:26:47): resume from the backup
                print("  batch error (attempt %d): %r; restoring from backup and retrying" % (attempt + 1, e), flush=True)
                time.sleep(20)
        if recs is None:
            sys.exit("batch failed 4 times: %s %s" % (rid, scn["name"]))
        backup(rid)
        bad = [r for r in recs if r["status"] != "ok"]
        print("  done", len(recs), "failed", len(bad), [(r["spec"]["match_id"], r.get("detail")) for r in bad][:2], flush=True)
    print("RUN_DONE", rid, flush=True)


if __name__ == "__main__":
    main()
