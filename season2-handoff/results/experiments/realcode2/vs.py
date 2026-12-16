"""python vs.py ARM_A ARM_B : ARM_A minus ARM_B on both tables (paired by seed)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "forecast"))
import fcmore as M, fcreport as F
for scn, tn in (("develop_strong", "TOUGH"), ("develop_field", "SOFT")):
    A, _, _ = M.load("rc2_%s_%s" % (sys.argv[1], scn)); B, _, _ = M.load("rc2_%s_%s" % (sys.argv[2], scn))
    d, n = M.pdiff(M.full(A), M.full(B)); print(tn, sys.argv[1], "minus", sys.argv[2], F.fmt(d), n, "seeds")
