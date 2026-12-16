"""Aggregate counterfactual passes. diff = hero final stack in the replayed hand minus the baseline hero final stack of the same hand (same start state).
BB/100 = sum(diff) / hero hands dealt (BB = 100 chips). 95% interval: bootstrap over (table, seed) clusters, 4000 resamples, ratio of sums.
Usage: pp_analyze.py > analysis.txt"""
import glob, gzip, json, sys, random
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
SEEDS = list(range(301, 307))


def load(p):
    return json.load(gzip.open(p, "rt"))


def main():
    dealt = {}                                              # (table, seed) -> (family, hands)
    basenet = {}
    for f in glob.glob(str(HERE / "dec" / "*.json.gz")):
        d = load(f)
        if d["tag"]["seed"] not in SEEDS:
            continue
        k = (d["tag"]["table"], d["tag"]["seed"])
        dealt[k] = (d["tag"]["family"], dealt.get(k, (0, 0))[1] + d["dealt"])
    rows_all = {}
    fid = defaultdict(lambda: [0, 0])
    for rule in ("A1", "A2", "B", "Bc"):
        meta = [json.loads(l) for l in open(HERE / "forced" / ("meta_%s.jsonl" % rule))]
        res = []
        cache = {}
        bad = defaultdict(int)
        for m in meta:
            if m["seed"] not in SEEDS or (rule in ("B", "Bc") and m["family"] != "house"):
                continue
            if m["pass"] > 2:
                bad["pass3_dropped"] += 1; continue
            mid = m["match"]
            fcf = HERE / "cf" / ("%s_p%d" % (rule, m["pass"])) / (mid + ".json.gz")
            if not fcf.exists():
                bad["no_cf_file"] += 1; continue
            key = (rule, m["pass"], mid)
            if key not in cache:
                cache[key] = (load(fcf), load(HERE / "base" / (mid + ".json.gz")))
                cf, bs = cache[key]
                for h in cf["hands"]:
                    if not h.get("forced") and "same_all" in h:
                        fid[rule][0] += h["same_all"]; fid[rule][1] += 1
            cf, bs = cache[key]
            if m["hand"] >= len(cf["hands"]):
                bad["hand_missing"] += 1; continue
            ch = cf["hands"][m["hand"]]
            bh = bs["hands"][m["hand"]]
            if not ch.get("applied"):
                bad["not_applied"] += 1; continue
            if not ch.get("same_prefix"):
                bad["prefix_differs"] += 1; continue
            hero = cf["hero"]
            m = dict(m); m["diff"] = ch["final"][hero] - bh["final"][hero]
            res.append(m)
        rows_all[rule] = (res, dict(bad))
    rng = np.random.default_rng(7)

    def stat(res, fam_filter, sel):
        fams = ("ghost", "house", "ref") if fam_filter == "pooled" else (fam_filter,)
        cl = sorted(k for k, v in dealt.items() if v[0] in fams)
        idx = {k: i for i, k in enumerate(cl)}
        Dn = np.array([dealt[k][1] for k in cl], float); N = np.zeros(len(cl)); Cn = np.zeros(len(cl))
        for r in res:
            if r["family"] in fams and sel(r):
                i = idx[(r["table"], r["seed"])]; N[i] += r["diff"]; Cn[i] += 1
        point = N.sum() / Dn.sum()
        bs = []
        for _ in range(4000):
            ix = rng.integers(0, len(cl), len(cl))
            bs.append(N[ix].sum() / Dn[ix].sum())
        lo, hi = np.percentile(bs, [2.5, 97.5])
        n = int(Cn.sum())
        return {"n": n, "per100": 100.0 * n / Dn.sum(), "mean": (N.sum() / n if n else float("nan")), "bb100": point, "lo": lo, "hi": hi}

    def fmt(s):
        return "%5.2f /100h | %7.0f chips | %6.2f [%6.2f, %6.2f]" % (s["per100"], s["mean"], s["bb100"], s["lo"], s["hi"])

    for rule, (res, bad) in rows_all.items():
        print("\n=== %s  priced decisions %d  dropped %s  fidelity(non-forced hands identical) %d/%d" % (rule, len(res), bad, fid[rule][0], fid[rule][1]))
        print("per table family: changed per 100 hands | mean chips per changed | BB/100 [95%]")
        for fam in (("house",) if rule in ("B", "Bc") else ("pooled", "ghost", "house", "ref")):
            print("  %-7s %s" % (fam, fmt(stat(res, fam, lambda r: True))))
        for name, key in (("street", lambda r: r["street"]), ("players in pot", lambda r: "2" if r["npot"] == 2 else ("3" if r["npot"] == 3 else "4+"))):
            print(" by", name, "(BB/100 contributions, denominators = all hero hands)")
            for v in sorted({key(r) for r in res}):
                print("  %-7s " % v + " || ".join("%s %s" % (fam[:5], fmt(stat(res, fam, lambda r, v=v: key(r) == v))) for fam in (("house",) if rule in ("B", "Bc") else ("pooled", "house"))))
        if rule in ("A1", "A2"):
            print(" by bet size (share of pot), pooled / house")
            for v in ("lt50", "50_75", "ge75"):
                print("  %-7s " % v + " || ".join("%s %s" % (fam[:5], fmt(stat(res, fam, lambda r, v=v: r["sgrp"] == v))) for fam in (("house",) if rule in ("B", "Bc") else ("pooled", "house"))))
            print(" by direction, pooled / house")
            for v in ("call", "fold"):
                print("  base %-4s " % v + " || ".join("%s %s" % (fam[:5], fmt(stat(res, fam, lambda r, v=v: r["act"] == v))) for fam in (("house",) if rule in ("B", "Bc") else ("pooled", "house"))))
        else:
            if rule == "B":
                print(" by chosen size")
                for v in ("pot", "p15", "allin"):
                    print("  %-7s %s" % (v, fmt(stat(res, "house", lambda r, v=v: r["new"] == v))))
            print(" by bet vs raise, pooled / house")
            for v in (True, False):
                print("  %-7s " % ("bet" if v else "raise") + " || ".join("%s %s" % (fam[:5], fmt(stat(res, fam, lambda r, v=v: r["is_bet"] == v))) for fam in (("house",) if rule in ("B", "Bc") else ("pooled", "house"))))


main()
