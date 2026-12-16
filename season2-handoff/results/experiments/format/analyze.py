"""Analysis for the format-robustness runs. From season2-handoff/: .venv/bin/python results/experiments/format/analyze.py [V0 V1 ...]  -> prints tables, writes summary.json"""
import json, random, statistics, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
GHOST = {0, 1, 2, 3}; HOUSE = {4, 5}


def load(run):
    p = HERE / "runs" / run / "matches.jsonl"
    d = {}
    for l in p.read_text().splitlines():
        r = json.loads(l)
        if r["status"] == "ok":
            d[r["key"]] = r
    return list(d.values())


def boot(vals, n=10000, seed=1):
    rng = random.Random(seed); k = len(vals)
    ms = sorted(statistics.fmean(vals[rng.randrange(k)] for _ in range(k)) for _ in range(n))
    return statistics.fmean(vals), ms[int(0.025 * n)], ms[int(0.975 * n) - 1]


def seedvals(cl, tables, key):
    seeds = sorted({s for (_, s) in cl})
    return [statistics.fmean(cl[(t, s)][key] for t in tables if (t, s) in cl) for s in seeds]


def analyse(v):
    recs = load("fmt_%s_main" % v)
    nom = recs[0]["spec"]["hands"]; nrot = len(recs[0]["spec"]["ids"])
    out = {"variant": v, "matches": len(recs), "arms": {}}
    hero = {}
    for r in recs:
        t = r["spec"]["tag"]; hero[(t["arm"], t["table"], t["seed"], t["rot"])] = r
    cl = {}
    for (arm, ti, seed, rot), r in hero.items():
        if arm != "A": continue
        b = hero.get(("B", ti, seed, rot))
        if b is None: continue
        c = cl.setdefault((ti, seed), {"A": [], "B": [], "n": 0})
        c["A"].append(r["chip_delta"]["hero"]); c["B"].append(b["chip_delta"]["hero"])
    cl = {k: {"A": sum(c["A"]) / (nrot * nom), "B": sum(c["B"]) / (nrot * nom), "diff": (sum(c["A"]) - sum(c["B"])) / (nrot * nom), "n": len(c["A"])}
          for k, c in cl.items() if len(c["A"]) == nrot}
    out["clusters"] = len(cl)
    for name, tabs in (("pooled", GHOST | HOUSE), ("ghost", GHOST), ("house", HOUSE)):
        d = boot(seedvals(cl, tabs, "diff")); a = boot(seedvals(cl, tabs, "A")); b = boot(seedvals(cl, tabs, "B"))
        out[name] = {"diff": d, "A": a[0], "B": b[0]}
    out["per_table"] = {t: round(statistics.fmean(cl[(t, s)]["diff"] for s in range(61, 71) if (t, s) in cl), 1) for t in sorted(GHOST | HOUSE)}
    out["per_table_A"] = {t: round(statistics.fmean(cl[(t, s)]["A"] for s in range(61, 71) if (t, s) in cl), 1) for t in sorted(GHOST | HOUSE)}
    out["per_table_B"] = {t: round(statistics.fmean(cl[(t, s)]["B"] for s in range(61, 71) if (t, s) in cl), 1) for t in sorted(GHOST | HOUSE)}
    # correctness per arm
    for arm in "AB":
        rs = [r for (a, _, _, _), r in hero.items() if a == arm]
        errs = [e for r in rs for e in r["bot_errors"]["hero"]]
        corr = {}
        for r in rs:
            for k, x in r["fmt"]["corr"].items(): corr[k] = corr.get(k, 0) + x
        hands = sum(r["fmt"]["hero_hands"] for r in rs)
        out["arms"][arm] = {"matches": len(rs), "hero_errors": len(errs), "timeouts": sum(1 for e in errs if "timeout" in str(e).lower()), "error_kinds": sorted(set(map(str, errs)))[:5],
                            "corrections": corr, "max_dt_s": max(r["decision_time"]["hero"]["max_s"] or 0 for r in rs), "decisions": sum(r["fmt"]["hero_decisions"] for r in rs),
                            "bust_rate": sum(r["final_stacks"]["hero"] == 0 for r in rs) / len(rs), "hero_hands": hands,
                            "opp_errors": sum(len(e) for r in rs for b, e in r["bot_errors"].items() if b != "hero"),
                            "conserved": all(r["fmt"]["final_sum"] == r["fmt"]["start_sum"] for r in rs),
                            "zero_sum": all(sum(r["chip_delta"].values()) == 0 for r in rs),
                            "hook_err": sum("hook_error" in r["fmt"] for r in rs)}
    # firings (arm A)
    rs = [r for (a, _, _, _), r in hero.items() if a == "A"]
    hh = sum(r["fmt"]["hero_hands"] for r in rs)
    rr = [p for r in rs for p in r["probe"] if p.get("kind") is None]; st = [p for r in rs for p in r["probe"] if p.get("kind") == "steal"]
    rrf = [p for p in rr if p["fired"]]; stf = [p for p in st if p["fired"]]
    op = [p["opener_resp"] for p in rrf if p.get("opener_resp") is not None]
    resp = [a for p in stf for _, a in (p.get("resp") or [])]
    af = [p["all_fold"] for p in stf if "all_fold" in p]
    out["fire"] = {"hero_hands": hh, "reraise_fired": len(rrf), "reraise_per100": 100 * len(rrf) / hh, "opener_fold": (sum(a == "fold" for a in op) / len(op)) if op else None, "opener_n": len(op),
                   "steal_fired": len(stf), "steal_per100": 100 * len(stf) / hh, "resp_fold": (sum(a == "fold" for a in resp) / len(resp)) if resp else None, "all_fold": (sum(af) / len(af)) if af else None, "steal_n": len(af)}
    # check run
    try:
        cr = load("fmt_%s_check" % v)
        rows = sorted(cr, key=lambda r: (r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]))
        mm = {}; n = none = err = 0; sc = {}; corr = {}; dec = 0; ex = []
        for r in rows:
            f = r["fmt"]; n += f["belief_n"]; none += f["belief_none"]; err += f["belief_err"]; dec += f["hero_decisions"]
            for k, x in f["belief_mismatch"].items(): mm[k] = mm.get(k, 0) + x
            for k, x in (f["selfcheck_last"] or {}).items(): sc[k] = sc.get(k, 0) + x
            for k, x in f["corr"].items(): corr[k] = corr.get(k, 0) + x
            ex += f["belief_examples"]
        out["check"] = {"matches": len(rows), "decisions": dec, "compared": n, "no_belief": none, "belief_err": err, "mismatch": mm, "selfcheck_last_sum": sc, "corr": corr, "examples": ex[:4],
                        "degraded_seen": sum(r["fmt"]["degraded_seen"] for r in rows), "unknown_stack": sum(r["fmt"]["unknown_stack"] for r in rows)}
    except FileNotFoundError:
        pass
    return out


if __name__ == "__main__":
    vs = sys.argv[1:] or ["V0", "V1", "V2", "V3", "V4", "V5", "V6"]
    allr = {}
    for v in vs:
        try:
            allr[v] = analyse(v)
        except FileNotFoundError:
            continue
        o = allr[v]
        print("==", v, "matches", o["matches"], "clusters", o["clusters"])
        for k in ("pooled", "ghost", "house"):
            d = o[k]["diff"]; print("  %-7s diff %+.1f [%+.1f, %+.1f]  A %.1f  B %.1f" % (k, d[0], d[1], d[2], o[k]["A"], o[k]["B"]))
        print("  per-table diff", o["per_table"], " A", o["per_table_A"], " B", o["per_table_B"])
        for a in "AB": print("  arm", a, json.dumps(o["arms"][a]))
        print("  fire", json.dumps(o["fire"]))
        if "check" in o: print("  check", json.dumps(o["check"])[:900])
    (HERE / "summary.json").write_text(json.dumps(allr, indent=1))
