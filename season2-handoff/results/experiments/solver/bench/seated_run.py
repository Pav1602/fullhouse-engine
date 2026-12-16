"""One arm of the seated_count bench. From season2-handoff/:
  nice -n 19 .venv/bin/python results/experiments/solver/bench/seated_run.py ARM HERO_DIR forecast|ghost4 [--hands 400]
forecast: pool/scenarios/forecast_dev_v1 rule (rng = Random(int(sha256("forecast_dev_v1|<s>")[:8],16)).sample(sorted(8 develop bots), 5)), seeds 461-484, bots t01 t03 t05 t06 t08 t09 t11 t12 only.
ghost4: the four develop ghost tables (lineups for 461-470 from make_scn_461.py), seeds 461-470.
Six rotations, subprocess mode, ONE match at a time, match id sc_<table>_s<seed>_r<rot> identical in both arms (same decks). A match with a seat time-out or error is logged to excluded.jsonl, dropped and re-run (twice at most).
Records: results/experiments/solver/bench/runs/seated_<ARM>_<set>.jsonl.gz"""
import argparse, gzip, hashlib, json, os, random, sys, time
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_specs, dedupe_ids
DEV = ["t01_theory", "t03_rebuild", "t05_antiaggro", "t06_equity", "t08_tables", "t09_pressure", "t11_weekend_a", "t12_weekend_b"]
HERE = S2 / "results/experiments/solver/bench"; EXC = HERE / "seated_excluded.jsonl"
def bad(r): return r.get("status") != "ok" or any(v for v in (r.get("bot_errors") or {}).values())
def lineups(which):
    if which == "forecast":
        return {"forecast": {s: ["pool/forecast/" + n for n in random.Random(int(hashlib.sha256(("forecast_dev_v1|%d" % s).encode()).hexdigest()[:8], 16)).sample(sorted(DEV), 5)] for s in range(461, 485)}}
    out = {}
    for sc in json.load(open(HERE / "scn_461.json"))["scenarios"]:
        assert sc["name"].startswith("develop_ghost_") and not sc["name"].startswith(("validate_", "sealed_"))
        out[sc["name"]] = {int(s): L for s, L in sc["lineups"].items()}
    return out
def run_clean(specs, arm):
    rid = "seated_" + arm
    recs = run_specs(specs, run_id=rid, workers=1, mode="subprocess", progress=False)
    for _ in range(2):
        b = [i for i, r in enumerate(recs) if bad(r)]
        if not b: break
        keys = {recs[i]["key"] for i in b}
        with open(EXC, "a") as f:
            for i in b: f.write(json.dumps({"arm": arm, "match_id": recs[i]["spec"]["match_id"], "status": recs[i].get("status"), "detail": recs[i].get("detail"), "bot_errors": {k: v for k, v in (recs[i].get("bot_errors") or {}).items() if v}}) + "\n")
        jl = S2 / "results/runs" / rid / "matches.jsonl"; kept = [ln for ln in open(jl) if json.loads(ln)["key"] not in keys]; jl.write_text("".join(kept))
        new = run_specs([specs[i] for i in b], run_id=rid, workers=1, mode="subprocess", progress=False)
        for i, r in zip(b, new): recs[i] = r
        print("re-ran", len(b), flush=True)
    return recs
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("arm"); ap.add_argument("hero"); ap.add_argument("which"); ap.add_argument("--hands", type=int, default=400); a = ap.parse_args()
    hero = str((S2 / a.hero).resolve()); assert (Path(hero) / "bot.py").exists()
    specs = []
    for name, L in lineups(a.which).items():
        for seed, lin in L.items():
            opp = [str((S2 / p).resolve()) for p in lin]; assert not any(x in str(opp) for x in ("t02", "t04", "t07", "t10")); oids = dedupe_ids([Path(o).name for o in opp])
            for rot in range(6):
                specs.append(MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=a.hands, match_id="sc_%s_s%d_r%d" % (name, seed, rot),
                                       tag={"table": name, "seed": seed, "rot": rot, "hero": "hero", "arm": a.arm}))
    out = HERE / "runs"; out.mkdir(exist_ok=True); recs = []
    for i in range(0, len(specs), 12):
        recs += run_clean(specs[i:i + 12], a.arm)
        with gzip.open(out / ("seated_%s_%s.jsonl.gz" % (a.arm, a.which)), "wt") as f:
            for r in recs: f.write(json.dumps(r) + "\n")
        print("chunk", i // 12 + 1, "of", -(-len(specs) // 12), time.strftime("%H:%M:%S"), flush=True)
    print("DONE", a.arm, a.which, len(recs), "failed", sum(bad(r) for r in recs))
main()
