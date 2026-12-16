"""Analyse runs/matches.jsonl: per (variant, table, build) level in BB/100 (chips per nominal hand / big blind * 100; a bust ends the match, unplayed hands count 0),
paired differences ev3h-ev3g, ev3h-base, ev3g-base over the 10 seeds (95% bootstrap, 20000 resamples), errors, timeouts, max decision time, rung counters (hero debug build)."""
import json, random, statistics, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
BB = {"a": 200, "b": 200, "c": 100, "d": 100, "s": 100}
rows = [json.loads(l) for l in (HERE / "runs" / "matches.jsonl").read_text().splitlines()]
rows = {r["key"]: r for r in rows if r["status"] == "ok"}


def lvl(r):
    return r["chip_delta"]["hero"] / r["hands"] / BB[r["var"]] * 100


def boot(d):
    rng = random.Random(1)
    m = [statistics.mean(rng.choice(d) for _ in d) for _ in range(20000)]
    m.sort()
    return statistics.mean(d), m[500], m[19500]


out = []
for var in (sys.argv[1] if len(sys.argv) > 1 else "abcds"):
    for table in ("house", "ghost", "pooled"):
        seeds = list(range(401, 451))
        def get(b, t):
            return [lvl(rows["%s_%s_s%d_%s" % (var, t, s, b)]) for s in seeds if "%s_%s_s%d_%s" % (var, t, s, b) in rows]
        tabs = ("house", "ghost") if table == "pooled" else (table,)
        data = {b: sum((get(b, t) for t in tabs), []) for b in ("ev3h", "ev3g", "base")}
        if not all(data.values()):
            continue
        line = {"var": var, "table": table, "n": len(data["ev3h"]), **{"lvl_" + b: round(statistics.mean(v), 1) for b, v in data.items()}}
        for a, b in (("ev3h", "ev3g"), ("ev3h", "base"), ("ev3g", "base")):
            n = min(len(data[a]), len(data[b]))
            d = [x - y for x, y in zip(data[a], data[b])]
            m, lo, hi = boot(d)
            line["%s-%s" % (a, b)] = "%+.1f [%+.1f, %+.1f]" % (m, lo, hi)
        out.append(line)
for l in out:
    print(l)
agg = {}
for r in rows.values():
    a = agg.setdefault((r["var"], r["build"]), {"matches": 0, "err": 0, "hero_err": 0, "corr": {}, "max_s": 0, "busts": 0, "ctr": {}, "chips_ok": 0})
    a["matches"] += 1
    a["hero_err"] += len(r["bot_errors"].get("hero") or [])
    a["err"] += sum(len(v or []) for v in r["bot_errors"].values())
    a["chips_ok"] += r["chips_sum"] == r["chips_start_sum"]
    for k, v in r["fmt"]["corr"].items():
        a["corr"][k] = a["corr"].get(k, 0) + v
    a["max_s"] = max(a["max_s"], r["decision_time"]["hero"]["max_s"] or 0)
    a["busts"] += r["final_stacks"]["hero"] == 0
    for k, v in r["dbg"].get("hero", {}).get("counts", {}).items():
        if k.startswith(("ev.fired", "evs.fired", "ev4.fired", "guard.", "live.tracker_degraded")) and not k.split(".")[-1] in ("p_milli", "q_milli", "n_obs", "n_resp") :
            a["ctr"][k] = a["ctr"].get(k, 0) + v
print()
for k in sorted(agg):
    a = agg[k]
    keep = {c: v for c, v in a["ctr"].items() if c in ("ev.fired", "evs.fired", "ev4.fired", "guard.can_raise", "guard.free_check", "guard.exception", "guard.feature_error", "live.tracker_degraded")}
    print(k, {x: a[x] for x in ("matches", "err", "hero_err", "chips_ok", "busts")}, "max_decision_s %.3f" % a["max_s"], "corr", a["corr"], keep)
json.dump({"levels": out}, open(HERE / "summary.json", "w"), indent=1)
