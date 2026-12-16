"""realcode2 report. python report2.py -> report2.md, report2.json"""
import json, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(S2))
from bench.scorecard import boot
H = 400; SEEDS = range(49, 73)
ARMS = [("ctrl", "control"), ("rr3", "rung three"), ("sq", "ev4_sq"), ("sqk", "ev4_sqk")]
TB = [("develop_strong", "TOUGH"), ("develop_field", "SOFT")]

def load(arm, scn):
    p = S2 / "results/runs" / ("rc2_%s_%s" % (arm, scn) / "matches.jsonl") if False else S2 / "results/runs" / ("rc2_%s_%s" % (arm, scn)) / "matches.jsonl"
    best = {}
    if not p.exists(): return []
    for l in p.read_text().splitlines():
        r = json.loads(l); t = r["spec"]["tag"]; k = (t["seed"], t["rot"])
        if k not in best or (r["status"] == "ok" and best[k]["status"] != "ok"): best[k] = r
    return list(best.values())

def opp_err(r): return any(v for b, v in (r.get("bot_errors") or {}).items() if b != "hero")
def good(r): return r["status"] == "ok" and not opp_err(r)

def by_seed(recs):
    d = defaultdict(dict)
    for r in recs:
        if good(r):
            assert sum(r["chip_delta"].values()) == 0 and "hero" in r["chip_delta"]
            t = r["spec"]["tag"]; d[t["seed"]][t["rot"]] = r
    return {s: v for s, v in d.items() if len(v) == 6}
def hc(r): return r["chip_delta"]["hero"]
def fmt(t): return "%+.1f [%+.1f, %+.1f]" % t
def diff(a, b):
    da, db = by_seed(a), by_seed(b); c = sorted(set(da) & set(db))
    return boot([statistics.fmean(hc(da[s][k]) - hc(db[s][k]) for k in range(6)) / H for s in c]), len(c)
def level(a):
    d = by_seed(a); return boot([statistics.fmean(hc(r) for r in v.values()) / H for v in d.values()])
def bust(a):
    ms = [r for v in by_seed(a).values() for r in v.values()]
    return sum(1 for r in ms if r["final_stacks"].get("hero", 0) == 0) / len(ms) if ms else float("nan")
def hero_hands(r):
    s, n = 10000, 0
    for x in r["per_hand_net"]["hero"]:
        n += 1; s += x
        if s <= 0: break
    return n
def integ(a):
    o = {"matches": len(a), "failed": 0, "with_err": 0, "err_by_bot": Counter(), "hero_err": 0, "hero_to": 0, "worst": 0.0, "opp_err_matches": 0}
    for r in a:
        if r["status"] != "ok": o["failed"] += 1; continue
        if opp_err(r): o["opp_err_matches"] += 1; o["failed"] += 1
        e = r.get("bot_errors") or {}
        if any(e.values()): o["with_err"] += 1
        for b, v in e.items():
            if v: o["err_by_bot"][b] += len(v)
        o["hero_err"] += len(e.get("hero", [])); o["hero_to"] += sum(1 for x in e.get("hero", []) if x == "timeout")
        hd = (r.get("host_decision") or {}).get("hero")
        if hd: o["worst"] = max(o["worst"], hd["max_s"])
    return o
def rows(a):
    out = []
    for v in by_seed(a).values():
        for r in v.values(): out += [(x, r) for x in (r.get("probe") or [])]
    return out
def counters(a):
    c, hh, miss = Counter(), 0, 0
    for v in by_seed(a).values():
        for r in v.values():
            x = (r.get("dbg") or {}).get("hero")
            if not x or not x.get("dbg_replies"): miss += 1; continue
            hh += hero_hands(r)
            for k, n in x["counts"].items(): c[k] += n
    return c, hh, miss
def pc(x): return "-" if x is None else "%.0f%%" % (100 * x)
def firing(a):
    """per-100 counters and opponents' fold rates for each rung"""
    c, hh, miss = counters(a); R = rows(a); o = {"hh": hh, "miss": miss}
    for nm, k in (("rr", "ev.fired"), ("steal", "evs.fired"), ("rrb", "ev4.fired"), ("sq", "sq.fired")):
        o[nm + "_n"] = c[k]; o[nm + "_100"] = 100.0 * c[k] / hh if hh else None
    # fold rates
    rf = [x for x, r in R if x.get("kind") is None and x.get("fired")]
    o["rr_fold"] = (sum(1 for x in rf if x.get("opener_resp") == "fold") / len(rf)) if rf else None
    def resp_rate(kind):
        n = f = 0; allf = 0; rr = [x for x, r in R if x.get("kind") == kind and x.get("fired") and x.get("resp")]
        for x in rr:
            for b, ac in x["resp"]:
                if ac is None: break
                n += 1; f += ac == "fold"
                if ac in ("raise", "all_in"): break
            allf += bool(x.get("all_fold"))
        return (f / n if n else None), (allf / len(rr) if rr else None), len(rr)
    o["steal_fold"] = resp_rate("steal"); o["sq_fold"] = resp_rate("sq")
    rb = [x for x, r in R if x.get("kind") == "rr4" and x.get("fired") and x.get("x_resp") is not None]
    o["rrb_fold"] = (sum(1 for x in rb if x["x_resp"] == "fold") / len(rb)) if rb else None
    sq = [x for x, r in R if x.get("kind") == "sq" and x.get("fired")]
    by = defaultdict(list)
    for x in sq:
        by[(len(x["live"]) + 1) if x.get("live") else x["n_players"]].append(x["net"])
    o["sq_by_n"] = {n: (len(v), statistics.fmean(v)) for n, v in sorted(by.items())}
    o["sq_tot"] = (len(sq), statistics.fmean([x["net"] for x in sq]) if sq else None)
    return o

