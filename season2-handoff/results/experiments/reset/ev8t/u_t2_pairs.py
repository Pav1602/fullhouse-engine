"""T2: two matches in one process. Hero requests of 24 stored standard matches (u/states_std, from u_matches.py std) are fed to frozen bundles in-process.
For each of 6 pairs (A then B, different line-ups): B alone in a fresh process (warm-up first) vs B after A in the same process, once with a warm-up between A and B (mode warm)
and once without (mode nowarm: only the hand number going back). Compares action, amount and every non-timing _dbg counter of every B reply, and counts the skip / error counters.
Control: the same with frozen ev8t_debug (no flag). From season2-handoff/: PYTHONHASHSEED=0 nice -n 19 .venv/bin/python results/experiments/reset/ev8t/u_t2_pairs.py"""
import copy, importlib.util, json, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]; U = Path(__file__).parent / "u"
F = S2 / "results/experiments/ev3/frozen"
PAIRS = [("s501_r0", "s502_r1"), ("s502_r2", "s503_r3"), ("s503_r4", "s504_r5"), ("s504_r0", "s501_r1"), ("s501_r2", "s503_r0"), ("s502_r4", "s504_r3")]
def states(tag): return [json.loads(l) for l in (U / "states_std" / ("e8_rival_%s.states.jsonl" % tag)).read_text().splitlines()]
def load(build, i):
    spec = importlib.util.spec_from_file_location("b%d" % i, str(F / build / "bot.py")); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def run(m, seqs, warm):
    out = []
    for k, seq in enumerate(seqs):
        if k == 0 or warm: assert m.decide({"type": "warmup"}) == {"ok": True}
        out = [m.decide(copy.deepcopy(s)) for s in seq]
    return out
def norm(r):
    d = {k: v for k, v in (r.get("_dbg") or {}).items() if not (k.startswith("t_") or "_us" in k or "timing" in k or k.startswith("newmatch.") or k.startswith("live.rebase") or k == "dbg.decisions")}
    return (r.get("action"), r.get("amount"), json.dumps(d, sort_keys=True))
def tot(rs, pre):
    return sum(v for r in rs for k, v in (r.get("_dbg") or {}).items() if k.startswith(pre) and isinstance(v, (int, float)))
res = {}; n_i = 0
for build in ("ev8u2_debug", "ev8u_debug", "ev8t_debug"):
    rows = []
    for a, b in PAIRS:
        A, B = states(a), states(b)
        n_i += 1; fresh = run(load(build, n_i), [B], True)
        row = {"pair": a + ">" + b, "requests_B": len(B), "fresh_skips": tot(fresh, "live.hands_flagged")}
        for mode, warm in (("warm", True), ("nowarm", False)):
            n_i += 1
            try: second = run(load(build, n_i), [A, B], warm); err = None
            except Exception as e: second, err = [], repr(e)
            diff_act = sum(1 for x, y in zip(fresh, second) if (x.get("action"), x.get("amount")) != (y.get("action"), y.get("amount")))
            diff_all = sum(1 for x, y in zip(fresh, second) if norm(x) != norm(y))
            row[mode] = {"exception": err, "differ_action_amount": diff_act, "differ_incl_counters": diff_all, "skips": tot(second, "live.hands_flagged"), "tracker_errors": tot(second, "live.tracker_error"),
                         "guard_exceptions": tot(second, "guard.exception"), "resets_seen": tot(second, "newmatch.reset"), "len_ok": len(second) == len(fresh)}
        rows.append(row)
    res[build] = rows
print(json.dumps(res, indent=1)); (Path(__file__).parent / "u_t2_pairs.json").write_text(json.dumps(res, indent=1))
