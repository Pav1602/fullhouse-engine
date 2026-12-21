"""The one loader for stored match records (the runner's own format: one JSON object per line, `bench/runner.py` header).

read_records(src)            src = a path to matches.jsonl / matches.jsonl.gz / a run folder, or a run id under RUNS_ROOT. Blank lines skipped.
load_runs(run_ids, ...)      several run ids (or paths) in order; later ids replace earlier ones with the same key when `key` is given (retry passes).
Filters: ok_only keeps status == "ok"; key = function(record) -> hashable, last record per key wins (dict order = first appearance).
Pure reading: no run is created, no file touched."""
import gzip, json
from pathlib import Path

S2_ROOT = Path(__file__).resolve().parent.parent
RUNS_ROOT = S2_ROOT / "results" / "runs"


def _path(src):
    p = Path(str(src))
    if not p.exists() and not p.is_absolute():
        p = RUNS_ROOT / str(src)
    if p.is_dir():
        p = p / "matches.jsonl"
    if not p.exists() and p.with_name(p.name + ".gz").exists():
        p = p.with_name(p.name + ".gz")
    return p


def read_records(src, ok_only=False, key=None):
    p = _path(src)
    if not p.exists():
        return []
    f = gzip.open(p, "rt") if p.name.endswith(".gz") else open(p)
    with f:
        recs = [json.loads(l) for l in f if l.strip()]
    if ok_only:
        recs = [r for r in recs if r.get("status") == "ok"]
    if key is not None:
        d = {}
        for r in recs:
            d[key(r)] = r
        recs = list(d.values())
    return recs


def load_runs(run_ids, ok_only=False, key=None):
    if isinstance(run_ids, (str, Path)):
        run_ids = [run_ids]
    recs = []
    for rid in run_ids:
        recs += read_records(rid)
    if ok_only:
        recs = [r for r in recs if r.get("status") == "ok"]
    if key is not None:
        d = {}
        for r in recs:
            d[key(r)] = r
        recs = list(d.values())
    return recs
