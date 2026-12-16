"""Replay the recorded 2026 request corpus (results/s9_equiv/records.jsonl.gz) through two bots; count differing replies (debug keys stripped).
  .venv/bin/python tools/solver/corpus_check.py FROZEN_BOT.py NEW_BOT.py [--limit 10000] [--workers 2]"""
import argparse, copy, gzip, importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
REC = S2 / "results/s9_equiv/records.jsonl.gz"

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path)); m = importlib.util.module_from_spec(spec); sys.path.insert(0, str(S2)); spec.loader.exec_module(m); return m

def strip(r):
    return {k: v for k, v in r.items() if not k.startswith("_dbg")} if isinstance(r, dict) else r

def replay(args):
    mid, states, bot = args
    m = load(bot, "r_" + str(abs(hash((mid, bot)))))
    assert m.decide({"type": "warmup"}) == {"ok": True}
    return [strip(m.decide(copy.deepcopy(s))) for s in states]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("--limit", type=int, default=10000); ap.add_argument("--workers", type=int, default=2)
    x = ap.parse_args(); by = {}
    with gzip.open(REC, "rt") as f:
        for line in f:
            d = json.loads(line); by.setdefault(d["m"], []).append(d["state"])
    mids, n = [], 0
    for m in sorted(by):
        if n >= x.limit: break
        mids.append(m); n += len(by[m])
    jobs = [(m, by[m], str(p)) for m in mids for p in (x.a, x.b)]
    with ProcessPoolExecutor(max_workers=x.workers) as ex: res = list(ex.map(replay, jobs))
    diff = 0
    for i, m in enumerate(mids):
        ra, rb = res[2 * i], res[2 * i + 1]; diff += sum(1 for p, q in zip(ra, rb) if p != q)
    print("matches %d requests %d differing replies %d" % (len(mids), n, diff))
main()
