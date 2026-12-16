"""Part 1 diagnosis: steal firings by band at the two mirror tables (hero = ev3_diag_debug = ev2g behaviour + dx counters). From season2-handoff/: .venv/bin/python results/experiments/ev3/diag_part1.py [run_id]"""
import sys, statistics, json
sys.path.insert(0, "results/experiments/ev3")
from lib3 import *
name = sys.argv[1] if len(sys.argv) > 1 else "diag_ev2g"
recs = load(name); print("errors", check(recs), "records", len(recs))
hn0 = min(p["hand_num"] for r, p in rows(recs, "steal"))
print("min hand_num", hn0)
for tab in sorted({r["spec"]["tag"]["table"] for r in recs}):
    T = {tab}
    print("==", tab)
    for lo, hi in BAND:
        rate, n, hh = band_rate(recs, "steal", lo + hn0, hi + hn0, T)
        fl = [p for r, p in rows(recs, "steal", T) if p["fired"] and lo + hn0 <= p["hand_num"] < hi + hn0]
        res = [p for p in fl if p.get("resp")]
        allf = statistics.fmean(bool(p["all_fold"]) for p in res) if res else float("nan")
        qm = statistics.fmean(p["q_milli"] for p in fl) / 1000 if fl else float("nan")
        # per responder evidence at firing
        ns, ks, qs, behind = [], {}, [], []
        for p in fl:
            dx = p["dx"]
            nb = len(p["behind"])
            behind.append(nb)
            for i in range(nb):
                ns.append(dx.get("evs.dx.r%d.n" % i, 0)); qs.append(dx.get("evs.dx.r%d.q_milli" % i, 0) / 1000)
            for k, v in dx.items():
                if k.startswith("evs.dx.key."): ks[k[11:]] = ks.get(k[11:], 0) + v
        rf = [a for p in res for _, a in p["resp"]]
        mix = {a: round(rf.count(a) / len(rf), 3) for a in ("fold", "call", "raise", "all_in", None)} if rf else {}
        print("%d-%d: fired/100h %.2f (n=%d, hero hands %d); Q mean %.3f; realised all-fold %.3f (n=%d); per-responder q at fire %.3f, n_obs mean %.1f median %.0f, share n_obs<10 %.2f; mean #behind %.2f; responders' first reply %s; keys %s" % (
            lo + 1, hi, rate, n, hh, qm, allf, len(res), statistics.fmean(qs) if qs else float("nan"), statistics.fmean(ns) if ns else float("nan"),
            statistics.median(ns) if ns else float("nan"), statistics.fmean(x < 10 for x in ns) if ns else float("nan"), statistics.fmean(behind) if behind else float("nan"), mix, ks))
