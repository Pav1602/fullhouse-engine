"""Task D: how often a hero decision puts >= half of the hero's hand-start stack at risk, by hand band and cover status.
  cd season2-handoff && nice -n 19 .venv/bin/python results/experiments/stackvalue/d_decisions.py   -> d_decisions.json
(1) action logs (hero ev3g_debug records with 'dec' and 'ev'): a crossing decision = the first non-fold hero decision of a hand after which the hero's chips
in the hand ('cum') are >= 0.5 x hand-start stack S0 (and a second count for >= 0.99 x S0 = all-in). 'Hero covers' = S0 > the hand-start stack of every
opponent still live at the decision; otherwise 'covered' (some live opponent has at least as many chips, so hero can bust).
Sets: rival = forecast/bust/raw (96 matches); ghost, house = bust/raw2 (family tag); reference bots: no 'dec' records stored (not used).
(2) stack-path proxy on the ev8b records (all five fields, incl. the real tough table which has no action logs): hands in which the hero's net result is
>= 0.5 x S0 in absolute value (a lower bound on at-risk decisions: it misses stacks put in that won the pot uncontested or were folded away);
cover status: S0 > the largest hand-start stack among the other players alive at hand start.  CI: bootstrap over matches."""
import glob, gzip, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
import common as C
S2 = C.S2
BANDS = [("1-50", 0, 49), ("51-150", 50, 149), ("151-400", 150, 399)]
def band(h): return next(n for n, lo, hi in BANDS if lo <= h <= hi)

def scan(path):
    r = json.load(gzip.open(path, "rt"))
    if any(f in i for i in r["ids"] for f in C.FORBID): return None
    hero = r["hero"]; rows = []
    for h in r["hands"]:
        if hero not in h.get("start", {}): continue
        seat = h["seat"]; hs = seat[hero]; inv_seat = {v: k for k, v in seat.items()}
        S0 = h["start"][hero]
        if S0 <= 0: continue
        ev = h["ev"]; hero_idx = [i for i, e in enumerate(ev) if e[0] == "a" and e[1] == hs]
        prev = 0; got = {"half": None, "allin": None}
        for d in h.get("dec", []):
            k = d["k"]
            if d["act"] == "fold" or k >= len(hero_idx): continue
            cum = d.get("cum", 0)
            for lab, thr in (("half", 0.5), ("allin", 0.99)):
                if got[lab] is None and cum >= thr * S0:
                    i = hero_idx[k]; folded = {e[1] for e in ev[:i] if e[0] == "a" and e[3] == "fold"}
                    live = [b for b, s in h["start"].items() if b != hero and s > 0 and seat[b] not in folded]
                    if not live: continue
                    got[lab] = bool(S0 > max(h["start"][b] for b in live))
        rows.append((h["n"], got["half"], got["allin"]))
    return rows, len(r["hands"])

def summarize(files, name):
    per = []                                   # per match: counts[band][cover][thr]
    for f in files:
        o = scan(f)
        if o is None: continue
        rows, _ = o; c = np.zeros((3, 2, 2))
        for n, hf, af in rows:
            b = [i for i, (nm, lo, hi) in enumerate(BANDS) if lo <= n <= hi][0]
            if hf is not None: c[b, 0 if hf else 1, 0] += 1
            if af is not None: c[b, 0 if af else 1, 1] += 1
        per.append(c)
    return per

def boot(per, rng, nb=1000):
    A = np.array(per); n = len(A); pt = A.mean(0)
    bs = np.array([A[rng.integers(0, n, n)].mean(0) for _ in range(nb)])
    return pt, np.percentile(bs, 2.5, axis=0), np.percentile(bs, 97.5, axis=0), n

def proxy(M):
    per = []
    for m in M:
        c = np.zeros((3, 2))
        for h in range(m["H"]):
            s = m["st"]["hero"][h]
            if s <= 0: continue
            net = (m["st"]["hero"][h + 1] if h + 1 < m["H"] else m["final"]["hero"]) - s
            if abs(net) < 0.5 * s: continue
            oth = [m["st"][b][h] for b in m["ids"] if b != "hero" and m["st"][b][h] > 0]
            b = [i for i, (nm, lo, hi) in enumerate(BANDS) if lo <= h <= hi][0]
            c[b, 0 if s > max(oth) else 1] += 1
        per.append(c)
    return per

if __name__ == "__main__":
    rng = np.random.default_rng(3); out = {"action_log": {}, "proxy_ev8b": {}}
    sets = {"rival (ev3g_debug, forecast/bust/raw)": sorted(glob.glob(str(S2 / "results/experiments/forecast/bust/raw/fb_*.json.gz"))),
            "ghost (ev3g_debug, bust/raw2)": sorted(glob.glob(str(S2 / "results/experiments/bust/raw2/bu_develop_ghost*.json.gz"))),
            "house (ev3g_debug, bust/raw2)": sorted(f for f in glob.glob(str(S2 / "results/experiments/bust/raw2/bu_develop_*.json.gz")) if "ghost" not in f),
            }
    for name, files in sets.items():
        per = summarize(files, name)
        if not per: print(name, "no usable records"); continue
        pt, lo, hi, n = boot(per, rng)
        out["action_log"][name] = {"n_matches": n, "bands": {}}
        for b, (bn, _, _) in enumerate(BANDS):
            out["action_log"][name]["bands"][bn] = {"covers_half": [pt[b, 0, 0], lo[b, 0, 0], hi[b, 0, 0]], "covered_half": [pt[b, 1, 0], lo[b, 1, 0], hi[b, 1, 0]],
                                                    "covers_allin": [pt[b, 0, 1], lo[b, 0, 1], hi[b, 0, 1]], "covered_allin": [pt[b, 1, 1], lo[b, 1, 1], hi[b, 1, 1]]}
        tot = pt.sum(0)
        out["action_log"][name]["total_per_match"] = {"covers_half": float(pt[:, 0, 0].sum()), "covered_half": float(pt[:, 1, 0].sum())}
        print(name, n, "per match, covers/covered (>=half):", {bn: (round(pt[b, 0, 0], 2), round(pt[b, 1, 0], 2)) for b, (bn, _, _) in enumerate(BANDS)})
    for f in C.FIELDS:
        M, _ = C.load(f, "ev8b"); per = proxy(M); A = np.array(per); n = len(A); pt = A.mean(0)
        bs = np.array([A[rng.integers(0, n, n)].mean(0) for _ in range(1000)]); lo, hi = np.percentile(bs, 2.5, 0), np.percentile(bs, 97.5, 0)
        out["proxy_ev8b"][f] = {"n_matches": n, "bands": {bn: {"covers": [pt[b, 0], lo[b, 0], hi[b, 0]], "covered": [pt[b, 1], lo[b, 1], hi[b, 1]]} for b, (bn, _, _) in enumerate(BANDS)}}
        print("proxy", f, n, {bn: (round(pt[b, 0], 2), round(pt[b, 1], 2)) for b, (bn, _, _) in enumerate(BANDS)})
    json.dump(out, open(HERE / "d_decisions.json", "w"), indent=1)
