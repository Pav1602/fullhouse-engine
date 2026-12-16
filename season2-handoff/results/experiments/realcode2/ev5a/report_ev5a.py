"""ev5a vs ev3g report. Reuses the helper functions of report2.py (text before its report body)."""
import json, statistics, sys
from pathlib import Path
src = Path(__file__).with_name("report2.py").read_text().split("L = [\"# real-code")[0]
exec(src.replace("def load(arm, scn):", "def _old_load(arm, scn):"))
def load(arm, scn):
    p = S2 / "results/runs" / ("rc2_%s_%s" % (arm, scn)) / "matches.jsonl"
    best = {}
    if not p.exists(): return []
    for l in p.read_text().splitlines():
        r = json.loads(l); t = r["spec"]["tag"]; k = (t["seed"], t["rot"])
        if k not in best or (r["status"] == "ok" and best[k]["status"] != "ok"): best[k] = r
    return list(best.values())
def sqfire(a):
    c, hh, miss = counters(a); R = [x for x, r in rows(a) if x.get("kind") == "rr4sq" and x.get("fired")]
    n = c["ev4sq.fired"]; acts = Counter(); xr = Counter(); allr = Counter()
    for x in R:
        acts[x["our"] if isinstance(x["our"], str) else "raise"] += 1
        if "resp" in x:
            xr[x.get("x_resp")] += 1
            for bb_, ac in x["resp"]: allr[ac] += 1
    return {"hh": hh, "fired": n, "per100": round(100.0 * n / hh, 3) if hh else None, "missing": miss, "rows": len(R), "net_per_firing": round(statistics.fmean(x["net"] for x in R), 1) if R else None,
            "hero_action": dict(acts), "x_answer": dict(xr), "all_responder_answers": dict(allr), "trig": c["ev4sq.trig"]}
seeds = range(73, 97); L = []; J = {}
for scn, tn in (("develop_strong", "TOUGH"), ("develop_field", "SOFT")):
    A = load("ev5a_dbg", scn); B = load("ev3g_dbg", scn)
    d, n = diff(A, B)
    L.append("%s: ev5a - ev3g %s (%d seeds); ev5a %s bust %.3f; ev3g %s bust %.3f" % (tn, fmt(d), n, fmt(level(A)), bust(A), fmt(level(B)), bust(B)))
    for nm, a in (("ev5a", A), ("ev3g", B)):
        g = integ(a); L.append("  %s integrity %s ; sq %s" % (nm, {k: (dict(v) if hasattr(v, "items") else v) for k, v in g.items()}, json.dumps(sqfire(a))))
    J[tn] = d
    # twin check
    for nm, dbg in (("ev5a", A), ("ev3g", B)):
        P = load(nm + "_plain", scn); dm = {(r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]): r for r in dbg if r["status"] == "ok"}
        ok = tot = 0
        for r in P:
            if r["status"] != "ok": continue
            k = (r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]); tot += 1
            ok += k in dm and dm[k]["per_hand_net"] == r["per_hand_net"]
        L.append("  twin %s plain vs debug identical per-hand: %d of %d" % (nm, ok, tot))
print("\n".join(L)); print("BAR", {k: ("PASS" if v[0] >= -3 else "FAIL") for k, v in J.items()})
