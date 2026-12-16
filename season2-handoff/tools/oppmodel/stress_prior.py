#!/usr/bin/env python3
"""Wrong-prior stress test for B2 (shrinkage to the population) and table pooling, in decision value (bb).
Reuses decision_value.scan() opportunities. One process. Priors built from FIT only; TEST only scored.
Designs: A prior from the most-folding half of FIT bots (per situation), scored on TEST opportunities below the median
ORACLE fold probability; B reverse; C house archetypes only (mean of the four fitted types), all TEST; D matched.
Predictors: B2 with prior total c in {2,5,10,20,50,fit}; B2+pool (c in {5,fit}; q = table observations per prior unit
in {5,20,80}); B2own (fit c, learns only from spots where it bluffed); M (mixture, as fitted); ORACLE; ALWAYS; NEVER.
Writes results/oppmodel/stress_prior.json and prints tables."""
import json, os, sys
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *   # noqa
from s9.oppmodel import OppModel
from s9.obs import observe_hand
import decision_value as dv

SITS = ("steal", "rr", "flop")
CS = [1, 2, 5, 10, 20, 50, "fit"]
QS = [5, 20, 80]
POOL_C = [5, "fit"]
PER = [(0, 50), (50, 150), (150, 10 ** 9)]
PNAME = ["1-50", "51-150", "151+"]


def sit_of_key(k):
    b = k.split("|")[0]
    if b in ("pf_vs_raise_bl_late", "pf_vs_raise_nb_late"):
        return "steal"
    if b == "pf_own_vs_rr1":
        return "rr"
    if k == "fb_flop_p1|hu":
        return "flop"
    return None


