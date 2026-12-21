#!/usr/bin/env python3
"""Structural prior for fold-to-re-raise (offline only; nothing here changes a bot).
Idea: an opponent that continues against a re-raise with a roughly fixed strong set folds 1 - c/open_freq of the time, so
opening width (visible every orbit) predicts the response before we pay to learn it.

Subcommands (<= 4 processes):  cache | describe | fit | test_a | learn | house | mixed | calib | all
Keys used: pf_first_b1..b4 (first-in: fold/limp/raise), pf_vs_raise_* (facing one raise), pf_own_vs_rr1|reg (own raise facing a re-raise).
Predictor SP (3 fitted numbers m, b1, b2):  with u_open, z2 = shrunk log ratios observed/expected under the population,
   logit f_prior = logit f0(reg) + b1 * z_open + b2 * z_other ;   p = (n_fold + c f_prior) / (n_rr1 + c)   (c = shipped prior total)
   z = log((obs + m) / (exp + m)),  exp = sum over the opponent's own opportunities of the population mean outcome of that key.
All signals come from ordinary hands (observe_hand), so no extra cost; zero hands -> z = 0 -> population value.
"""
import csv, json, math, multiprocessing as mp, os, pickle, sys, time
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *   # noqa
from s9.obs import observe_hand, regime
import decision_value as dv

SPEC = json.load(open(os.path.join(S2, "s9data", "types_v0.json")))
POP = SPEC["pop"]
CACHE = os.path.join(RES, "sp_cache.pkl")
PROBE = os.path.join(S2, "results", "experiments", "probe_reraise")
KEEP = ("pf_first_b", "pf_vs_raise", "pf_own_vs_rr1", "sz_open")
FI = ["pf_first_b1", "pf_first_b2", "pf_first_b3", "pf_first_b4"]
VR = [k for k in SPEC["keys"] if k.startswith("pf_vs_raise_")]
RR = {r: "pf_own_vs_rr1|" + r for r in ("r2", "r4", "r6")}
F0 = {r: POP[k]["mean"][0] for r, k in RR.items()}
CPRIOR = {r: POP[k]["c"] for r, k in RR.items()}


def is_arch(b):
    return b.startswith("nlhe6-")


def arch_of(b):
    if b.startswith("nlhe6-"):
        return b.split("-")[1]
    if b == "hero_standin":
        return "hero"
    return "ref:" + b.split("_nlhe")[0] if b.startswith("filler") else "ref"


def pop_group(b):
    return "house" if is_arch(b) else "ref"


# ------------------------------------------------------------------------------------------------ cache
def _prep(args):
    m, want_opps = args
    hands = []
    for hi, h in enumerate(m["hands"]):
        ob = [(b, k, o) for b, k, o in observe_hand(h) if k.startswith(KEEP)]
        hands.append({"players": h["players"], "obs": ob})
    opps = []
    if want_opps:
        for hi, h in enumerate(m["hands"]):
            for o in dv.scan(h):
                if o["sit"] == "rr":
                    opps.append({"hand": hi, "fold": o["fold"], "win": o["win"], "lose": o["lose"], "be": o["be"], "bot": o["bots"][0], "key": o["keys"][0]})
    return {"mid": m["match_id"], "hands": hands, "opps": opps, "bots": list(m.get("bots", [])), "kin_meta": m.get("kin_meta")}


def build_cache():
    real = load_real()
    fit, test = split_real(real)
    ref = load_jsonl("ref")
    house = load_jsonl("fit")
    bench = [json.loads(l) for l in open(os.path.join(RES, "kin_bench.jsonl"))]
    sets = {"real_fit": fit, "real_test": test, "house_fit": house, "ref_fit": ref[:20], "ref_test": ref[20:],
            "kin_one": [m for m in bench if m["match_id"].startswith("kone")], "kin_mix": [m for m in bench if m["match_id"].startswith("kmix")]}
    out = {}
    with mp.Pool(4) as p:
        for k, ms in sets.items():
            t = time.time()
            out[k] = p.map(_prep, [(m, k == "real_test") for m in ms], chunksize=2)
            print(k, len(ms), "%.0fs" % (time.time() - t), flush=True)
    pickle.dump(out, open(CACHE, "wb"))


def load_cache():
    return pickle.load(open(CACHE, "rb"))


# ------------------------------------------------------------------------------------------------ signal state
class Sig:
    """Per-opponent running counts of the cheap signals + the SP prior. Pure python, microseconds per call."""
    __slots__ = ("fi_n", "fi_r", "fi_l", "fi_er", "fi_el", "vr_n", "vr_f", "vr_r", "vr_ef", "vr_er", "rr_n", "rr_f", "rr_c", "rr_r", "sz", "szn", "hands")

    def __init__(self):
        self.fi_n = [0] * 4; self.fi_r = 0; self.fi_l = 0; self.fi_er = 0.0; self.fi_el = 0.0
        self.vr_n = 0; self.vr_f = 0; self.vr_r = 0; self.vr_ef = 0.0; self.vr_er = 0.0
        self.rr_n = [0, 0, 0]; self.rr_f = [0, 0, 0]; self.rr_c = [0, 0, 0]; self.rr_r = [0, 0, 0]
        self.sz = 0.0; self.szn = 0
        self.hands = 0


REGI = {"r2": 0, "r4": 1, "r6": 2}
_FI_IDX = {k: i for i, k in enumerate(FI)}
_FI_ER = [POP[k]["mean"][2] for k in FI]
_FI_EL = [POP[k]["mean"][1] for k in FI]
_VR_EF = {k: POP[k]["mean"][0] for k in VR}
_VR_ER = {k: POP[k]["mean"][2] for k in VR}


def sig_observe(s, key, o):
    if key.startswith("pf_first_b"):
        i = _FI_IDX.get(key)
        if i is None:
            return
        s.fi_n[i] += 1
        s.fi_er += _FI_ER[i]; s.fi_el += _FI_EL[i]
        s.fi_r += o == 2; s.fi_l += o == 1
    elif key.startswith("pf_vs_raise"):
        if key not in _VR_EF:
            return
        s.vr_n += 1; s.vr_ef += _VR_EF[key]; s.vr_er += _VR_ER[key]
        s.vr_f += o == 0; s.vr_r += o == 2
    elif key.startswith("pf_own_vs_rr1"):
        ri = REGI[key.split("|")[1]]
        s.rr_n[ri] += 1; s.rr_f[ri] += o == 0; s.rr_c[ri] += o == 1; s.rr_r[ri] += o == 2
    elif key.startswith("sz_open"):
        s.sz += o; s.szn += 1


def zlog(obs, exp, m):
    return math.log((obs + m) / (exp + m))


def pmap(fn, args, procs=4):
    with mp.Pool(procs) as p:
        return p.map(fn, args, chunksize=1)


# ================================================================================================ 1. describe
def bot_table(names, cache):
    agg = defaultdict(Sig)
    for nm in names:
        for m in cache[nm]:
            for h in m["hands"]:
                for b, k, o in h["obs"]:
                    sig_observe(agg[b], k, o)
                for b in h["players"]:
                    agg[b].hands += 1
    return agg


def strip_id(b):
    parts = b.rsplit("_", 1)
    return parts[0] if len(parts) == 2 and parts[1].isdigit() else b


def probe_fold(path, house):
    d = defaultdict(lambda: [0, 0, 0, 0])
    for r in csv.DictReader(open(path)):
        resp = r["opener_response"]
        if resp not in ("fold", "call", "raise", "all_in"):
            continue
        b = strip_id(r["opener_id"]) if house else r["opener_id"]
        x = d[b]; x[3] += 1
        x[0] += resp == "fold"; x[1] += resp == "call"; x[2] += resp in ("raise", "all_in")
    return d


