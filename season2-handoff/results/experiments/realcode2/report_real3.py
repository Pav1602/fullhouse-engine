"""python report_real3.py ARM [ARM...] : each ARM (run rc2_<ARM>_<scn>) vs ev3g (rc2_ev3g_dbg_<scn>), seeds 73-96, both tables."""
import sys, json, statistics
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "forecast"))
import fcmore as M, fcreport as F
import eval7
SCN = (("develop_strong", "TOUGH"), ("develop_field", "SOFT"))
def share(row):
    try:
        h = [eval7.Card(c) for c in row["cards"]]; x = [eval7.Card(c) for c in row["x_cards"]]; b = [eval7.Card(c) for c in row["board"]]
        if len(b) != 5: return None
        a, c = eval7.evaluate(h + b), eval7.evaluate(x + b)
        return 1.0 if a > c else (0.5 if a == c else 0.0)
    except Exception:
        return None
def extras(FA):
    c, hh = F.counters(FA); R = F.rows(FA); o = []
    ho = [x for x in R if x.get("kind") == "hold"]; hf = [x for x in ho if x.get("fired")]
    ans = Counter(x.get("x_resp") or ("(no raise)" if x["our"] in ("fold", "call", "check") else "-") for x in hf)
    o.append("hold: trig %.2f, fired %.2f per 100 hero hands (%d rows); hero action %s; first answer of the shoved-at opponent %s" % (100.0 * c["hold.trig"] / hh, 100.0 * c["hold.fired"] / hh, len(hf), dict(Counter(x["our"] if isinstance(x["our"], str) else "raise" for x in hf)), dict(ans)))
    sq = [x for x in R if x.get("kind") == "rr4sq" and x.get("fired")]
    if c["ev4sq.trig"] or sq:
        ans = Counter(x.get("x_resp") or "-" for x in sq)
        o.append("ev4sq (squeezed-pot defence): trig %.2f, fired %.2f per 100 (%d rows); hero action %s; first answer of the squeezer %s; net on fired hands %+.0f chips per firing = %+.2f BB/100 over all hero hands (raw whole-hand net, no counterfactual)" % (100.0 * c["ev4sq.trig"] / hh, 100.0 * c["ev4sq.fired"] / hh, len(sq), dict(Counter(x["our"] if isinstance(x["our"], str) else "raise" for x in sq)), dict(ans), statistics.fmean(x["net"] for x in sq) if sq else 0, sum(x["net"] for x in sq) / hh if hh else 0))
    if c["eqc.trig"]:
        ks = ("call", "raise", "bet", "rivhu")
        o.append("eq_cal: triggers %.2f per 100 hero hands (%s); decisions changed %.2f per 100 (%s)" % (100.0 * c["eqc.trig"] / hh, ", ".join("%s %.2f" % (k, 100.0 * c["eqc.trig." + k] / hh) for k in ks), 100.0 * c["eqc.changed"] / hh, ", ".join("%s %.2f" % (k, 100.0 * c["eqc.changed." + k] / hh) for k in ks)))
    d3 = [x for x in R if x.get("kind") == "def3" and x.get("fired")]
    byc = {}
    for x in d3: byc.setdefault(x.get("case"), []).append(x)
    parts = []
    for k in sorted(byc, key=str):
        v = byc[k]; sh = [(share(x), (x["dx"].get("def3.fired.e_milli") or 0) / 1000.0) for x in v if x.get("x_cards") and x.get("board")]
        sh = [(s, e) for s, e in sh if s is not None]
        parts.append("case %s: %d fires (%.2f /100), net %+.0f/fire, at showdown %d: realised win share %.2f vs predicted %.2f" % (k, len(v), 100.0 * len(v) / hh, statistics.fmean(x["net"] for x in v), len(sh), statistics.fmean(s for s, e in sh) if sh else float("nan"), statistics.fmean(e for s, e in sh) if sh else float("nan")))
    o.append("ev_def3: trig %.2f, fired %.2f per 100 (counter); " % (100.0 * c["def3.trig"] / hh, 100.0 * c["def3.fired"] / hh) + ("; ".join(parts) or "no fires"))
    return o
for arm in sys.argv[1:]:
    for scn, tn in SCN:
        ref, rb, _ = M.load("rc2_ev3g_dbg_" + scn); A, ab, araw = M.load("rc2_%s_%s" % (arm, scn))
        FR, FA = M.full(ref), M.full(A); d, n = M.pdiff(FA, FR); sel = sorted(set(FA) & set(FR))
        sa = {s: FA[s] for s in sel}; sr = {s: FR[s] for s in sel}
        print("== %s %s: level %s bust %.3f | ev3g %s bust %.3f | diff %s (%d seeds) | records with error/timeout/failed in first pass %d, still excluded %d" % (arm, tn, F.fmt(F.level(sa)), F.bust(sa), F.fmt(F.level(sr)), F.bust(sr), F.fmt(d), n, araw, ab))
        print("\n".join(M.rungs(sa))); print("\n".join(extras(sa)))

if "--vs" in sys.argv: pass
