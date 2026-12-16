"""Run ONE arm of the ev2 tests. Run from season2-handoff/:
   .venv/bin/python results/experiments/ev2/run_arm.py NAME BOT_DIR ROLE TABLES [--seeds 21-40] [--hands 400] [--workers 10]
ROLE A = the arm under test (hero = BOT_DIR), ROLE B = the base arm (hero = bots/variants/base_flags_off); TABLES = comma list of indices into tables_all.json
(0-4 develop_ tables, 5 reference_bots, 6-8 re-raise defender tables, 9 blind_caller x5, 10 blind_raiser x5). Specs are exactly bench.compare.build_specs's (same
match ids, seeds, ids and tags as a paired compare), so an A arm and a B arm run separately pair by (table, seed, rotation). Records: results/runs/ev2_NAME and
a gzip copy in results/experiments/ev2/NAME/. Debug bundles run with the counter collectors (BENCH_COLLECT_DBG, BENCH_EV_COLLECT)."""
import argparse, gzip, json, os, shutil, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from bench.compare import build_specs                       # noqa: E402
from bench.runner import run_specs                          # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("name"); ap.add_argument("bot"); ap.add_argument("role", choices=["A", "B"]); ap.add_argument("tables")
ap.add_argument("--seeds", default="21-40"); ap.add_argument("--hands", type=int, default=400); ap.add_argument("--workers", type=int, default=10)
ap.add_argument("--base", default="bots/variants/base_flags_off")
a = ap.parse_args()
lo, hi = [int(x) for x in a.seeds.split("-")]
tables = json.loads((Path(__file__).parent / "tables_all.json").read_text())
tables = [[str((S2 / t).resolve()) for t in tab] for tab in tables]
idx = {int(x) for x in a.tables.split(",")}
specs = build_specs(str((S2 / a.bot).resolve()), str((S2 / a.base).resolve()), tables, list(range(lo, hi + 1)), a.hands)
specs = [s for s in specs if s.tag["arm"] == a.role and s.tag["table"] in idx]
if a.role == "A" and a.bot.rstrip("/").endswith("_debug") or a.bot.rstrip("/").endswith("_debug"):
    os.environ["BENCH_COLLECT_DBG"] = "1"
    os.environ["BENCH_EV_COLLECT"] = "1"
run_id = "ev2_" + a.name
recs = run_specs(specs, run_id=run_id, workers=min(a.workers, 10), mode="subprocess")
bad = [r for r in recs if r["status"] != "ok"]
out = Path(__file__).parent / a.name
out.mkdir(parents=True, exist_ok=True)
with gzip.open(out / "matches.jsonl.gz", "wt") as f:
    for r in recs:
        f.write(json.dumps(r) + "\n")
(out / "done.json").write_text(json.dumps({"name": a.name, "bot": a.bot, "role": a.role, "tables": sorted(idx), "n": len(recs), "failed": len(bad)}))
print("DONE", a.name, len(recs), "failed", len(bad))