def row_of(b, s, pr=None):
    fin = s.fi_n
    return {"bot": b, "hands": s.hands, "fi_n": sum(fin), "open": s.fi_r / max(sum(fin), 1), "limp": s.fi_l / max(sum(fin), 1),
            "n_early": fin[3], "n_co": fin[2], "n_btn": fin[1], "n_sb": fin[0],
            "vr_n": s.vr_n, "3bet": s.vr_r / max(s.vr_n, 1), "fold_open": s.vr_f / max(s.vr_n, 1),
            "rr_n": sum(s.rr_n), "rr_fold": sum(s.rr_f) / max(sum(s.rr_n), 1), "rr_call": sum(s.rr_c) / max(sum(s.rr_n), 1), "rr_raise": sum(s.rr_r) / max(sum(s.rr_n), 1),
            "szmean": s.sz / max(s.szn, 1),
            "probe_n": pr[3] if pr else 0, "probe_fold": (pr[0] / pr[3]) if pr and pr[3] else None,
            "probe_call": (pr[1] / pr[3]) if pr and pr[3] else None, "probe_raise": (pr[2] / pr[3]) if pr and pr[3] else None}


def pos_open(names, cache):
    """open freq by position group per bot: need per-key counts; recompute."""
    cnt = defaultdict(lambda: np.zeros((4, 3)))
    for nm in names:
        for m in cache[nm]:
            for h in m["hands"]:
                for b, k, o in h["obs"]:
                    if k.startswith("pf_first_b") and k in _FI_IDX:
                        cnt[b][_FI_IDX[k], o] += 1
    return cnt


def binom_ll(p, f, n):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return float(np.sum(f * np.log(p) + (n - f) * np.log(1 - p)))


def fit_forms(rows):
    """Bot-level binomial MLE on rows with rr_n >= 1: constant, 1-c/open, logistic(open), logistic(4 signals). -> dict of (loglik, k)."""
    from scipy.optimize import minimize
    n = np.array([r["rr_n"] for r in rows], float); f = np.array([r["rr_fold"] * r["rr_n"] for r in rows])
    op = np.array([max(r["open"], 1e-3) for r in rows])
    out = {}
    p0 = f.sum() / n.sum(); out["constant"] = (binom_ll(p0, f, n), 1, {"p": p0})
    res = minimize(lambda c: -binom_ll(np.clip(1 - c[0] / op, 0.0, 1.0), f, n), [0.1], method="Nelder-Mead")
    out["1-c/open"] = (-res.fun, 1, {"c": float(res.x[0])})
    X1 = np.log(op / (1 - np.clip(op, 0, 0.999)))
    res = minimize(lambda t: -binom_ll(1 / (1 + np.exp(-(t[0] + t[1] * X1))), f, n), [1.0, 0.0], method="Nelder-Mead")
    out["logit(open)"] = (-res.fun, 2, {"a": float(res.x[0]), "b": float(res.x[1])})
    X = np.column_stack([np.log(op), [math.log(max(r["limp"], 1e-3)) for r in rows], [math.log(max(r["3bet"], 1e-3)) for r in rows],
                         [math.log(max(r["fold_open"], 1e-3)) for r in rows]])
    X = (X - X.mean(0))
    res = minimize(lambda t: -binom_ll(1 / (1 + np.exp(-(t[0] + X @ t[1:]))), f, n), np.zeros(5), method="Nelder-Mead", options={"maxiter": 4000})
    out["logit(4 signals)"] = (-res.fun, 5, {"b": [round(float(x), 2) for x in res.x[1:]]})
    return out


def cmd_describe(nmin=10):
    from scipy.stats import spearmanr
    C = load_cache()
    pops = {}
    real = bot_table(["real_fit"], C)
    pops["real (FIT)"] = [row_of(b, s) for b, s in real.items() if sum(s.rr_n) >= nmin and sum(s.fi_n) >= 30]
    hp = probe_fold(os.path.join(PROBE, "attempts_P1.csv"), True)
    hs = bot_table(["house_fit"], C)
    pops["house (e0/e1)"] = [row_of(b, s, hp.get(b)) for b, s in hs.items() if sum(s.rr_n) >= nmin]
    rp = probe_fold(os.path.join(PROBE, "attempts_R1.csv"), False)
    rs = bot_table(["ref_fit"], C)
    pops["reference"] = [row_of(b, s, rp.get(b)) for b, s in rs.items() if b in ("aggressor", "mathematician", "ref_bot_2", "shark", "template")]
    out = {"nmin": nmin, "tables": pops}
    po = {}
    for nm, names in (("real (FIT)", ["real_fit"]), ("house (e0/e1)", ["house_fit"]), ("reference", ["ref_fit"])):
        po[nm] = {b: v for b, v in pos_open(names, C).items()}
    print("rr1 (own raise facing re-raise) min opportunities per bot:", nmin)
    for nm, rows in pops.items():
        print("\n==", nm, "bots:", len(rows))
        if nm == "real (FIT)":
            fo = sorted(rows, key=lambda r: -r["rr_n"])[:12]
            print("  (top 12 by rr n; %d bots total)" % len(rows))
            show = fo
        else:
            show = rows
        print("  %-26s %5s %5s %5s | %5s %5s %5s %5s | %5s %5s %5s | %4s %5s %5s %5s | probe n fold" % ("bot", "hands", "open", "limp", "EP", "CO", "BTN", "SB", "3bet", "fold", "szbin", "rr_n", "fold", "call", "raise"))
        for r in show:
            c = po[nm].get(r["bot"], np.zeros((4, 3)))
            g = lambda i: (c[i, 2] / max(c[i].sum(), 1))
            print("  %-26s %5d %5.2f %5.2f | %5.2f %5.2f %5.2f %5.2f | %5.2f %5.2f %5.2f | %4d %5.2f %5.2f %5.2f | %s" % (
                r["bot"][:26], r["hands"], r["open"], r["limp"], g(3), g(2), g(1), g(0), r["3bet"], r["fold_open"], r["szmean"], r["rr_n"], r["rr_fold"], r["rr_call"], r["rr_raise"],
                ("%d %.2f" % (r["probe_n"], r["probe_fold"])) if r["probe_fold"] is not None else "-"))

    def corr(rows, x, y="rr_fold"):
        rs = [r for r in rows if r[y] is not None]
        if len(rs) < 4:
            return (None, len(rs))
        rho, p = spearmanr([r[x] for r in rs], [r[y] for r in rs])
        return (float(rho), len(rs), float(p))
    allrows = [dict(r, pop=nm) for nm, rr in pops.items() for r in rr]
    # reference: only bots that ever open (rr_n>=nmin)
    sel = lambda rows: [r for r in rows if r["rr_n"] >= nmin]
    print("\nSpearman (bots with rr_n >= %d): signal vs rr fold rate" % nmin)
    summ = {}
    for sg in ("open", "limp", "3bet", "fold_open", "szmean"):
        line = {}
        for nm, rr in pops.items():
            line[nm] = corr(sel(rr), sg)
        line["all 3"] = corr(sel(allrows), sg)
        line["house+ref"] = corr(sel([r for r in allrows if r["pop"] != "real (FIT)"]), sg)
        summ[sg] = line
        print("  %-9s " % sg + "  ".join("%s: %s" % (k, ("rho %+.2f n=%d p=%.3f" % v) if v[0] is not None else "n=%d" % v[1]) for k, v in line.items()))
    # by position group
    print("\nSpearman, open freq by position group vs rr fold (bots with >= 20 first-in chances in the group)")
    for nm, rr in pops.items():
        line = []
        for gi, gn in ((3, "EP"), (2, "CO"), (1, "BTN"), (0, "SB")):
            rs = [r for r in sel(rr) if po[nm].get(r["bot"], np.zeros((4, 3)))[gi].sum() >= 20]
            if len(rs) >= 8:
                rho, pv = spearmanr([po[nm][r["bot"]][gi, 2] / po[nm][r["bot"]][gi].sum() for r in rs], [r["rr_fold"] for r in rs])
                line.append("%s rho %+.2f (n=%d)" % (gn, rho, len(rs)))
        print("  %-14s %s" % (nm, "; ".join(line) if line else "too few bots"))
    # probe fold for house+ref
    pr_rows = [r for r in allrows if r["pop"] != "real (FIT)" and r["probe_fold"] is not None and r["probe_n"] >= 20]
    print("\nProbe response (our min re-raise, hero any hand) vs open freq: house+ref bots with probe n>=20: %d" % len(pr_rows))
    for r in pr_rows:
        print("  %-26s open %.2f probe fold %.2f call %.2f raise %.2f n=%d | ordinary rr fold %.2f (n=%d)" % (r["bot"][:26], r["open"], r["probe_fold"], r["probe_call"], r["probe_raise"], r["probe_n"], r["rr_fold"], r["rr_n"]))
    out["spearman"] = summ
    out["spearman_probe_open"] = list(spearmanr([r["open"] for r in pr_rows], [r["probe_fold"] for r in pr_rows])) if len(pr_rows) > 3 else None
    print("  Spearman open vs probe fold (house+ref):", out["spearman_probe_open"])
    # forms
    forms = {}
    for nm, rr in list(pops.items()) + [("all 3", allrows), ("house+ref", [r for r in allrows if r["pop"] != "real (FIT)"])]:
        rs = sel(rr)
        if len(rs) >= 5:
            forms[nm] = fit_forms(rs)
            print("\nforms, %s (n bots %d): " % (nm, len(rs)) + " | ".join("%s ll %.1f k=%d %s" % (k, v[0], v[1], v[2]) for k, v in forms[nm].items()))
    out["forms"] = {k: {f: [v[0], v[1], v[2]] for f, v in fm.items()} for k, fm in forms.items()}
    json.dump(out, open(os.path.join(RES, "sp_describe.json"), "w"), indent=1, default=float)