def main():
    spec = json.load(open(os.path.join(S2, "s9data", "types_v0.json")))
    real = load_real()
    fit, test = split_real(real)
    keys_used = [k for k in spec["keys"] if sit_of_key(k)]
    # ---- priors from FIT only
    fc = defaultdict(lambda: [0, 0])          # (bot,key) -> [folds, n]
    for m in fit:
        for h in m["hands"]:
            for b, k, o in observe_hand(h):
                if k in keys_used:
                    fc[(b, k)][0] += int(o == 0); fc[(b, k)][1] += 1
    prior = {"D": {k: spec["pop"][k]["mean"][0] for k in keys_used}}
    for lab, top in (("A", True), ("B", False)):
        prior[lab] = {}
        for s in SITS:
            ks = [k for k in keys_used if sit_of_key(k) == s]
            rate = {}
            for (b, k), (f, n) in fc.items():
                if sit_of_key(k) == s:
                    r = rate.setdefault(b, [0, 0]); r[0] += f; r[1] += n
            ok = {b: r[0] / r[1] for b, r in rate.items() if r[1] >= 5}
            med = float(np.median(list(ok.values())))
            half = {b for b, v in ok.items() if (v >= med if top else v < med)}
            for k in ks:
                f = sum(fc[(b, k)][0] for b in half if (b, k) in fc); n = sum(fc[(b, k)][1] for b in half if (b, k) in fc)
                prior[lab][k] = (f + 0.5) / (n + 1.0)
    house = [t for t in spec["types"] if t["kind"] == "house"]
    prior["C"] = {k: float(np.mean([t["alpha"][k][0] / sum(t["alpha"][k]) for t in house])) for k in keys_used}
    cfit = {k: spec["pop"][k]["c"] for k in keys_used}
    print("prior means (steal late bl r6, rr r6, flop):", {d: [round(prior[d].get(k, 0), 2) for k in ("pf_vs_raise_bl_late|r6", "pf_own_vs_rr1|r6", "fb_flop_p1|hu")] for d in prior})
    print("fitted c:", {k: round(cfit[k], 1) for k in ("pf_vs_raise_bl_late|r6", "pf_own_vs_rr1|r6", "fb_flop_p1|hu")})
    # ---- replay TEST
    fit_bots = {b for m in fit for h in m["hands"] for b in h["players"]}
    DES = ["A", "B", "C", "D"]
    preds = []
    for d in DES:
        for c in CS:
            preds.append(("B2", d, c, None))
        for c in POOL_C:
            for q in QS:
                preds.append(("POOL", d, c, q))
        preds.append(("B2own", d, "fit", None))
    rows = []
    nh = len(test)
    nplay = []                                  # per match: list of players per hand
    obs_counts = defaultdict(int)               # real observations in each situation (others' play)
    for mi, m in enumerate(test):
        freq = dv.match_freq(m, set(keys_used))
        Mm = OppModel(spec, kappa=0.0)
        cnt = defaultdict(lambda: [0, 0]); tab = defaultdict(lambda: [0, 0])
        own = {d: defaultdict(lambda: [0, 0]) for d in DES}
        nplay.append([len(h["players"]) for h in m["hands"]])
        for hi, h in enumerate(m["hands"]):
            Mm.set_table(h["players"])
            for o in dv.scan(h):
                bots, keys = o["bots"], o["keys"]
                r = {"match": mi, "hand": hi, "sit": o["sit"], "fold": o["fold"], "win": o["win"], "lose": o["lose"], "be": o["be"],
                     "never": any(b not in fit_bots for b in bots)}
                r["M"] = float(np.prod([Mm.predict(b, k)[0] for b, k in zip(bots, keys)]))
                po = 1.0
                for b, k in zip(bots, keys):
                    f, n_ = freq.get((b, k), (0, 0))
                    po *= (f / n_) if n_ else spec["pop"][k]["mean"][0]
                r["ORACLE"] = po
                for (kind, d, c, q) in preds:
                    p = 1.0
                    for b, k in zip(bots, keys):
                        cc = cfit[k] if c == "fit" else float(c)
                        src = own[d] if kind == "B2own" else cnt
                        f, n_ = src[(b, k)]
                        mean = prior[d][k]
                        if kind == "POOL":
                            fo, no = tab[k][0] - cnt[(b, k)][0], tab[k][1] - cnt[(b, k)][1]
                            if no > 0:
                                u = no / q
                                mean = (cc * mean + u * fo / no) / (cc + u)
                                cc = cc + u
                        p *= (f + cc * mean) / (n_ + cc)
                    r[(kind, d, c, q)] = p
                rows.append(r)
                # own-learning variants update only where they would have bluffed
                for d in DES:
                    key = ("B2own", d, "fit", None)
                    if r[key] > o["be"]:
                        kmap = dict(zip(bots, keys))
                        for b, fo_ in o["acted"]:
                            own[d][(b, kmap[b])][0] += int(fo_); own[d][(b, kmap[b])][1] += 1
            for b, k, oc in observe_hand(h):
                if k in cfit:
                    cnt[(b, k)][0] += int(oc == 0); cnt[(b, k)][1] += 1
                    tab[k][0] += int(oc == 0); tab[k][1] += 1
                    obs_counts[sit_of_key(k)] += 1
                Mm.observe(b, k, oc)
            Mm.end_hand(h["players"])
    print("opportunities", len(rows))
    nm = len(test)
    arr = lambda f: np.array([r[f] for r in rows])
    mt, hd, fold = arr("match"), arr("hand"), arr("fold").astype(bool)
    sit = np.array([r["sit"] for r in rows]); win, lose, be = arr("win"), arr("lose"), arr("be")
    orc = arr("ORACLE")
    valif = np.where(fold, win, -lose)
    # subsets: below / above the TEST median ORACLE fold probability, per situation
    low = np.zeros(len(rows), bool)
    for s in SITS:
        mk = sit == s
        low[mk] = orc[mk] < np.median(orc[mk])
    sub = {"A": low, "B": ~low, "C": np.ones(len(rows), bool), "D": np.ones(len(rows), bool)}
    sub["D_on_A"], sub["D_on_B"] = low, ~low
    V = {"ALWAYS": valif, "NEVER": np.zeros(len(rows)), "ORACLE": np.where(orc > be, valif, 0.0), "M": np.where(arr("M") > be, valif, 0.0)}
    for pk in preds:
        V[pk] = np.where(arr(pk) > be, valif, 0.0)
    # hands per period / seat-hands per period per match
    H = np.zeros((nm, 3)); SH = np.zeros((nm, 3))
    for mi in range(nm):
        n = np.array(nplay[mi])
        for j, (lo, hi_) in enumerate(PER):
            sl = n[lo:hi_]; H[mi, j] = len(sl); SH[mi, j] = sl.sum()
    rnd = np.random.RandomState(11)
    idx = rnd.randint(0, nm, (2000, nm))

    def per_match(vec, mask, lo=0, hi_=10 ** 9):
        mk = mask & (hd >= lo) & (hd < hi_)
        return np.bincount(mt[mk], weights=vec[mk], minlength=nm)

    def rate(vec, mask, j=None, seat=False):
        """bb per 100 (table|seat) hands in period j (None = all)."""
        den = SH if seat else H
        if j is None:
            s = per_match(vec, mask); d = den.sum(1)
        else:
            s = per_match(vec, mask, *PER[j]); d = den[:, j]
        return s.sum() / d.sum() * 100, s[idx].sum(1) / d[idx].sum(1) * 100

    def cum(vec, mask, X):
        s = per_match(vec, mask, 0, X)
        return s.mean(), s[idx].mean(1)
    f2 = lambda x: "%.2f [%.2f, %.2f]" % (x[0], np.percentile(x[1], 2.5), np.percentile(x[1], 97.5))
    out = {"n_opps": {s: int((sit == s).sum()) for s in SITS}}
    seat_hands = SH.sum(); tab_hands = H.sum()
    out["opps_per100_table_hands"] = {s: float((sit == s).sum() / tab_hands * 100) for s in SITS}
    out["opps_per100_seat_hands"] = {s: float((sit == s).sum() / seat_hands * 100) for s in SITS}
    out["real_obs_per100_table_hands"] = {s: float(obs_counts[s] / tab_hands * 100) for s in SITS}
    out["avg_players"] = float(seat_hands / tab_hands)
    print(json.dumps({k: out[k] for k in out if k != "n_opps"}, indent=0))
    res = {}
    for d in DES:
        mk = sub[d]
        ref_mk = mk
        names = ["ALWAYS", "NEVER", "ORACLE", "M"] + [pk for pk in preds if pk[1] == d]
        for nme in names:
            vec = V[nme]
            ent = {"total_table": f2(rate(vec, mk)), "total_seat": f2(rate(vec, mk, None, True))}
            for j in range(3):
                ent["table_" + PNAME[j]] = f2(rate(vec, mk, j)); ent["seat_" + PNAME[j]] = f2(rate(vec, mk, j, True))
            if isinstance(nme, tuple):
                ref = V[("B2", "D", "fit", None)]           # matched prior, fitted c, same subset and opportunities
                ent["seat_total_vs_D"] = f2(rate(vec - ref, mk, None, True))
                for X in (50, 150, 10 ** 9):
                    ent["cumloss_vs_D_by_%s" % ("end" if X > 1000 else X)] = f2(cum(ref - vec, mk, X))
            res["%s|%s" % (d, nme if not isinstance(nme, tuple) else "%s_c%s%s" % (nme[0], nme[2], "" if nme[3] is None else "_q%d" % nme[3]))] = ent
    out["res"] = res
    json.dump(out, open(os.path.join(RES, "stress_prior.json"), "w"), indent=1)
    # ---- compact printed summaries (per 100 SEAT hands, total)
    def pt(vec, mk, seat=True):
        return rate(vec, mk, None, seat)[0]
    print("\nTOTAL value, bb per 100 seat-hands (columns: design A on low-fold, B on high-fold, C all, D all)")
    for lab, getv in [("ALWAYS", lambda d: V["ALWAYS"]), ("NEVER", lambda d: V["NEVER"]), ("ORACLE", lambda d: V["ORACLE"]), ("M", lambda d: V["M"])] + \
            [("B2 c=%s" % c, (lambda c: lambda d: V[("B2", d, c, None)])(c)) for c in CS] + \
            [("POOL c=%s q=%d" % (c, q), (lambda c, q: lambda d: V[("POOL", d, c, q)])(c, q)) for c in POOL_C for q in QS] + \
            [("B2own c=fit", lambda d: V[("B2own", d, "fit", None)])]:
        print("%-16s" % lab, "  ".join("%s %6.2f" % (d, pt(getv(d), sub[d])) for d in DES), "| D on A-subset %.2f, B-subset %.2f" % (pt(getv("D"), sub["D_on_A"]), pt(getv("D"), sub["D_on_B"])))
    print("\nPeriods (seat bb/100 seat-hands) for B2 c in {5,fit} + pool, design: 1-50 / 51-150 / 151+")
    for d in DES:
        for lab, key in [("B2 c=5", ("B2", d, 5, None)), ("B2 fit", ("B2", d, "fit", None)), ("B2 c=50", ("B2", d, 50, None)), ("POOL fit q20", ("POOL", d, "fit", 20)), ("POOL c5 q20", ("POOL", d, 5, 20)), ("M", "M")]:
            print(d, "%-13s" % lab, [round(rate(V[key], sub[d], j, True)[0], 2) for j in range(3)], "cumloss vs D@50/150/end (table bb/match)", [round(cum(V[("B2", "D", "fit", None)] - V[key], sub[d], X)[0], 2) if key != "M" else None for X in (50, 150, 10 ** 9)])


if __name__ == "__main__":
    main()
