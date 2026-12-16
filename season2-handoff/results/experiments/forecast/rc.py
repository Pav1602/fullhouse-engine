"""Real-code bench driver. Run from season2-handoff/ with the container shim first on PATH (see real-code-bench.md):
  .venv/bin/python results/experiments/realcode/rc.py NAME BOT_DIR SCENARIO SEEDS [--workers 8] [--mode docker-pool]
SEEDS "1-24". Hero id is always "hero" (so every arm has the same shim seed and the same id in the action log); match id
rc_<scenario>_s<seed>_r<rot> does not depend on the arm. Hero sits in all six seats against the scenario's five opponents.
Run id rc_<NAME>_<scenario>; records resume from results/runs/<run id>/matches.jsonl; a gzip copy goes to
results/experiments/realcode/<NAME>_<scenario>/matches.jsonl.gz."""
import argparse, gzip, json, os, subprocess, sys, time, shutil
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from bench import runner as R                         # noqa
from bench.runner import MatchSpec, run_specs, dedupe_ids    # noqa
from bench.scenarios import load_scenarios, lineup, load_registry   # noqa

HERE = Path(__file__).resolve().parent

def _ensure(self):
    if self.proc is None or self.proc.poll() is not None:
        env = {**self.env, "BENCH_POOL_LABEL": self.label, "BENCH_POOL_SHIM": str(self.run_dir / ("shim_" + self.label))}
        self.log = open(self.run_dir / ("poolworker_%s.log" % self.label), "a")
        self.proc = subprocess.Popen([sys.executable, str(HERE / "fcworker.py")], cwd=str(S2), env=env, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=self.log, text=True, start_new_session=True)
        self.seq = 0
R._PoolSlot._ensure = _ensure

GATE1 = {"validate_field", "validate_clones", "validate_strong_partial"}
GATE1_HEROES = {str((S2 / "results/gate1/frozen" / n).resolve()) for n in ("skantbot8", "ev2g", "ev2g_debug")}

def build(hero, scenario, seeds, hands=400, scen_file="pool/scenarios/field_v0.json", unseal=None):
    scn = [s for s in load_scenarios(S2 / scen_file) if s["name"] == scenario][0]
    # only develop_ scenarios, except the three Gate 1 validate scenarios with the three frozen Gate 1 bots (lead's instruction 2026-12-16); never sealed
    if scn["split"] == "sealed":      # the one sealed look: only sealed_field, from field_sealed_v0.json, the two frozen Gate 1 bots, with a reason (lead, 2026-12-16)
        assert unseal and scenario == "sealed_field" and scen_file.endswith("field_sealed_v0.json") and str((S2 / hero).resolve()) in GATE1_HEROES, "sealed guard"
    else:
      assert scenario.startswith("develop_") or (scenario in GATE1 and str((S2 / hero).resolve()) in GATE1_HEROES and scn["split"] == "validate"), scenario
    reg = load_registry()
    hero = str((S2 / hero).resolve())
    specs = []
    for seed in seeds:
        opp = [str((S2 / p).resolve()) for p in lineup(scn, seed, reg)]
        oids = dedupe_ids([Path(o).name for o in opp])
        for rot in range(6):
            specs.append(MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=oids[:rot] + ["hero"] + oids[rot:], seed=seed, hands=hands,
                                   match_id="rc_%s_s%d_r%d" % (scenario, seed, rot),
                                   tag={"scenario": scenario, "seed": seed, "rot": rot, "hero": "hero"}))
    return specs

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("bot"); ap.add_argument("scenario"); ap.add_argument("seeds")
    ap.add_argument("--workers", type=int, default=8); ap.add_argument("--mode", default="docker-pool")
    ap.add_argument("--hands", type=int, default=400)
    ap.add_argument("--unseal", default=None); ap.add_argument("--scen-file", default="pool/scenarios/field_v0.json"); ap.add_argument("--run-id", default=None)
    ap.add_argument("--only", default=None, help="comma list seed:rot, run only these matches")
    a = ap.parse_args()
    lo, hi = [int(x) for x in a.seeds.split("-")]
    specs = build(a.bot, a.scenario, range(lo, hi + 1), a.hands, a.scen_file, a.unseal)
    if a.unseal and not (S2 / "results/runs" / (a.run_id or "x") / "matches.jsonl").exists():     # log once per run id, before any match starts
        import datetime
        from bench.scenarios import sealed_log
        sealed_log("%s | %s | seeds=%d-%d | hands=%d | bot=%s | run=%s | reason: %s" % (datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%SZ"), a.scenario, lo, hi, a.hands, Path(a.bot).name, a.run_id, a.unseal.replace("_", " ")))
    if a.only:
        keep = {tuple(int(y) for y in x.split(":")) for x in a.only.split(",")}
        specs = [sp for sp in specs if (sp.tag["seed"], sp.tag["rot"]) in keep]
    rid = a.run_id or "rc_%s_%s" % (a.name, a.scenario)
    t0 = time.time()
    recs = run_specs(specs, run_id=rid, workers=a.workers, mode=a.mode, progress=False)
    bad = [r for r in recs if r["status"] != "ok"]
    out = HERE / ("%s_%s" % (a.name, a.scenario)); out.mkdir(parents=True, exist_ok=True)
    with gzip.open(out / "matches.jsonl.gz", "wt") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    print("DONE %s seeds %s matches %d failed %d wall %.0fs load %s" % (rid, a.seeds, len(recs), len(bad), time.time() - t0, os.getloadavg()[0]), flush=True)
