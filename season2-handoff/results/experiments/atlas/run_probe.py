"""Run ONE arm of the atlas paired comparison. Run from season2-handoff/.
  python results/experiments/atlas/run_probe.py base                  # base arm (B), once, reused by every probe
  python results/experiments/atlas/run_probe.py steal [--tables 0,1,2,3,4,5] [--mode subprocess] [--workers 8]
A = bots/variants/atlas_<name>_debug (same decisions as the release build, plus counters), B = bots/variants/atlas_base.
Same specs as bench.compare.build_specs (same seeds, tables, rotations, match ids), so records pair exactly.
Output: results/experiments/atlas/<name>/matches.jsonl.gz (all records of this arm, with `dbg` counters and `probe` firings)."""
import argparse, gzip, json, os, shutil, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2)); os.chdir(S2)
os.environ["BENCH_COLLECT_DBG"] = "1"; os.environ["BENCH_ATLAS_COLLECT"] = "1"
from bench.compare import build_specs
from bench.runner import run_specs

ap = argparse.ArgumentParser()
ap.add_argument("name"); ap.add_argument("--seeds", type=int, default=20); ap.add_argument("--hands", type=int, default=400)
ap.add_argument("--workers", type=int, default=8); ap.add_argument("--mode", default="subprocess")
ap.add_argument("--tables", default=None, help="comma list of indices into tables.json")
ap.add_argument("--table-file", default="results/experiments/atlas/tables.json")
ap.add_argument("--base", default="bots/variants/atlas_base"); ap.add_argument("--variant", default=None)
ap.add_argument("--debug-dir", default=None); ap.add_argument("--out", default=None)
a = ap.parse_args()
tables = json.load(open(a.table_file))
sel = [int(x) for x in a.tables.split(",")] if a.tables else list(range(len(tables)))
var = a.variant or "bots/variants/atlas_%s_debug" % a.name
isbase = a.name == "base"
specs = build_specs(str(Path(var).resolve()) if not isbase else "bots/variants/atlas_base", str(Path(a.base).resolve()),
                    [[str(Path(x).resolve()) for x in t] for t in tables], list(range(1, a.seeds + 1)), a.hands)
specs = [s for s in specs if s.tag["arm"] == ("B" if isbase else "A") and s.tag["table"] in sel]
out = Path(a.out) if a.out else S2 / "results/experiments/atlas" / a.name
out.mkdir(parents=True, exist_ok=True)
rid = "atlas_%s%s" % (a.name, "_docker" if a.mode == "docker" else "")
recs = run_specs(specs, run_id=rid, workers=a.workers, mode=a.mode, progress=False)
bad = [r for r in recs if r["status"] != "ok"]
with gzip.open(out / "matches.jsonl.gz", "wt") as f:
    for r in recs:
        f.write(json.dumps(r) + "\n")
print(a.name, "matches", len(recs), "failed", len(bad), [(r["spec"]["match_id"], r["detail"]) for r in bad][:3])
