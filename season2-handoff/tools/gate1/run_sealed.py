"""Sealed look after Gate 1, HOUSE family only (EXPERIMENTS.md, "Sealed look after Gate 1").  From season2-handoff/:
  .venv/bin/python -m tools.gate1.run_sealed --arm skb8|ev2g --unseal "Gate 1 sealed look, one run, plan in EXPERIMENTS.md"
bench/scorecard.py (the documented guarded way, --unseal REASON -> SEALED_LOG.md) can only run seeds 1..N, so it cannot run seeds 301-340; this driver keeps the same
contract: it refuses without --unseal, writes the SEALED_LOG.md line (bench.scenarios.sealed_log) before the first match, and accepts only the allow-list below
(sealed_one_station, sealed_one_trapper; seeds 301-340; 400 hands; heroes skantbot8 / ev2g_debug frozen; subprocess; <= 8 workers; waits while load1 > 24).
Hero id "hero"; match id sealed_<scenario>_s<seed>_r<rot> (same in both arms).  A failed match is re-run with the same spec (resume skips every ok record, so no
completed match is ever run twice)."""
import argparse, datetime, json, os, sys, time
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_specs, dedupe_ids          # noqa: E402
from bench.scenarios import lineup, load_registry, sealed_log      # noqa: E402
from tools.gate1.run_gate1 import FROZEN, HEROES, backup, restore  # noqa: E402

ALLOWED = ["sealed_one_station", "sealed_one_trapper"]
SEEDS = range(301, 341)
REASON = "Gate 1 sealed look, one run, plan in EXPERIMENTS.md"

ap = argparse.ArgumentParser()
ap.add_argument("--arm", required=True, choices=["skb8", "ev2g"]); ap.add_argument("--unseal", default=None); ap.add_argument("--workers", type=int, default=8)
a = ap.parse_args()
if not a.unseal:
    sys.exit('REFUSED: sealed scenarios; pass --unseal "<reason>" (logged in SEALED_LOG.md).')
assert a.workers <= 8
rid = "sealed_sub_%s_house" % a.arm
hero = str(FROZEN / HEROES[a.arm])
assert (Path(hero) / "bot.py").exists()
scns = [s for s in json.load(open(S2 / "pool/scenarios/house_v0.json"))["scenarios"] if s["name"] in ALLOWED]
assert len(scns) == 2 and all(s["split"] == "sealed" for s in scns)
reg = load_registry()
if a.arm == "ev2g":
    os.environ["BENCH_COLLECT_DBG"] = "1"
else:
    os.environ.pop("BENCH_COLLECT_DBG", None)
os.environ.pop("BENCH_EV_COLLECT", None)
sealed_log("%s | %s | seeds=301-340 | hands=400 | bot=%s | run=%s | reason: %s" % (
    datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%SZ"), ",".join(ALLOWED), HEROES[a.arm], rid, a.unseal))
for scn in scns:
    specs = []
    for seed in SEEDS:
        opp = [str((S2 / p).resolve()) for p in lineup(scn, seed, reg)]
        oids = dedupe_ids([Path(o).name for o in opp])
        for rot in range(6):
            specs.append(MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=400,
                                   match_id="sealed_%s_s%d_r%d" % (scn["name"], seed, rot),
                                   tag={"scenario": scn["name"], "seed": seed, "rot": rot, "hero": "hero", "arm": a.arm}))
    for attempt in range(4):
        while os.getloadavg()[0] > 24:
            time.sleep(30)
        restore(rid)
        try:
            recs = run_specs(specs, run_id=rid, workers=a.workers, mode="subprocess", progress=False)
        except Exception as e:
            print("batch error", repr(e), flush=True); time.sleep(20); continue
        bad = [r for r in recs if r["status"] != "ok"]
        print(rid, scn["name"], "attempt", attempt + 1, "matches", len(recs), "failed", len(bad), flush=True)
        backup(rid)
        if not bad:
            break
print("RUN_DONE", rid, flush=True)