L = ["# real-code bench 2 tables (generated by report2.py)", ""]; J = {}
VER = {}
for scn, tn in TB:
    A = {a: load(a, scn) for a, _ in ARMS}
    A = {a: v for a, v in A.items() if v}
    L += ["## %s (%s), seeds 49-72, 6 rotations, 400 hands" % (tn, scn), "", "| arm | level BB/100 [95%] | bust | seeds complete | matches (failed) | matches with any bot_errors | errors by bot | hero errors / timeouts | hero worst decision (host) |", "|---|---|---|---|---|---|---|---|---|"]
    for a, lab in ARMS:
        if a not in A: L.append("| %s | not run | | | | | | | |" % lab); continue
        g = integ(A[a]); lv = level(A[a])
        L.append("| %s | %s | %.3f | %d | %d (%d) | %d | %s | %d / %d | %.3f s |" % (lab, fmt(lv), bust(A[a]), len(by_seed(A[a])), g["matches"], g["failed"], g["with_err"], dict(g["err_by_bot"]) or "-", g["hero_err"], g["hero_to"], g["worst"]))
    L += ["", "| difference | BB/100 [95% over seeds] | seeds |", "|---|---|---|"]
    D = {}
    for x, y, lab in (("rr3", "ctrl", "rung three - control"), ("sq", "rr3", "ev4_sq - rung three"), ("sqk", "rr3", "ev4_sqk - rung three"), ("sq", "ctrl", "ev4_sq - control"), ("sqk", "ctrl", "ev4_sqk - control")):
        if x in A and y in A:
            d, n = diff(A[x], A[y]); D[(x, y)] = d; L.append("| %s | %s | %d |" % (lab, fmt(d), n))
        else: L.append("| %s | not available | |" % lab)
    VER[tn] = D
    L += ["", "Counters per 100 hero hands and opponent fold rate when fired (re-raise: opener folds; steal: responders' first answers fold / all fold; re-raise back: re-raised opponent folds; squeeze: responders fold / all fold):", "",
          "| arm | hero hands | re-raise /100 (fold) | steal /100 (resp fold / all fold) | re-raise back /100 (fold) | squeeze /100 (resp fold / all fold) | counter-missing matches |", "|---|---|---|---|---|---|---|"]
    F = {}
    for a, lab in ARMS:
        if a not in A: continue
        o = firing(A[a]); F[a] = o
        f = lambda v: "-" if v is None else "%.2f" % v
        L.append("| %s | %d | %s (%s) | %s (%s / %s) | %s (%s) | %s (%s / %s) | %d |" % (lab, o["hh"], f(o["rr_100"]), pc(o["rr_fold"]), f(o["steal_100"]), pc(o["steal_fold"][0]), pc(o["steal_fold"][1]),
              f(o["rrb_100"]), pc(o["rrb_fold"]), f(o["sq_100"]), pc(o["sq_fold"][0]), pc(o["sq_fold"][1]), o["miss"]))
    L += ["", "Squeeze firings and mean whole-hand net chips per firing, by players still in the hand at the squeeze (hero + live opponents):", "", "| arm | total (net) | " + " | ".join("%d players" % n for n in (2, 3, 4, 5, 6)) + " |", "|---|---|" + "---|" * 5]
    for a in ("sq", "sqk"):
        if a in F:
            o = F[a]; cells = [("%d (%+.0f)" % o["sq_by_n"][n]) if n in o["sq_by_n"] else "0" for n in (2, 3, 4, 5, 6)]
            L.append("| %s | %s | %s |" % (a, "%d (%s)" % (o["sq_tot"][0], "%+.0f" % o["sq_tot"][1] if o["sq_tot"][1] is not None else "-"), " | ".join(cells)))
    L.append("")
    J[tn] = {"diff": {"%s-%s" % k: v for k, v in D.items()}, "firing": {a: {k: v for k, v in o.items()} for a, o in F.items()}}
# bars
t1 = []; 
for tn in ("TOUGH", "SOFT"):
    d = VER[tn].get(("rr3", "ctrl")); t1.append(None if d is None else d[0] >= -3)
L.append("T1 (rung three - control >= -3 on TOUGH and on SOFT, point estimates): %s" % ("not complete" if None in t1 else ("PASS" if all(t1) else "FAIL")) + "  [TOUGH %s, SOFT %s]" % tuple(fmt(VER[t][("rr3", "ctrl")]) if ("rr3", "ctrl") in VER[t] else "n/a" for t in ("TOUGH", "SOFT")))
for a in ("sq", "sqk"):
    dt, ds = VER["TOUGH"].get((a, "rr3")), VER["SOFT"].get((a, "rr3"))
    if dt is None or ds is None: L.append("T2 %s: not complete / not run" % a); continue
    ok = dt[0] >= 3 and dt[1] > 0 and ds[0] >= -3
    L.append("T2 %s (TOUGH diff vs rung three >= +3 with lower end > 0, SOFT >= -3): %s  [TOUGH %s, SOFT %s]" % (a, "PASS" if ok else "FAIL", fmt(dt), fmt(ds)))
Path(__file__).with_name("report2.md").write_text("\n".join(L) + "\n"); json.dump(J, open(Path(__file__).with_name("report2.json"), "w"), default=str, indent=1)
print("\n".join(L))
