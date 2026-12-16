"""New arm N (ev2g_fmt_debug) minus control B, and old A minus B, on the same clusters. .venv/bin/python analyze_new.py V1 V0 V3 V5"""
import json, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import load, boot, seedvals
TAB = {0, 1, 2, 3, 4, 5}
def clusters(recs, arm):
    nom = recs[0]["spec"]["hands"]; nrot = len(recs[0]["spec"]["ids"])
    h = {}
    for r in recs:
        t = r["spec"]["tag"]; h[(t["arm"], t["table"], t["seed"], t["rot"])] = r["chip_delta"]["hero"]
    return h, nom, nrot
out = {}
for v in sys.argv[1:]:
    main = load("fmt_%s_main" % v); new = load("fmt_%s_new" % v)
    h, nom, nrot = clusters(main + new, None)
    cl = {}
    for (arm, t, s, r), d in h.items():
        if arm != "N": continue
        a, b = h.get(("A", t, s, r)), h.get(("B", t, s, r))
        if a is None or b is None: continue
        c = cl.setdefault((t, s), {"N": [], "A": [], "B": []}); c["N"].append(d); c["A"].append(a); c["B"].append(b)
    cl = {k: {"N": sum(c["N"]) / (nrot * nom), "A": sum(c["A"]) / (nrot * nom), "B": sum(c["B"]) / (nrot * nom), "NB": (sum(c["N"]) - sum(c["B"])) / (nrot * nom),
              "AB": (sum(c["A"]) - sum(c["B"])) / (nrot * nom), "NA": (sum(c["N"]) - sum(c["A"])) / (nrot * nom)} for k, c in cl.items() if len(c["N"]) == nrot}
    for k in cl.values(): pass
    o = {"clusters": len(cl)}
    for name, tabs in (("pooled", TAB), ("reference_bots", {4}), ("ghost", {0, 1, 2, 3}), ("house", {4, 5})):
        for key in ("NB", "AB", "NA"):
            o["%s_%s" % (name, key)] = boot(seedvals(cl, tabs, key))
        o["%s_N" % name] = statistics.fmean(seedvals(cl, tabs, "N")); o["%s_B" % name] = statistics.fmean(seedvals(cl, tabs, "B"))
    rs = [r for r in new]
    errs = [e for r in rs for e in r["bot_errors"]["hero"]]
    corr = {}
    for r in rs:
        for k, x in r["fmt"]["corr"].items(): corr[k] = corr.get(k, 0) + x
    o["N"] = {"matches": len(rs), "hero_errors": len(errs), "timeouts": sum("timeout" in str(e).lower() for e in errs), "corr": corr,
              "guard_firings": sum(r["dbg"]["hero"]["counts"].get("guard.can_raise", 0) for r in rs), "bust": sum(r["final_stacks"]["hero"] == 0 for r in rs) / len(rs),
              "max_dt": max(r["decision_time"]["hero"]["max_s"] or 0 for r in rs)}
    out[v] = o
    print("==", v, o["clusters"], "clusters", json.dumps(o["N"]))
    for name in ("pooled", "reference_bots", "ghost", "house"):
        f = lambda x: "%+.1f [%+.1f, %+.1f]" % x
        print("  %-14s N-B %s | A-B(old) %s | N-A %s | N %.1f B %.1f" % (name, f(o[name + "_NB"]), f(o[name + "_AB"]), f(o[name + "_NA"]), o[name + "_N"], o[name + "_B"]))
Path(__file__).with_name("summary_new.json").write_text(json.dumps(out, indent=1))
