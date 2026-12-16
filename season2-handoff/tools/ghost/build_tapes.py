#!/usr/bin/env python3
"""Build tapes (decision steps with C/O/L frequencies) for bench and real.  .venv/bin/python tools/ghost/build_tapes.py bench|real"""
import os, pickle, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data import *   # noqa
if __name__ == "__main__":
    which = sys.argv[1]
    t0 = time.time()
    ms = load_bench() if which == "bench" else load_real()
    print(which, len(ms), "matches", sum(len(m["hands"]) for m in ms), "hands", "%.0fs" % (time.time() - t0), flush=True)
    tapes = build_tapes(ms)
    pickle.dump(tapes, open(os.path.join(RES, "tapes_%s.pkl" % which), "wb"))
    nst = sum(len(h["steps"]) for t in tapes.values() for h in t["hands"])
    nk = sum(1 for t in tapes.values() for h in t["hands"] for s in h["steps"] if s["key"])
    print("steps", nst, "with key", nk, "%.0fs" % (time.time() - t0))
