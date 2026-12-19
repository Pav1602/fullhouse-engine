"""Standard play unchanged: each rebuilt `<b>_t_debug` (flags of the frozen original + reanchor=on, results/experiments/statebench/builds/) against frozen `<b>_debug` on the stored decision corpus
(results/s9_equiv/records.jsonl.gz, first 10,000+ requests, as results/experiments/reset/ev8t/t1_corpus.py). Compares action+amount and the _dbg counters without timing keys.
From season2-handoff/: PYTHONHASHSEED=0 nice -n 19 .venv/bin/python results/experiments/statebench/t1_corpus.py"""
import copy, gzip, importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
F = S2 / "results/experiments/ev3/frozen"; B = S2 / "results/experiments/statebench/builds"
RECORDS = S2 / "results/s9_equiv/records.jsonl.gz"
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def replay(args):
    mid, states, bundle, tag = args
    m = load(bundle, "r_%s_%s" % (mid, tag))
    assert m.decide({"type": "warmup"}) == {"ok": True}
    return [m.decide(copy.deepcopy(s)) for s in states]
def core(r): return (r.get("action"), r.get("amount")) if isinstance(r, dict) else r
def dbgnt(r):
    d = (r.get("_dbg") or {}) if isinstance(r, dict) else {}
    return {k: v for k, v in d.items() if not k.startswith("t_") and "_us" not in k and "timing" not in k}
def main():
    by = {}
    with gzip.open(RECORDS, "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line); by.setdefault(d["m"], []).append(d["state"])
    mids, n = [], 0
    for m in sorted(by):
        if n >= 10_000: break
        mids.append(m); n += len(by[m])
    out = {}
    with ProcessPoolExecutor(max_workers=5) as ex:
        for b in ("ev3g", "ev8c", "ev8f", "ev9e"):
            jobs = [(m, by[m], p, t) for m in mids for p, t in ((F / (b + "_debug") / "bot.py", "o"), (B / (b + "_t_debug") / "bot.py", "n"))]
            res = list(ex.map(replay, jobs))
            cmp = d_act = d_dbg = 0; kinds = {}
            for i in range(0, len(res), 2):
                for x, y in zip(res[i], res[i + 1]):
                    cmp += 1
                    if core(x) != core(y): d_act += 1; k = "%s->%s" % (core(x)[0], core(y)[0]); kinds[k] = kinds.get(k, 0) + 1
                    if dbgnt(x) != dbgnt(y): d_dbg += 1
            out[b] = {"requests": cmp, "differing_action_amount": d_act, "differing_dbg_counters_excl_timing": d_dbg, "kinds": kinds}
            print(b, json.dumps(out[b]), flush=True)
    (Path(__file__).parent / "t1_corpus.json").write_text(json.dumps(out, indent=1))
main()
