"""B1 identity: ev3g flags + every new flag explicitly off (ev_def3=off, ev_hold=off, ev_rr4_sq=off, ev_lvkeys=off, eq_cal=off) vs frozen ev3g, on the recorded corpus (replay as in tests/test_ev_corrections.py C1).
Also: ev8a itself against frozen ev3g (informative, expected to differ). Run from season2-handoff: .venv/bin/python results/experiments/ev8/identity.py"""
import sys, tempfile, copy
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "tests"))
import test_ev_corrections as T
T.BUILD = Path(tempfile.mkdtemp())
off = T._write(T.BUILD / "off", live_model=True, tracker=True, flags=dict(T.EV3G_FLAGS, ev_def3="off", ev_hold="off", ev_rr4_sq="off", ev_lvkeys="off", eq_cal="off"))
by, mids = T._records()
cmp = dif = 0
for m in mids:
    a = T._replay((m, by[m], T.FROZEN_EV3G))[1]; b = T._replay((m, by[m], off))[1]
    assert len(a) == len(b)
    for x, y in zip(a, b):
        cmp += 1; dif += x != y
print("IDENTITY requests %d differing %d" % (cmp, dif))
