"""T1 corpus: frozen ev8u2_debug vs frozen ev8t_debug on the 10,405 stored requests (as tests/test_eq_cal.py Q1). Compares action+amount, and separately the _dbg counters
without timing keys (t_*). From season2-handoff/: PYTHONHASHSEED=0 nice -n 19 .venv/bin/python results/experiments/reset/ev8t/u_t1_corpus.py"""
import copy, gzip, importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]
F = S2 / "results/experiments/ev3/frozen"
RECORDS = S2 / "results/s9_equiv/records.jsonl.gz"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def replay(args):
    mid, states, bundle = args
    m = load(bundle, "r_%s_%s" % (mid, Path(bundle).parent.name))
    assert m.decide({"type": "warmup"}) == {"ok": True}
    return mid, [m.decide(copy.deepcopy(s)) for s in states]


def core(r):
    return (r.get("action"), r.get("amount")) if isinstance(r, dict) else r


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
    jobs = [(m, by[m], F / b / "bot.py") for m in mids for b in ("ev8t_debug", "ev8u2_debug")]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = list(ex.map(replay, jobs))
    cmp = d_act = d_dbg = 0; kinds = {}
    for i in range(0, len(res), 2):
        (_, a), (_, b) = res[i:i + 2]
        assert len(a) == len(b)
        for x, y in zip(a, b):
            cmp += 1
            if core(x) != core(y):
                d_act += 1; k = "%s->%s" % (core(x)[0], core(y)[0]); kinds[k] = kinds.get(k, 0) + 1
            if dbgnt(x) != dbgnt(y): d_dbg += 1
    out = {"requests": cmp, "differing_action_amount": d_act, "differing_dbg_counters_excl_timing": d_dbg, "kinds": kinds}
    print(json.dumps(out)); (Path(__file__).parent / "u_t1_corpus_ev8u2.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
