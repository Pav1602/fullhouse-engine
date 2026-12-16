"""python fcmore.py REF_RUN ARM_RUN[,ARM_RUN2...] [--rungs] [--pb]  : paired differences ARM minus REF (and level/bust/errors); optional rung table / postflop counters.
A run id X is merged with X_retry (same specs re-run); a match with ANY bot_errors entry at any seat counts as bad and is excluded (re-run if a retry exists)."""
import json, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fcreport as F
S2 = F.S2
def load(run):
    best = {}; bad = 0
    for nm in (run, run + "_retry"):
        p = S2 / "results/runs" / nm / "matches.jsonl"
        if not p.exists(): continue
        for l in p.read_text().splitlines():
            r = json.loads(l); t = r["spec"]["tag"]; k = (t["seed"], t["rot"])
            clean = r["status"] == "ok" and not any((r.get("bot_errors") or {}).values())
            if k not in best or (clean and not best[k][1]): best[k] = (r, clean)
    return {k: v[0] for k, v in best.items() if v[1]}, sum(1 for v in best.values() if not v[1]), sum(1 for l in (S2 / "results/runs" / run / "matches.jsonl").read_text().splitlines() if (lambda r: r["status"] != "ok" or any((r.get("bot_errors") or {}).values()))(json.loads(l)))
def full(D):
    d = defaultdict(dict)
    for (s, k), r in D.items(): d[s][k] = r
    return {s: v for s, v in d.items() if len(v) == 6}
def pdiff(A, B):
    c = sorted(set(A) & set(B))
    return F.boot([statistics.fmean(F.hc(A[s][k]) - F.hc(B[s][k]) for k in range(6)) / F.H for s in c]), len(c)
def rungs(FA):
    c, hh = F.counters(FA); R = F.rows(FA); p = lambda k: "%.2f" % (100.0 * c[k] / hh)
    rf = [x for x in R if x.get("kind") is None and x.get("fired")]
    stf = [x for x in R if x.get("kind") == "steal" and x.get("fired") and x.get("resp")]
    n = f = 0
    for x in stf:
        for b, a in x["resp"]:
            if a is None: break
            n += 1; f += a == "fold"
            if a in ("raise", "all_in"): break
    rb = [x for x in R if x.get("kind") == "rr4" and x.get("fired") and x.get("x_resp") is not None]
    trig = [x for x in R if x.get("kind") == "rr4"]; pc = F.pc
    return ["| rung | fires /100 hero hands | rows | opponents' answer |", "|---|---|---|---|",
            "| re-raise | %s | %d | opener folds %s |" % (p("ev.fired"), len(rf), pc(sum(1 for x in rf if x.get("opener_resp") == "fold") / len(rf)) if rf else "-"),
            "| steal | %s | %d | responders fold %s, all fold %s |" % (p("evs.fired"), len(stf), pc(f / n) if n else "-", pc(sum(1 for x in stf if x.get("all_fold")) / len(stf)) if stf else "-"),
            "| re-raise back | %s | %d | re-raised opponent folds %s |" % (p("ev4.fired"), len(rb), pc(sum(1 for x in rb if x["x_resp"] == "fold") / len(rb)) if rb else "-"),
            "| opponents' re-raises of our opens (`ev4.trig`) | %s | %d | we fold in %s |" % (p("ev4.trig"), len(trig), pc(sum(1 for x in trig if x["our"] == "fold") / len(trig)) if trig else "-")]
def pb(FA):
    c, hh = F.counters(FA); o = ["| postflop bet | fired /100 hero hands | answers fold / call / raise / none | fold rate |", "|---|---|---|---|"]
    for fl in ("stab", "cbet"):
        n = c["pb.%s.fired" % fl]; a = {k: c["pb.%s.ans.%s" % (fl, k)] for k in ("fold", "call", "raise", "none")}; t = a["fold"] + a["call"] + a["raise"]
        o.append("| %s | %.2f (%d) | %d / %d / %d / %d | %s |" % (fl, 100.0 * n / hh, n, a["fold"], a["call"], a["raise"], a["none"], F.pc(a["fold"] / t) if t else "-"))
    return o
if __name__ == "__main__":
    ref, arms = sys.argv[1], sys.argv[2].split(","); R, rb, rraw = load(ref); FR = full(R)
    print("ref %s: clean seeds %d, matches excluded for error/timeout (after retry) %d, runs' raw error/failed records %d" % (ref, len(FR), rb, rraw))
    for a in arms:
        A, ab, araw = load(a); FA = full(A); d, n = pdiff(FA, FR)
        sel = sorted(set(FA) & set(FR)); sub = {s: FA[s] for s in sel}
        print("%s: level %s bust %.3f | minus %s: %s (%d seeds) | raw error/failed records %d, still excluded %d" % (a, F.fmt(F.level(sub)), F.bust(sub), ref, F.fmt(d), n, araw, ab))
        if "--rungs" in sys.argv: print("\n".join(rungs(sub)))
        if "--pb" in sys.argv: print("\n".join(pb(sub)))
    print("ref level %s bust %.3f" % (F.fmt(F.level({s: FR[s] for s in sel})), F.bust({s: FR[s] for s in sel})))
