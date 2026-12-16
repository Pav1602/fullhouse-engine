"""E1c: the E1 binned table built only from hero bets (post-flop, not facing a bet, chips put in) that were called or raised; target = hero's true equity against the hands of the opponents that continued
(called, raised or shoved over it on the same street), with the board at the time of the bet.  Same axes, shrinkage and k as E1 (fit_e1.py).  Output e1c_<fam>.json.  Run after fit_e1.py."""
import gzip, json, glob, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *
import est
NB = {"flop": 3, "turn": 4, "river": 5}
rows = {"ghost": [], "house": []}; nbets = {"ghost": 0, "house": 0}
for f in sorted(glob.glob(str(BUST / "raw2/*.json.gz"))):
    m = json.load(gzip.open(f)); fam = m["tag"]["family"]
    for h in m["hands"]:
        ds = [d for d in h["dec"] if d["street"] != "preflop" and d["kind"] == "raise" and d["owed"] == 0 and d["a"] > 0 and "e1key" in d]
        if not ds: continue
        hs = h["seat"]["hero"]; seat_bot = {v: k for k, v in h["seat"].items()}
        hero_evs = [i for i, e in enumerate(h["ev"]) if e[0] == "a" and e[1] == hs]
        for d in ds:
            nbets[fam] += 1
            i = hero_evs[d["k"]]; cont = []
            for e in h["ev"][i + 1:]:
                if e[0] == "s": break
                if e[0] == "a" and e[1] != hs and e[3] in ("call", "raise", "all_in"): cont.append(seat_bot[e[1]])
            if not cont: continue
            board = h["board5"][:NB[d["street"]]]
            p = equity(h["hole"]["hero"], [h["hole"][b] for b in sorted(set(cont))], board, "c|%s|%d" % (d["hid"], d["k"]), nsamp=1500)
            rows[fam].append((d["e1key"], p))
for fam in rows:
    val, N, g = est.fit_e1(rows[fam])
    json.dump({"shape": list(est.SHAPE), "k": 8, "val": [round(float(x), 5) for x in val.ravel()], "n": [int(x) for x in N.ravel()], "global": g, "rows": len(rows[fam]), "bets": nbets[fam]}, open(BUST / ("e1c_%s.json" % fam), "w"))
    print(fam, "bets", nbets[fam], "called/raised rows", len(rows[fam]), "mean eq vs continuing hands", round(g, 3))