# ================================================================================================ 2. fit (FIT data only)
MU_SZ = float(np.dot(np.arange(5), POP["sz_open"]["mean"]))
F0V = np.array([F0["r2"], F0["r4"], F0["r6"]])
CV = np.array([CPRIOR["r2"], CPRIOR["r4"], CPRIOR["r6"]])


def events(cache, names):
    """One row per real rr1 observation (prediction made from state before the hand). Columns:
    ds, reg, fold, hands, rr_n, rr_f, fi_r, fi_er, fi_l, fi_el, vr_r, vr_er, vr_f, vr_ef."""
    rows = []
    for di, nm in enumerate(names):
        for mi, m in enumerate(cache[nm]):
            sg = defaultdict(Sig)
            for h in m["hands"]:
                for b, k, o in h["obs"]:
                    if k.startswith("pf_own_vs_rr1"):
                        s = sg[b]
                        rows.append((di, REGI[k.split("|")[1]], int(o == 0), s.hands, s.rr_n[REGI[k.split("|")[1]]], s.rr_f[REGI[k.split("|")[1]]], s.fi_r, s.fi_er, s.fi_l, s.fi_el, s.vr_r, s.vr_er, s.vr_f, s.vr_ef, mi, s.sz, s.szn))
                for b, k, o in h["obs"]:
                    sig_observe(sg[b], k, o)
                for b in h["players"]:
                    sg[b].hands += 1
    return np.array(rows, float)


COLS = dict(sz=15, szn=16, ds=0, reg=1, fold=2, hands=3, rr_n=4, rr_f=5, fi_r=6, fi_er=7, fi_l=8, fi_el=9, vr_r=10, vr_er=11, vr_f=12, vr_ef=13, mi=14)
SECOND = {"size": "size", "none": None, "limp": ("fi_l", "fi_el"), "3bet": ("vr_r", "vr_er"), "foldopen": ("vr_f", "vr_ef")}


def prior_vec(E, theta, form, second):
    m, b1, b2 = theta
    reg = E[:, COLS["reg"]].astype(int)
    f0 = F0V[reg]
    zo = np.log((E[:, COLS["fi_r"]] + m) / (E[:, COLS["fi_er"]] + m))
    z2 = 0.0
    if second == "size":
        z2 = (E[:, COLS["sz"]] + m * MU_SZ) / (E[:, COLS["szn"]] + m) - MU_SZ
    elif SECOND[second]:
        a, b = SECOND[second]
        z2 = np.log((E[:, COLS[a]] + m) / (E[:, COLS[b]] + m))
    if form == "logit":
        x = np.log(f0 / (1 - f0)) + b1 * zo + b2 * z2
        return 1 / (1 + np.exp(-x))
    return np.clip(1 - (1 - f0) * np.exp(-(b1 * zo + b2 * z2)), 0.01, 0.99)


def post_vec(E, prior):
    c = CV[E[:, COLS["reg"]].astype(int)]
    return (E[:, COLS["rr_f"]] + c * prior) / (E[:, COLS["rr_n"]] + c)


