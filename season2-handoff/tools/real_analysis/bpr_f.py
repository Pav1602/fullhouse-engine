"""F estimator: the existing frequency-implied ghost ranges (s9/ghost.py), rebuilt with C (population frequencies)
from the FIT half of the parity split only, and the player's own whole-data frequencies O for reference.
Writes results/real_analysis/bpr_F.pkl: {(mid, hn, t): {"fwd_C","fwd_O" (bettor O's weights before P's call),
"rev_C","rev_O" (caller P's weights after its call)}}.   .venv/bin/python tools/real_analysis/bpr_f.py"""
import os, sys, pickle, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from bpr_common import *      # noqa
import ghosteval as GE         # tools/ghost
from tools.ghost.data import build_tapes


def main():
    t0 = time.time()
    ms = load_split()
    GE.install_ctx()
    ev = [e for e in build_events(ms) if e["big"]]
    want = defaultdict(list)
    for e in ev:
        want[(e["mid"], e["hn"])].append(e)
    tapes = build_tapes(ms, log=None)
    fit = json.load(open(os.path.join(S2, "results", "ghost", "fit_real.json")))
    params = G.Params(beta=fit["beta"], tau=fit["tau"], preflop=fit["ordering"])
    print("params", fit["beta"], fit["tau"], fit["ordering"], "tapes built %.0fs" % (time.time() - t0), flush=True)
    out = {}
    for m in ms:
        tp = tapes[m["match_id"]]
        hmap = {h["hand_num"]: h for h in tp["hands"]}
        for h in m["hands"]:
            key = (m["match_id"], h["rec"]["hand_num"])
            if key not in want:
                continue
            th = hmap.get(h["rec"]["hand_num"])
            if th is None:
                continue
            hole, board = th["hole"], th["board"]
            rng = {s: {b: G.Range(params=params) for b in hole} for s in ("C", "O")}
            tset = defaultdict(list)
            for e in want[key]:
                tset[e["t"]].append(e)
            steps = {s["i"]: s for s in th["steps"]}
            for st in th["steps"]:
                bot, sidx, i = st["bot"], st["street"], st["i"]
                if sidx >= 1 and len(board) < sidx + 2:
                    continue
                bs = board[:sidx + 2] if sidx >= 1 else []
                evs = tset.get(i, [])
                snap = {}
                for e in evs:
                    snap[id(e)] = {"fwd_" + s: rng[s][e["o"]].w.astype(np.float32) for s in ("C", "O")}
                if st["key"] is not None:
                    for s, fk in (("C", "fC"), ("O", "fO")):
                        rng[s][bot].update(st["o"], st[fk], st["kind"], board=bs, street=sidx, params=params)
                for e in evs:
                    d = snap[id(e)]
                    for s in ("C", "O"):
                        d["rev_" + s] = rng[s][e["p"]].w.astype(np.float32)
                    out[(e["mid"], e["hn"], e["t"])] = d
    pickle.dump(out, open(os.path.join(OUT, "bpr_F.pkl"), "wb"))
    print("events with F", len(out), "of", len(ev), "%.0fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
