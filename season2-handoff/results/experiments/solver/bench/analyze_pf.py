"""Bars P1-P3 for the pushfold flag. From season2-handoff/:  .venv/bin/python results/experiments/solver/bench/analyze_pf.py [VARIANT ...]
Unit BB/100 = hero chip_delta / nominal hands (400) (a bust ends the match, unplayed hands count 0; 100 chips = 1 big blind), as in the format runs.
Pair = (scenario table, seed, rotation); B minus A.  Rotations and tables are averaged within a seed first; the interval is a 10,000-draw bootstrap over the 20 seeds (101-120), numpy seed 0.
Bars (fixed in the brief): P1 the three short variants pooled (P6_8, P6_10, P4_8; equal weight per variant): B-A > 0 with the whole 95% interval above 0.
P2 V5 and V0 each: B-A >= -2.0 (point estimate; the interval's lower end is also reported).  P3 pf.i and pf.ii 'lookup' and 'changed' counters > 0 on every variant (B arm), no error or timeout at any seat in any match, worst decision time."""
import gzip, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
SHORT = ["P6_8", "P6_10", "P4_8"]; LONG = ["V5", "V0"]; ALL = SHORT + LONG

def load(v):
    p = HERE / "runs" / ("pf_%s" % v) / "matches.jsonl"
    if not p.exists(): return []
    d = {}
    for line in open(p):
        r = json.loads(line)
        if r["status"] == "ok": d[r["key"]] = r
    return list(d.values())

def boot(vals, n=10000):
    v = np.asarray(vals, float); rng = np.random.default_rng(0)
    m = np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(n)])
    return float(v.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))

def variant(v):
    recs = load(v); H = {}; chk = {"matches": len(recs), "seats_sum_nonzero": 0, "not_ok": 0, "errors": 0, "timeouts": 0, "max_dt_hero_B": 0.0, "max_dt_any": 0.0}
    cnt = {"A": {}, "B": {}}
    for r in recs:
        t = r["spec"]["tag"]; nom = r["spec"]["hands"]
        if sum(r["chip_delta"].values()) != 0: chk["seats_sum_nonzero"] += 1
        for b, errs in r["bot_errors"].items():
            chk["errors"] += len(errs); chk["timeouts"] += sum("timeout" in str(e).lower() for e in errs)
        for b, dt in r["decision_time"].items():
            m = dt.get("max_s") or 0.0; chk["max_dt_any"] = max(chk["max_dt_any"], m)
            if b == "hero" and t["arm"] == "B": chk["max_dt_hero_B"] = max(chk["max_dt_hero_B"], m)
        H[(t["arm"], t["table"], t["seed"], t["rot"])] = r["chip_delta"]["hero"] / nom
        c = r["dbg"].get("hero", {}).get("counts", {}); tb = cnt[t["arm"]].setdefault(t["table"], {})
        for k, x in c.items():
            if k.startswith("pf."): tb[k] = tb.get(k, 0) + x
    pairs = {}
    for (arm, tb, s, rot), x in H.items():
        if arm == "B" and ("A", tb, s, rot) in H: pairs[(tb, s, rot)] = (x - H[("A", tb, s, rot)], x, H[("A", tb, s, rot)])
    seeds = sorted({s for (_, s, _) in pairs}); per_seed = {}
    for s in seeds:
        d = [p[0] for (tb, ss, rot), p in pairs.items() if ss == s]; per_seed[s] = float(np.mean(d))
    tot = {}
    for tb, c in cnt["B"].items():
        for k, x in c.items(): tot[k] = tot.get(k, 0) + x
    return dict(chk=chk, per_seed=per_seed, pairs=len(pairs), counters_B=tot, counters_A=sum(sum(c.values()) for c in cnt["A"].values()),
                by_table={tb: c for tb, c in sorted(cnt["B"].items())}, level_A=float(np.mean([p[2] for p in pairs.values()])) if pairs else None,
                level_B=float(np.mean([p[1] for p in pairs.values()])) if pairs else None,
                table_diff={tb: float(np.mean([p[0] for (t2, s, r), p in pairs.items() if t2 == tb])) for tb in sorted({k[0] for k in pairs})})

def main(vs):
    R = {v: variant(v) for v in vs}; out = {}
    for v in vs:
        r = R[v]
        if not r["per_seed"]: print(v, "no data"); continue
        m, lo, hi = boot(list(r["per_seed"].values()))
        print("%-6s matches %4d pairs %4d seeds %2d | B-A %+.2f [%+.2f, %+.2f] BB/100 | level A %.2f B %.2f | errors %d timeouts %d seat-sum!=0 %d | max decision s (hero B) %.3f (any seat %.3f)" % (
            v, r["chk"]["matches"], r["pairs"], len(r["per_seed"]), m, lo, hi, r["level_A"], r["level_B"], r["chk"]["errors"], r["chk"]["timeouts"], r["chk"]["seats_sum_nonzero"], r["chk"]["max_dt_hero_B"], r["chk"]["max_dt_any"]))
        print("       per table B-A:", {k: round(x, 2) for k, x in r["table_diff"].items()}, "| counters B:", {k: r["counters_B"].get(k, 0) for k in ("pf.i.lookup", "pf.i.changed", "pf.ii.lookup", "pf.ii.changed")}, "| pf counters in A:", r["counters_A"])
        out[v] = dict(m=m, lo=lo, hi=hi, **{k: r[k] for k in ("chk", "pairs", "counters_B", "table_diff", "level_A", "level_B")})
    if all(v in out for v in SHORT):
        seeds = sorted(set.intersection(*[set(R[v]["per_seed"]) for v in SHORT]))
        pooled = [float(np.mean([R[v]["per_seed"][s] for v in SHORT])) for s in seeds]; m, lo, hi = boot(pooled)
        print("P1 pooled short (%d seeds): B-A %+.2f [%+.2f, %+.2f]  -> %s" % (len(seeds), m, lo, hi, "PASS" if lo > 0 else "FAIL")); out["P1"] = dict(m=m, lo=lo, hi=hi, passed=bool(lo > 0))
    for v in LONG:
        if v in out: print("P2 %s: B-A %+.2f [%+.2f, %+.2f] -> point estimate %s (lower end %s -2)" % (v, out[v]["m"], out[v]["lo"], out[v]["hi"], "PASS" if out[v]["m"] >= -2 else "FAIL", ">=" if out[v]["lo"] >= -2 else "<")); out["P2_" + v] = dict(passed=bool(out[v]["m"] >= -2))
    ok = True
    for v in out:
        if v in ALL:
            c = out[v]["counters_B"]; z = [k for k in ("pf.i.lookup", "pf.i.changed", "pf.ii.lookup", "pf.ii.changed") if not c.get(k, 0) > 0]
            bad = out[v]["chk"]["errors"] + out[v]["chk"]["timeouts"] + out[v]["chk"]["seats_sum_nonzero"]
            print("P3 %s: zero counters %s ; errors/timeouts/seat-sum %d" % (v, z or "none", bad)); ok &= (not z) and bad == 0
    print("P3 overall (all listed variants):", "PASS" if ok else "FAIL")
    (HERE / "summary.json").write_text(json.dumps(out, indent=1, default=str))
main(sys.argv[1:] or ALL)