def ll_vec(E, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    y = E[:, COLS["fold"]]
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def gain(E, theta, form, second, wts=(1.0, 1.0, 1.0)):
    """sum over datasets of mean log-loss gain over plain shrinkage (nats per observation)."""
    base = ll_vec(E, post_vec(E, F0V[E[:, COLS["reg"]].astype(int)]))
    new = ll_vec(E, post_vec(E, prior_vec(E, theta, form, second)))
    g = []
    for d in range(3):
        sel = E[:, COLS["ds"]] == d
        g.append((base[sel].mean() - new[sel].mean()) * wts[d])
    return float(sum(g)), g


def fit_theta(E, form, second, wts=(1.0, 1.0, 1.0)):
    from scipy.optimize import minimize
    best = None
    for m0 in (0.5, 2.0, 8.0):
        for b0 in (0.3, 1.0):
            x0 = [math.log(m0), b0, 0.0 if second == "none" else -0.3]
            fun = lambda x: -gain(E, (math.exp(x[0]), x[1], x[2] if second != "none" else 0.0), form, second, wts)[0]
            r = minimize(fun, x0, method="Nelder-Mead", options={"xatol": 1e-3, "fatol": 1e-7, "maxiter": 600})
            if best is None or r.fun < best.fun:
                best = r
    th = (math.exp(best.x[0]), float(best.x[1]), float(best.x[2]) if second != "none" else 0.0)
    return th, -best.fun


def cmd_fit():
    C = load_cache()
    E = events(C, ["real_fit", "house_fit", "ref_fit"])
    print("FIT rr1 observations: real %d house %d ref %d" % tuple((E[:, 0] == d).sum() for d in range(3)))
    res = {}
    for form in ("logit", "power"):
        for second in ("none", "limp", "3bet", "foldopen"):
            th, g = fit_theta(E, form, second)
            tot, parts = gain(E, th, form, second)
            res["%s|%s" % (form, second)] = {"theta": th, "gain_sum": tot, "gain_by_ds(real,house,ref)": parts}
            print("%-6s second=%-9s theta m=%.2f b1=%+.2f b2=%+.2f  gain real %+.5f house %+.5f ref %+.5f  sum %+.5f" % (form, second, *th, *parts, tot), flush=True)
    # real-only fit (sensitivity), and equal-weight leave-one-dataset-out for the chosen form
    for form, second in (("logit", "none"), ("logit", "3bet")):
        th, g = fit_theta(E, form, second, (1.0, 0.0, 0.0))
        tot, parts = gain(E, th, form, second)
        res["realonly|%s|%s" % (form, second)] = {"theta": th, "gain_by_ds": parts}
        print("real-only %s %s theta m=%.2f b1=%+.2f b2=%+.2f gains real %+.5f house %+.5f ref %+.5f" % (form, second, *th, *parts))
    json.dump(res, open(os.path.join(RES, "sp_fit.json"), "w"), indent=1)




def real_gain(E, theta, form, second):
    sel = E[:, COLS["ds"]] == 0
    Er = E[sel]
    base = ll_vec(Er, post_vec(Er, F0V[Er[:, COLS["reg"]].astype(int)]))
    new = ll_vec(Er, post_vec(Er, prior_vec(Er, theta, form, second)))
    return float(base.mean() - new.mean())


def cmd_fit2():
    """Real-FIT-only fit, 5-fold CV by match (FIT data only), form/second-feature choice on CV gain."""
    C = load_cache()
    E = events(C, ["real_fit", "house_fit", "ref_fit"])
    R = E[E[:, 0] == 0]
    folds = np.arange(int(R[:, COLS["mi"]].max()) + 1) % 5
    rnd = np.random.RandomState(1); rnd.shuffle(folds)
    res = {}
    for form in ("logit", "power"):
        for second in ("none", "limp", "3bet", "foldopen"):
            cv = []; n = []
            for f in range(5):
                tr = R[folds[R[:, COLS["mi"]].astype(int)] != f]; te = R[folds[R[:, COLS["mi"]].astype(int)] == f]
                th, _ = fit_theta(tr, form, second, (1, 0, 0))
                cv.append(real_gain(te, th, form, second) * len(te)); n.append(len(te))
            th, g = fit_theta(E, form, second, (1.0, 0.0, 0.0))
            res["%s|%s" % (form, second)] = {"theta": th, "fit_gain": g, "cv_gain": sum(cv) / sum(n), "house_gain": gain(E, th, form, second)[1][1], "ref_gain": gain(E, th, form, second)[1][2]}
            print("%-6s second=%-9s theta m=%.2f b1=%+.2f b2=%+.2f | real FIT gain %+.5f  5-fold CV gain %+.5f | house %+.5f ref %+.5f" % (form, second, *th, g, res["%s|%s" % (form, second)]["cv_gain"], res["%s|%s" % (form, second)]["house_gain"], res["%s|%s" % (form, second)]["ref_gain"]), flush=True)
    th3, g3 = fit_theta(E, "power", "none")           # sensitivity: equal weights over real, house, reference FIT
    res["all3|power|none"] = {"theta": th3, "gain_sum": g3, "by_ds": gain(E, th3, "power", "none")[1]}
    print("sensitivity all-three-datasets fit (power, open only): m=%.2f b=%.2f gains real/house/ref %s" % (th3[0], th3[1], [round(x, 5) for x in res["all3|power|none"]["by_ds"]]))
    json.dump(res, open(os.path.join(RES, "sp_fit2.json"), "w"), indent=1)




def cmd_fit3():
    """Does open size help as a second signal (real FIT, 5-fold CV by match)?  FIT data only."""
    C = load_cache()
    E = events(C, ["real_fit", "house_fit", "ref_fit"])
    R = E[E[:, 0] == 0]
    folds = np.arange(int(R[:, COLS["mi"]].max()) + 1) % 5
    np.random.RandomState(1).shuffle(folds)
    res = {}
    for form in ("power", "logit"):
        for second in ("none", "size"):
            cv, n = [], []
            for f in range(5):
                tr = R[folds[R[:, COLS["mi"]].astype(int)] != f]; te = R[folds[R[:, COLS["mi"]].astype(int)] == f]
                th, _ = fit_theta(tr, form, second, (1, 0, 0))
                cv.append(real_gain(te, th, form, second) * len(te)); n.append(len(te))
            th, g = fit_theta(E, form, second, (1.0, 0.0, 0.0))
            gg = gain(E, th, form, second)[1]
            res["%s|%s" % (form, second)] = {"theta": th, "fit_gain": g, "cv_gain": sum(cv) / sum(n), "house_gain": gg[1], "ref_gain": gg[2]}
            print("%-6s second=%-5s theta m=%.2f b1=%+.2f b2=%+.2f | real FIT gain %+.5f  CV %+.5f | house %+.5f ref %+.5f" % (form, second, *th, g, sum(cv) / sum(n), gg[1], gg[2]), flush=True)
    json.dump(res, open(os.path.join(RES, "sp_fit3.json"), "w"), indent=1)


# ================================================================================================ 3. predictors and tests
BE = 0.52          # break-even fold rate of the probe (probe-reraise-ceiling.md); same value as kin_pool.learn
MODELS = ["SHR", "SPo", "SP"]


def load_theta():
    """Frozen from FIT only (sp_fit3.json): SPo = open width only (m, b); SP = open width + open size (m, b_open, b_size)."""
    d = json.load(open(os.path.join(RES, "sp_fit3.json")))
    return {"SPo": tuple(d["power|none"]["theta"][:2]), "SP": tuple(d["power|size"]["theta"])}


def prior_of(model, s, ri, th):
    f0 = float(F0V[ri])
    if model == "SHR":
        return f0
    t = th[model]
    m = t[0]
    x = t[1] * math.log((s.fi_r + m) / (s.fi_er + m))
    if model == "SP":
        x += t[2] * ((s.sz + m * MU_SZ) / (s.szn + m) - MU_SZ)
    return min(max(1.0 - (1.0 - f0) * math.exp(-x), 0.01), 0.99)


def pred(model, s, ri, th):
    c = float(CV[ri])
    return (s.rr_f[ri] + c * prior_of(model, s, ri, th)) / (s.rr_n[ri] + c)


def upd(sg, h):
    for b, k, o in h["obs"]:
        sig_observe(sg[b], k, o)
    for b in h["players"]:
        sg[b].hands += 1


def boot_idx(n, nb=2000, seed=11):
    return np.random.RandomState(seed).randint(0, n, (nb, n))


def ci_ratio(num, den, idx):
    pt = num.sum() / max(den.sum(), 1e-9)
    bs = num[idx].sum(1) / np.maximum(den[idx].sum(1), 1e-9)
    return float(pt), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def fmt3(t, scale=100.0):
    return "%+.2f [%+.2f, %+.2f]" % (t[0] * scale, t[1] * scale, t[2] * scale)


# ---- verification: SHR here equals the shipped OppModel B2 (single-type, dead off)
def cmd_verify():
    from s9.oppmodel import OppModel
    B2 = {"keys": SPEC["keys"], "nout": SPEC["nout"], "aux": SPEC["aux"], "pop": SPEC["pop"],
          "types": [{"name": "pop", "prior": 1.0, "alpha": {k: [m * SPEC["pop"][k]["c"] for m in SPEC["pop"][k]["mean"]] for k in SPEC["keys"]}}]}
    real = load_real(); fit, test = split_real(real)
    C = load_cache()
    maxd, n = 0.0, 0
    for mi in (0, 5, 17):
        raw = test[mi]; cm = C["real_test"][mi]
        assert raw["match_id"] == cm["mid"]
        md = OppModel(B2, dead=False); sg = defaultdict(Sig)
        for h, ch in zip(raw["hands"], cm["hands"]):
            md.set_table(h["players"])
            for b, k, o in ch["obs"]:
                if k.startswith("pf_own_vs_rr1"):
                    a = float(md.predict(b, k)[0]); c = pred("SHR", sg[b], REGI[k.split("|")[1]], None)
                    maxd = max(maxd, abs(a - c)); n += 1
            md.update_hand(h); upd(sg, ch)
    print("SHR vs OppModel B2: %d predictions, max abs difference %.2e" % (n, maxd))
    return maxd


# ---- (a) real TEST decision value of the re-raise decision
def cmd_test_a():
    C = load_cache(); th = load_theta()
    T = C["real_test"]; nm = len(T)
    num = {mod: np.zeros(nm) for mod in MODELS}; numl = {mod: np.zeros(nm) for mod in MODELS}
    den_all = np.zeros(nm); den_l = np.zeros(nm); cnt_all = np.zeros(nm); cnt_l = np.zeros(nm)
    rows = []
    for mi, m in enumerate(T):
        sg = defaultdict(Sig); ob = defaultdict(list)
        for o in m["opps"]:
            ob[o["hand"]].append(o)
        for hi, h in enumerate(m["hands"]):
            for b in h["players"]:
                den_all[mi] += 1; den_l[mi] += sg[b].hands < 50
            for o in ob.get(hi, []):
                s = sg[o["bot"]]; ri = REGI[o["key"].split("|")[1]]
                v = o["win"] if o["fold"] else -o["lose"]
                r = {"mi": mi, "seen": s.hands, "v": v, "be": o["be"], "fold": o["fold"]}
                for mod in MODELS:
                    p = pred(mod, s, ri, th); r[mod] = p; r["V" + mod] = v if p > o["be"] else 0.0
                rows.append(r)
            upd(sg, h)
    idx = boot_idx(nm)
    res = {"n_opps": len(rows), "hands": int(den_all.sum() / 5.0)}
    lt = np.array([r["seen"] < 50 for r in rows]); mi_ = np.array([r["mi"] for r in rows])
    print("TEST rr opportunities:", len(rows), " with opponent seen <50 hands:", int(lt.sum()), " (33 matches)")
    for mod in ("SPo", "SP"):
        d = np.array([r["V" + mod] - r["VSHR"] for r in rows])
        out = {}
        for lab, mask, den in (("all", np.ones(len(rows), bool), den_all), ("seen<50", lt, den_l)):
            num_m = np.bincount(mi_[mask], weights=d[mask], minlength=nm)
            c_m = np.bincount(mi_[mask], minlength=nm).astype(float)
            out[lab] = {"per100_seat_hands": ci_ratio(num_m, den, idx), "per_opportunity": ci_ratio(num_m, c_m, idx), "n": int(mask.sum()),
                        "per100_all_seat_hands": ci_ratio(num_m, den_all, idx)}
            print("%-3s minus SHR, %-8s n=%3d : per 100 seat-hands (stratum) %s bb | per 100 all seat-hands %s | per opportunity %s" % (
                mod, lab, mask.sum(), fmt3(out[lab]["per100_seat_hands"]), fmt3(out[lab]["per100_all_seat_hands"]), fmt3(out[lab]["per_opportunity"], 1.0)))
        res[mod] = out
    for mod in MODELS:
        vv = np.array([r["V" + mod] for r in rows])
        num_m = np.bincount(mi_, weights=vv, minlength=nm)
        res["abs_" + mod] = ci_ratio(num_m, den_all, idx)
        bl = np.mean([r[mod] > r["be"] for r in rows])
        print("%-4s absolute value %s bb per 100 seat-hands; bluff rate %.3f" % (mod, fmt3(res["abs_" + mod]), bl))
    # log-loss gain per observation by opponent hands seen
    rows2 = replay_events(C["real_test"], th)
    res["logloss"] = {}
    for lab, lo, hi in (("0-25", 0, 25), ("25-50", 25, 50), ("50-100", 50, 100), ("100+", 100, 10 ** 9), ("all", 0, 10 ** 9)):
        sel = [r for r in rows2 if lo <= r["seen"] < hi]
        mm = np.array([r["mi"] for r in sel])
        out = {}
        for mod in ("SPo", "SP"):
            d = np.array([ll1(r, "SHR") - ll1(r, mod) for r in sel])
            out[mod] = ci_ratio(np.bincount(mm, weights=d, minlength=nm), np.bincount(mm, minlength=nm).astype(float), idx)
        res["logloss"][lab] = {"n": len(sel), **out}
        print("log-loss gain over SHR, seen %-6s n=%4d SP %+.4f [%+.4f, %+.4f]  SPo %+.4f [%+.4f, %+.4f]" % (lab, len(sel), *out["SP"], *out["SPo"]))
    json.dump(res, open(os.path.join(RES, "sp_test_a.json"), "w"), indent=1, default=float)


def ll1(r, mod):
    p = min(max(r[mod], 1e-6), 1 - 1e-6)
    return -math.log(p if r["fold"] else 1 - p)


def replay_events(matches, th):
    rows = []
    for mi, m in enumerate(matches):
        sg = defaultdict(Sig)
        for h in m["hands"]:
            for b, k, o in h["obs"]:
                if k.startswith("pf_own_vs_rr1"):
                    s = sg[b]; ri = REGI[k.split("|")[1]]
                    r = {"mi": mi, "bot": b, "seen": s.hands, "fold": int(o == 0), "n_rr": s.rr_n[ri]}
                    for mod in MODELS:
                        r[mod] = pred(mod, s, ri, th)
                    rows.append(r)
            upd(sg, h)
    return rows


# ---- (b) learning by doing at the reference-bot table, (c) house one-type tables (closed loop)
def load_attempts(path):
    rows = list(csv.DictReader(open(path)))
    by = defaultdict(list)
    for r in rows:
        if r["opener_response"] in ("fold", "call", "raise", "all_in"):
            by[(r["scenario"], r["table"], r["match"])].append(r)
    for k in by:
        by[k].sort(key=lambda r: int(r["hand_num"]))
    return by, rows


def oc_of(resp):
    return 0 if resp == "fold" else (1 if resp == "call" else 2)


def learn_one2(arg):
    attempts, bench, true_fold, th = arg
    sg = defaultdict(Sig)
    hands = bench["hands"]; nh = 0; chips = 0.0
    openers = list(true_fold)
    done = {m: None for m in MODELS}
    first_ok = {m: {o: None for o in openers} for m in MODELS}
    p0 = {}

    def right(mod, o):
        return (pred(mod, sg[o], 2, th) > BE) == (true_fold[o] > BE)
    n_att = len(attempts)
    for k in range(n_att + 1):
        H = int(attempts[k]["hand_num"]) if k < n_att else len(hands)
        while nh < min(H, len(hands)):
            upd(sg, hands[nh]); nh += 1
        for mod in MODELS:
            if k == 0:
                p0[mod] = {o: pred(mod, sg[o], 2, th) for o in openers}
            for o in openers:
                if first_ok[mod][o] is None and right(mod, o):
                    first_ok[mod][o] = k
            if done[mod] is None and all(right(mod, o) for o in openers):
                done[mod] = (k, chips)
        if k == n_att:
            break
        a = attempts[k]
        sig_observe(sg[a["opener_id"]], "pf_own_vs_rr1|" + regime(int(a["players"])), oc_of(a["opener_response"]))
        chips += float(a["hero_net_chips"])
    return {m: {"attempts": done[m][0] if done[m] else None, "chips": done[m][1] if done[m] else None, "n_att": n_att, "total_chips": chips,
                "first_ok": first_ok[m], "p0": p0[m]} for m in MODELS}


def km_median(outs, name):
    t = np.array([o[name]["attempts"] if o[name]["attempts"] is not None else o[name]["n_att"] for o in outs], float)
    ev = np.array([o[name]["attempts"] is not None for o in outs])
    surv = 1.0
    for u in sorted(set(t[ev])):
        d = ((t == u) & ev).sum(); n_ = (t >= u).sum()
        surv *= 1 - d / n_
        if surv <= 0.5:
            return float(u)
    return None


def summ_learn(outs, name):
    att = np.array([o[name]["attempts"] if o[name]["attempts"] is not None else o[name]["n_att"] for o in outs], float)
    ch = np.array([o[name]["chips"] if o[name]["chips"] is not None else o[name]["total_chips"] for o in outs], float)
    idx = boot_idx(len(outs), 2000, 5)
    return {"n": len(outs), "censored": int(sum(o[name]["attempts"] is None for o in outs)), "mean_attempts": float(att.mean()),
            "ci_attempts": [float(np.percentile(att[idx].mean(1), 2.5)), float(np.percentile(att[idx].mean(1), 97.5))], "km_median": km_median(outs, name),
            "median_attempts": float(np.median(att)), "mean_bb": float(ch.mean() / 100), "ci_bb": [float(np.percentile(ch[idx].mean(1) / 100, 2.5)), float(np.percentile(ch[idx].mean(1) / 100, 97.5))]}


def cmd_learn():
    C = load_cache(); th = load_theta()
    byR, rowsR = load_attempts(os.path.join(PROBE, "attempts_R1.csv"))
    tr = defaultdict(list)
    for r in rowsR:
        if r["opener_response"] in ("fold", "call", "raise", "all_in"):
            tr[r["opener_id"]].append(r["opener_response"] == "fold")
    tf = {o: float(np.mean(v)) for o, v in tr.items()}
    bench = C["ref_test"]
    tasks = [(att, bench[i % len(bench)], tf, th) for i, (key, att) in enumerate(sorted(byR.items()))]
    outs = pmap(learn_one2, tasks)
    res = {"true_fold": tf, "n": len(outs)}
    print("reference table: %d matches, openers (true fold to our re-raise): %s" % (len(outs), {k: round(v, 2) for k, v in tf.items()}))
    for mod in MODELS:
        x = summ_learn(outs, mod); res[mod] = x
        fo = {o: float(np.mean([(r[mod]["first_ok"][o] if r[mod]["first_ok"][o] is not None else r[mod]["n_att"]) for r in outs])) for o in tf}
        p0 = {o: float(np.mean([r[mod]["p0"][o] for r in outs])) for o in tf}
        x["first_correct_by_opener"] = fo; x["prior_before_first_attempt"] = p0
        print("  %-4s attempts: KM median %s mean %.1f [%.1f, %.1f] censored %d | chips mean %.1f bb [%.1f, %.1f] | first-correct attempt by opener %s | prediction before first attempt %s" % (
            mod, x["km_median"], x["mean_attempts"], *x["ci_attempts"], x["censored"], x["mean_bb"], *x["ci_bb"], {k: round(v, 1) for k, v in fo.items()}, {k: round(v, 2) for k, v in p0.items()}))
    for mod in ("SPo", "SP"):
        a, b = res["SHR"], res[mod]
        res[mod]["ratio_vs_SHR"] = {"km_median": (b["km_median"] / a["km_median"]) if a["km_median"] and b["km_median"] else None, "mean_attempts": b["mean_attempts"] / a["mean_attempts"], "chips": b["mean_bb"] / a["mean_bb"]}
        print("  %s / SHR: KM median %s, mean attempts %.2f, mean chips %.2f   (bar: all <= 0.50)" % (mod, res[mod]["ratio_vs_SHR"]["km_median"], res[mod]["ratio_vs_SHR"]["mean_attempts"], res[mod]["ratio_vs_SHR"]["chips"]))
    idx = boot_idx(len(outs), 2000, 31)
    arr = lambda mod, key: np.array([(r[mod][key] if r[mod][key] is not None else (r[mod]["n_att"] if key == "attempts" else r[mod]["total_chips"])) for r in outs], float)
    for mod in ("SPo", "SP"):
        for key, lab in (("attempts", "mean attempts"), ("chips", "mean chips")):
            x, y = arr(mod, key), arr("SHR", key)
            bs = x[idx].mean(1) / y[idx].mean(1)
            res[mod]["ratio_ci_" + key] = [float(x.mean() / y.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
            print("  %s/SHR %s ratio %.2f [%.2f, %.2f] (paired bootstrap over %d matches)" % (mod, lab, *res[mod]["ratio_ci_" + key], len(outs)))
    json.dump(res, open(os.path.join(RES, "sp_learn.json"), "w"), indent=1, default=float)


def closed_one(arg):
    attempts, bench, th = arg
    st = {m: defaultdict(Sig) for m in MODELS}
    hands = bench["hands"]; nh = 0
    out = {m: {"take50": 0, "opp50": 0, "take150": 0, "opp150": 0, "chips": 0.0} for m in MODELS}
    for a in attempts:
        H = int(a["hand_num"])
        while nh < min(H, len(hands)):
            for sg in st.values():
                upd(sg, hands[nh])
            nh += 1
        ri = REGI[regime(int(a["players"]))]
        for mod in MODELS:
            s = st[mod][a["opener_id"]]
            take = pred(mod, s, ri, th) > BE
            if H < 50:
                out[mod]["opp50"] += 1; out[mod]["take50"] += take
            elif H < 150:
                out[mod]["opp150"] += 1; out[mod]["take150"] += take
            if take:
                sig_observe(s, "pf_own_vs_rr1|" + regime(int(a["players"])), oc_of(a["opener_response"]))
                out[mod]["chips"] += float(a["hero_net_chips"])
    return out


def cmd_house():
    C = load_cache(); th = load_theta()
    byP, rowsP = load_attempts(os.path.join(PROBE, "attempts_P1.csv"))
    one = {a: [m for m in C["kin_one"] if m["mid"].startswith("kone_" + a)] for a in ("neutral", "tight", "loose", "aggressive")}
    res = {}
    allouts = []
    for a in ("neutral", "tight", "loose", "aggressive"):
        sc = "develop_one_" + a
        keys = sorted(k for k in byP if k[0] == sc)[:40]
        outs = pmap(closed_one, [(byP[k], one[a][i % len(one[a])], th) for i, k in enumerate(keys)])
        allouts += outs
        res[a] = summarise_closed(outs)
    res["pooled"] = summarise_closed(allouts)
    for lab, x in res.items():
        print("%-10s opportunities hands 1-50: %d | share taken SHR %.3f SP %.3f SPo %.3f | SP/SHR %.3f [%.3f, %.3f] SPo/SHR %.3f [%.3f, %.3f] | hands 51-150 SP/SHR %.3f | chips bb SHR %.1f SP %.1f SPo %.1f" % (
            lab, x["opp50"], x["share50"]["SHR"], x["share50"]["SP"], x["share50"]["SPo"], *x["ratio50"]["SP"], *x["ratio50"]["SPo"], x["ratio150"]["SP"][0], x["bb"]["SHR"], x["bb"]["SP"], x["bb"]["SPo"]))
    json.dump(res, open(os.path.join(RES, "sp_house.json"), "w"), indent=1, default=float)


def summarise_closed(outs):
    n = len(outs); idx = boot_idx(n, 2000, 9)
    g = lambda mod, key: np.array([o[mod][key] for o in outs], float)
    res = {"n": n, "opp50": int(g("SHR", "opp50").sum()), "share50": {}, "ratio50": {}, "ratio150": {}, "bb": {}}
    for mod in MODELS:
        res["share50"][mod] = float(g(mod, "take50").sum() / g(mod, "opp50").sum())
        res["bb"][mod] = float(g(mod, "chips").sum() / 100 / n)
        for per, key in (("ratio50", "50"), ("ratio150", "150")):
            if mod == "SHR":
                continue
            num, den = g(mod, "take" + key), g("SHR", "take" + key)
            pt = num.sum() / den.sum(); bs = num[idx].sum(1) / np.maximum(den[idx].sum(1), 1)
            res[per][mod] = [float(pt), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
    return res


# ---- (d) mixed table: 3 develop house agents + 2 reference bots, closed loop from recorded responses
def find_opp(h, hero="hero_standin"):
    """Hero's first preflop action with exactly one raise and no calls before it -> opener id, else None."""
    n_r, calls, opener = 0, 0, None
    for a in h["actions"]:
        if a["street"] != 0:
            break
        if a["action"] == "check" and a["to_call"] > 0:
            continue
        if a["bot_id"] == hero:
            return opener if (n_r == 1 and calls == 0) else None
        isr = a["action"] == "raise" or (a["action"] == "all_in" and a["put_in"] > a["to_call"])
        if isr:
            n_r += 1
            if opener is None:
                opener = a["bot_id"]
        elif a["action"] == "call" and a["to_call"] > 0:
            calls += 1
    return None


def pools():
    out = {}
    for path, house in (("attempts_P1.csv", True), ("attempts_R1.csv", False)):
        for r in csv.DictReader(open(os.path.join(PROBE, path))):
            if r["opener_response"] in ("fold", "call", "raise", "all_in"):
                b = strip_id(r["opener_id"]) if house else r["opener_id"]
                out.setdefault(b, []).append((oc_of(r["opener_response"]), float(r["hero_net_chips"])))
    return out


def sim_mixed(arg):
    mi, m, th, P = arg
    hero = "hero_standin"
    MODS = MODELS + ["ALWAYS", "ORACLE"]
    st = {mod: defaultdict(Sig) for mod in MODELS}
    res = {mod: {"chips": 0.0, "att": 0, "opps": 0} for mod in MODS}
    truth = {b: float(np.mean([x[0] == 0 for x in rows])) for b, rows in P.items()}
    for hi, h in enumerate(m["hands"]):
        obs = [(b, k, o) for b, k, o in observe_hand(h) if k.startswith(KEEP)]
        opp = find_opp(h)
        if opp is not None and opp in P:
            rs = np.random.RandomState(mi * 100003 + hi)
            oc, net = P[opp][rs.randint(len(P[opp]))]
            ri = REGI[regime(len(h["players"]))]
            for mod in MODS:
                res[mod]["opps"] += 1
                if mod == "ALWAYS":
                    take = True
                elif mod == "ORACLE":
                    take = truth[opp] > BE
                else:
                    take = pred(mod, st[mod][opp], ri, th) > BE
                if take:
                    res[mod]["att"] += 1; res[mod]["chips"] += net
                    if mod in st:
                        sig_observe(st[mod][opp], "pf_own_vs_rr1|" + regime(len(h["players"])), oc)
            obs = [x for x in obs if not (x[0] == opp and x[1].startswith("pf_own_vs_rr1"))]
        hh = {"obs": obs, "players": h["players"]}
        for mod in MODELS:
            upd(st[mod], hh)
    res["hands"] = len(m["hands"])
    return res


def cmd_mixed():
    th = load_theta(); P = pools()
    ms = [json.loads(l) for l in open(os.path.join(RES, "sp_mixed.jsonl"))]
    ms.sort(key=lambda m: m["match_id"])
    assert all(sum(m["errors"].values()) == 0 for m in ms), "bot errors in generated tables"
    outs = pmap(sim_mixed, [(i, m, th, P) for i, m in enumerate(ms)])
    n = len(outs); idx = boot_idx(n, 2000, 21)
    hands = np.array([o["hands"] for o in outs], float)
    res = {"n_tables": n, "hands_per_table": 400}
    chips = {mod: np.array([o[mod]["chips"] for o in outs]) for mod in outs[0] if mod not in ("hands",)}
    for mod, v in chips.items():
        res[mod] = {"chips_per100": ci_ratio(v, hands, idx), "attempts_per100": ci_ratio(np.array([o[mod]["att"] for o in outs], float), hands, idx),
                    "opps_per100": float(sum(o[mod]["opps"] for o in outs) / hands.sum() * 100)}
        x = np.array(res[mod]["chips_per100"])
        print("%-7s chips per 100 hands %.0f [%.0f, %.0f]  (= %+.1f bb per 100 hands) ; attempts per 100 hands %.2f of %.2f opportunities" % (
            mod, *(x * 100), x[0], res[mod]["attempts_per100"][0] * 100, res[mod]["opps_per100"]))
    for mod in ("SPo", "SP"):
        d = chips[mod] - chips["SHR"]
        res["diff_" + mod] = ci_ratio(d, hands, idx)
        x = np.array(res["diff_" + mod])
        print("%s minus SHR: %+.0f [%+.0f, %+.0f] chips per 100 hands (= %+.2f [%+.2f, %+.2f] bb per 100 hands)" % (mod, *(x * 100), *x))
    json.dump(res, open(os.path.join(RES, "sp_mixed_result.json"), "w"), indent=1, default=float)


# ---- (e) calibration at 0/25/50/100 hands seen, and 4. separating signals
CHK = (0, 25, 50, 100)


def calib_rows(matches, th):
    """-> list of dict(h, bot, mi, pSHR, pSP, pSPo, n_fut, f_fut) per (bot-match, checkpoint) with >= 1 future rr1 event."""
    out = []
    for mi, m in enumerate(matches):
        sg = defaultdict(Sig); snap = {}; ev = defaultdict(list)
        for h in m["hands"]:
            for b in h["players"]:
                s = sg[b]
                if s.hands in CHK and (b, s.hands) not in snap:
                    snap[(b, s.hands)] = {mod: pred(mod, s, 2, th) for mod in MODELS}
            for b, k, o in h["obs"]:
                if k.startswith("pf_own_vs_rr1"):
                    ev[b].append((sg[b].hands, int(o == 0)))
            upd(sg, h)
        for (b, c), p in snap.items():
            fut = [f for hh, f in ev[b] if hh >= c]
            if fut:
                out.append({"h": c, "bot": b, "mi": mi, "n": len(fut), "f": sum(fut), **p})
    return out


def cmd_calib():
    C = load_cache(); th = load_theta()
    probe = {}
    for path, house in (("attempts_P1.csv", True), ("attempts_R1.csv", False)):
        for b, (f, c, r, n) in probe_fold(os.path.join(PROBE, path), house).items():
            probe[b] = f / n
    pops = {"real TEST": C["real_test"], "house (develop, held out of fit: kin tables)": C["kin_one"] + C["kin_mix"], "reference TEST": C["ref_test"]}
    res = {}
    for pn, ms in pops.items():
        rows = calib_rows(ms, th); res[pn] = {}
        print("\n==", pn, "(%d matches)" % len(ms))
        for c in CHK:
            R = [r for r in rows if r["h"] == c]
            if len(R) < 4:
                print("  hands seen %3d: too few (%d)" % (c, len(R))); continue
            n = np.array([r["n"] for r in R], float); f = np.array([r["f"] for r in R], float)
            out = {"bot_matches": len(R), "events": int(n.sum()), "realised": float(f.sum() / n.sum())}
            for mod in MODELS:
                p = np.array([r[mod] for r in R])
                out[mod] = {"mean_pred": float((p * n).sum() / n.sum()), "brier": float((f - p * n).dot(f - p * n) / n.sum()) if False else float(np.sum(f * (1 - p) ** 2 + (n - f) * p ** 2) / n.sum())}
            p = np.array([r["SP"] for r in R]); med = np.median(p)
            lo, hi = p <= med, p > med
            if hi.sum() and lo.sum():
                out["split"] = {"lo": [float((p[lo] * n[lo]).sum() / n[lo].sum()), float(f[lo].sum() / n[lo].sum()), int(n[lo].sum())],
                                "hi": [float((p[hi] * n[hi]).sum() / n[hi].sum()), float(f[hi].sum() / n[hi].sum()), int(n[hi].sum())]}
            if pn != "real TEST":
                pt = np.array([probe.get(strip_id(r["bot"]) if "nlhe6" in r["bot"] else r["bot"]) if (strip_id(r["bot"]) in probe or r["bot"] in probe) else np.nan for r in R], float)
                ok = ~np.isnan(pt)
                if ok.sum():
                    out["vs_probe_truth"] = {"n": int(ok.sum()), "truth_mean": float(pt[ok].mean()), **{mod: [float(np.mean([r[mod] for r, o in zip(R, ok) if o])), float(np.mean(np.abs(np.array([r[mod] for r, o in zip(R, ok) if o]) - pt[ok])))] for mod in MODELS}}
            res[pn][c] = out
            sp = out.get("split")
            print("  seen %3d: bot-matches %3d events %4d realised %.3f | pred SHR %.3f SPo %.3f SP %.3f | Brier SHR %.4f SPo %.4f SP %.4f | SP lower half pred %.2f real %.2f (n=%d), upper half pred %.2f real %.2f (n=%d)%s" % (
                c, out["bot_matches"], out["events"], out["realised"], out["SHR"]["mean_pred"], out["SPo"]["mean_pred"], out["SP"]["mean_pred"], out["SHR"]["brier"], out["SPo"]["brier"], out["SP"]["brier"],
                *(sp["lo"] if sp else (0, 0, 0)), *(sp["hi"] if sp else (0, 0, 0)),
                (" | vs probe truth %.2f (n=%d): mean pred SHR %.2f SP %.2f, MAE SHR %.2f SP %.2f" % (out["vs_probe_truth"]["truth_mean"], out["vs_probe_truth"]["n"], out["vs_probe_truth"]["SHR"][0], out["vs_probe_truth"]["SP"][0], out["vs_probe_truth"]["SHR"][1], out["vs_probe_truth"]["SP"][1])) if "vs_probe_truth" in out else ""))
    json.dump(res, open(os.path.join(RES, "sp_calib.json"), "w"), indent=1, default=float)


def auc(pos, neg):
    pos = np.array(pos, float); neg = np.array(neg, float)
    if not len(pos) or not len(neg):
        return None
    gt = (pos[:, None] > neg[None, :]).mean(); eq = (pos[:, None] == neg[None, :]).mean()
    return float(gt + 0.5 * eq)


def cmd_sep():
    C = load_cache()
    snaps = {"house": [], "ref": []}
    for grp, names in (("house", ["house_fit", "kin_one", "kin_mix"]), ("ref", ["ref_fit", "ref_test"])):
        for nm in names:
            for m in C[nm]:
                sg = defaultdict(Sig); taken = set()
                for h in m["hands"]:
                    for b in h["players"]:
                        s = sg[b]
                        if s.hands == 50 and b not in taken and not b.startswith(("filler", "hero")):
                            taken.add(b)
                            fn = max(sum(s.fi_n), 1)
                            snaps[grp].append({"bot": strip_id(b) if grp == "house" else b, "open": s.fi_r / fn, "limp": s.fi_l / fn, "3bet": s.vr_r / max(s.vr_n, 1), "fold_vs_open": s.vr_f / max(s.vr_n, 1),
                                               "open_size_bin": (s.sz / s.szn) if s.szn else np.nan, "n_open": s.szn, "fi_n": fn})
                    upd(sg, h)
    print("bot-matches at 50 hands: house %d, reference %d" % (len(snaps["house"]), len(snaps["ref"])))
    res = {}
    for sgn in ("open", "limp", "3bet", "fold_vs_open", "open_size_bin"):
        pos = [r[sgn] for r in snaps["ref"] if not np.isnan(r[sgn])]; neg = [r[sgn] for r in snaps["house"] if not np.isnan(r[sgn])]
        a = auc(pos, neg)
        res[sgn] = {"auc_ref_higher": a, "n_ref": len(pos), "n_house": len(neg), "ref_mean": float(np.mean(pos)) if pos else None, "house_mean": float(np.mean(neg)),
                    "ref_range": [float(np.min(pos)), float(np.max(pos))] if pos else None, "house_range": [float(np.min(neg)), float(np.max(neg))]}
        print("  %-14s AUC(ref > house) %.3f | ref n=%d mean %.2f range %s | house n=%d mean %.2f range %s" % (sgn, a, len(pos), np.mean(pos), [round(x, 2) for x in res[sgn]["ref_range"]], len(neg), np.mean(neg), [round(x, 2) for x in res[sgn]["house_range"]]))
    # per reference bot: which signal flags it (outside house min..max)
    by = defaultdict(list)
    for r in snaps["ref"]:
        by[r["bot"]].append(r)
    for b, rs in sorted(by.items()):
        print("  %-14s n=%d: open %.2f limp %.2f 3bet %.2f fold_vs_open %.2f open_size_bin %s" % (b, len(rs), *(np.mean([r[k] for r in rs]) for k in ("open", "limp", "3bet", "fold_vs_open")), np.nanmean([r["open_size_bin"] for r in rs]) if any(not np.isnan(r["open_size_bin"]) for r in rs) else "none"))
    # simple rule: open size bin >= 3 (> 3.25 bb) or limp >= 0.1 or open < 0.06 -> 'not a house-style folder'
    rule = lambda r: (not np.isnan(r["open_size_bin"]) and r["open_size_bin"] >= 3.0) or r["limp"] >= 0.1 or r["open"] < 0.06
    res["rule"] = {"text": "open_size_bin>=3 or limp>=0.10 or open<0.06", "ref_flagged": float(np.mean([rule(r) for r in snaps["ref"]])), "house_flagged": float(np.mean([rule(r) for r in snaps["house"]]))}
    print("  rule", res["rule"])
    json.dump(res, open(os.path.join(RES, "sp_sep.json"), "w"), indent=1, default=float)


CMDS = {"cache": build_cache, "describe": cmd_describe, "fit": cmd_fit, "fit2": cmd_fit2, "fit3": cmd_fit3, "verify": cmd_verify, "test_a": cmd_test_a,
        "calib": cmd_calib, "sep": cmd_sep, "learn": cmd_learn, "house": cmd_house, "mixed": cmd_mixed}
if __name__ == "__main__":
    CMDS[sys.argv[1]]()
