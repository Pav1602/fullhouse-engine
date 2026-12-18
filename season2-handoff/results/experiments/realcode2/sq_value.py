"""python sq_value.py ARM... : squeezed-pot defence (ev4sq) firings: diff vs ev3g, fires/100 hero hands, per-fire value over folding = whole-hand net + chips already in this hand before the decision (preflop rule, so chips in = our bet this street), both tables."""
import sys, statistics
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "forecast"))
import fcmore as M, fcreport as F
for arm in sys.argv[1:]:
    for scn, tn in (("develop_strong", "TOUGH"), ("develop_field", "SOFT")):
        ref, _, _ = M.load("rc2_ev3g_dbg_" + scn); A, _, _ = M.load("rc2_%s_%s" % (arm, scn))
        FR, FA = M.full(ref), M.full(A); d, n = M.pdiff(FA, FR); sel = sorted(set(FA) & set(FR)); sa = {s: FA[s] for s in sel}
        c, hh = F.counters(sa); R = [x for x in F.rows(sa) if x.get("kind") == "rr4sq" and x.get("fired")]
        v = [x["net"] + (x.get("bet") or 0) for x in R]
        print("%s %s: diff vs ev3g %s | fires %.3f per 100 hero hands (%d) | value over folding per fire %+.0f chips [net %+.0f, chips already in %.0f] -> %+.2f BB/100 over all hero hands" % (arm, tn, F.fmt(d), 100.0 * c["ev4sq.fired"] / hh, len(R), statistics.fmean(v) if v else 0, statistics.fmean(x["net"] for x in R) if R else 0, statistics.fmean(x.get("bet") or 0 for x in R) if R else 0, sum(v) / hh))
