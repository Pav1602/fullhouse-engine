#!/usr/bin/env python3
"""Precompute postflop strength vectors (samples=24) for every board seen in the tapes; 4 processes.
.venv/bin/python tools/ghost/precompute_strength.py"""
import multiprocessing as mp, os, pickle, sys, time
import numpy as np
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from s9 import ghost as G
RES = os.path.join(S2, "results", "ghost")
SAMPLES = 24

def boards():
    out = set()
    for w in ("bench", "real"):
        tp = pickle.load(open(os.path.join(RES, "tapes_%s.pkl" % w), "rb"))
        for t in tp.values():
            for h in t["hands"]:
                streets = {s["street"] for s in h["steps"]}
                for st in streets:
                    if st >= 1 and len(h["board"]) >= st + 2:
                        out.add(tuple(G._cards_ids(h["board"][:st + 2])))
    return sorted(out)

def work(chunk):
    res = {}
    for b in chunk:
        bd = G.board_data(list(b), SAMPLES)
        res[b] = bd.ctx.s.astype(np.float32)
        if len(G._BOARD_CACHE) > 8:
            G._BOARD_CACHE.clear()
    return res

if __name__ == "__main__":
    t0 = time.time()
    bs = boards()
    print(len(bs), "boards", flush=True)
    chunks = [bs[i::64] for i in range(64)]
    out = {}
    with mp.Pool(4) as p:
        for i, r in enumerate(p.imap_unordered(work, chunks)):
            out.update(r)
            print(i + 1, "/64", "%.0fs" % (time.time() - t0), flush=True)
    ks = list(out)
    np.save(os.path.join(RES, "strength_%d.npy" % SAMPLES), np.stack([out[k] for k in ks]).astype(np.float32))
    pickle.dump({k: i for i, k in enumerate(ks)}, open(os.path.join(RES, "strength_%d_index.pkl" % SAMPLES), "wb"))
