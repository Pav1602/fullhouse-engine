#!/usr/bin/env python3
"""Pay-to-learn study, exact evaluation (1 process). Reads results/experiments/learn_index/inputs.json (learn_data.py).
Policies: A shipped shrinkage rule, B greedy posterior mean under the fitted Beta, C exact finite-horizon DP, D Thompson, O oracle.
Exact: forward distribution over (tries t, folds f); decisions depend on (f, t, opportunities left, cell) only. Units: BB (chips/100).
Run from season2-handoff/:  .venv/bin/python tools/oppmodel/learn_eval.py [check|main|robust|sens|all]"""
import json, os, sys, time
import numpy as np
from scipy.special import betainc
S2 = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(S2, "results", "experiments", "learn_index")
INP = json.load(open(os.path.join(OUT, "inputs.json")))
HZ = (5, 10, 20, 40)


def cellarr(cells):
    return {k: np.array([c[k] for c in cells], float) for k in ("w", "G", "C", "Valt")}


def dp_tables(cells, a0, b0, H):
    """V[n][f][s] and lam[n][f][s]: try cell c iff pbar*(G+C) - C > lam[n][f][s]  (n = opportunities left, a = a0+f, b = b0+s)."""
    w, G, C = cells["w"], cells["G"], cells["C"]
    S = H + 2
    f = np.arange(S)[:, None]; s = np.arange(S)[None, :]
    a = a0 + f + 0 * s; b = b0 + s + 0 * f; pb = a / (a + b)
    V = [np.zeros((S, S))]; lam = [None]
    for n in range(1, H + 1):
        Vp = V[-1]
        nxt = np.zeros((S, S)); Enext = np.zeros((S, S))
        Enext[:-1, :-1] = pb[:-1, :-1] * Vp[1:, :-1] + (1 - pb[:-1, :-1]) * Vp[:-1, 1:]
        l = Vp - Enext                       # try iff pbar*G - (1-pbar)*C > l
        sc = pb[None] * G[:, None, None] - (1 - pb[None]) * C[:, None, None]   # cell, f, s
        gain = np.maximum(sc - l[None], 0.0)
        Vn = Vp + (w[:, None, None] * gain).sum(0)
        V.append(Vn); lam.append(l)
    return V, lam


def policy_try(kind, cells, N_true, believed, prior, m_c, tabs, p_dummy=None):
    """returns function(j) -> array [c, t, f] of try probability at opportunity j (0-based) for states t in 0..N, f in 0..N"""
    w, G, C = cells["w"], cells["G"], cells["C"]
    a0, b0 = prior
    t = np.arange(N_true + 1)[:, None]; f = np.arange(N_true + 1)[None, :]
    GC = (G + C)[:, None, None]
    if kind in ("A", "B"):
        if kind == "A":
            q = (f + m_c[0] * m_c[1]) / (t + m_c[1]) + 0 * t
        else:
            q = (a0 + f) / (a0 + b0 + t) + 0 * t
        sc = q[None] * GC - C[:, None, None]
        out = (sc > 0).astype(float)
        return lambda j: out
    if kind == "D":
        s = t - f
        sp = np.maximum(s, 0)
        aa = (a0 + f) + 0 * t; bb = b0 + sp
        out = np.zeros((len(G), N_true + 1, N_true + 1))
        for ci in range(len(G)):
            gc, c_ = GC[ci, 0, 0], C[ci]
            if abs(gc) < 1e-12:
                out[ci] = float(-c_ > 0); continue
            thr = c_ / gc
            if gc > 0:
                out[ci] = 1 - betainc(aa, bb, min(max(thr, 0.0), 1.0)) if 0 < thr < 1 else (1.0 if thr <= 0 else 0.0)
            else:
                out[ci] = betainc(aa, bb, min(max(thr, 0.0), 1.0)) if 0 < thr < 1 else (1.0 if thr >= 1 else 0.0)
        return lambda j: out
    if kind == "C":
        V, lam = tabs
        s = np.maximum(t - f, 0) + 0 * f
        ff = f + 0 * t
        a = a0 + ff; b = b0 + s; pb = a / (a + b)
        def fn(j):
            nl = max(believed - j, 1)
            l = lam[nl][ff, s]
            sc = pb[None] * G[:, None, None] - (1 - pb[None]) * C[:, None, None]
            return (sc > l[None]).astype(float)
        return fn
    raise ValueError(kind)


def evaluate(cells, p, N, kind, prior, m_c=(0.6444, 2.0), believed=None, tabs=None):
    """expected gain over base (BB) of N opportunities with true fold prob p; exact forward pass."""
    w, G, C = cells["w"], cells["G"], cells["C"]
    fn = policy_try(kind, cells, N, believed or N, prior, m_c, tabs)
    P = np.zeros((N + 1, N + 1)); P[0, 0] = 1.0
    gain = 0.0
    unit = (p * G - (1 - p) * C)           # per cell expected gain if tried
    for j in range(N):
        d = fn(j)                           # c, t, f
        tp = (w[:, None, None] * d)         # prob (cell and try)
        gain += float((P[None] * tp * unit[:, None, None]).sum())
        ptry = tp.sum(0)                    # t, f
        Pn = P * (1 - ptry)
        Pn[1:, 1:] += (P * ptry * p)[:-1, :-1]
        Pn[1:, :] += (P * ptry * (1 - p))[:-1, :]
        P = Pn
    return gain / 100.0


def oracle(cells, p, N):
    w, G, C = cells["w"], cells["G"], cells["C"]
    return N * float((w * np.maximum(p * G - (1 - p) * C, 0)).sum()) / 100.0


def base_net(cells, N):
    return N * float((cells["w"] * cells["Valt"]).sum()) / 100.0


def prior_of(name):
    b = INP["beta_fit" if name == "all" else "beta_fit_n>=%s" % name]
    return b["a"], b["b"]


def test_ps(nmin):
    return [r[2] / r[1] for r in INP["real_test"] if r[1] >= nmin]


def regret_table(cells, prior, ps, N, believed=None, tabs=None, kinds="ABCD", m_c=(0.6444, 2.0)):
    """mean over ps of oracle - policy (BB) per kind; also mean total"""
    out = {k: 0.0 for k in kinds}; orc = 0.0
    for p in ps:
        o = oracle(cells, p, N); orc += o
        for k in kinds:
            out[k] += o - evaluate(cells, p, N, k, prior, m_c, believed, tabs)
    return {k: v / len(ps) for k, v in out.items()}, orc / len(ps)


def main_tables(cells, prior, label, nmin=10, bel=1.0):
    Hmax = 2 * max(HZ)
    tabs = dp_tables(cells, prior[0], prior[1], Hmax)
    ps_sets = [("TEST bots n>=%d (%d bots)" % (nmin, len(test_ps(nmin))), test_ps(nmin)), ("p=0.83", [0.83]), ("p=0", [0.0]), ("p=0.3", [0.3]), ("p=0.5", [0.5])]
    rows = []
    for nm, ps in ps_sets:
        for N in HZ:
            reg, orc = regret_table(cells, prior, ps, N, tabs=tabs)
            rows.append({"scenario": nm, "N": N, "oracle_total": base_net(cells, N) + orc, "base_net": base_net(cells, N), **{"regret_" + k: v for k, v in reg.items()}})
    return rows, tabs


def fmt(rows):
    s = "%-28s %3s %8s %7s | %7s %7s %7s %7s | gapC/A  gapB/A\n" % ("scenario", "N", "oracle", "base", "regA", "regB", "regC", "regD")
    for r in rows:
        ga = (r["regret_A"] - r["regret_C"]) / r["regret_A"] if r["regret_A"] > 1e-9 else float("nan")
        gb = (r["regret_A"] - r["regret_B"]) / r["regret_A"] if r["regret_A"] > 1e-9 else float("nan")
        s += "%-28s %3d %8.2f %7.2f | %7.3f %7.3f %7.3f %7.3f | %6.1f%% %6.1f%%\n" % (r["scenario"], r["N"], r["oracle_total"], r["base_net"], r["regret_A"], r["regret_B"], r["regret_C"], r["regret_D"], 100 * ga, 100 * gb)
    return s


def cmd_check(cells, prior):
    """(1) recursion vs brute-force tree on 2 cells, horizon 4; (2) V(a0,b0,N) equals exact prior-averaged evaluation and a 200k-run simulation (seed 20260615)."""
    # (1) brute force: explicit recursive expectation over (cell, outcome) trees, independent of the vectorised code
    rng_cells = [(0.5, 300.0, 200.0), (0.5, 100.0, 500.0)]
    def brute(a, b, n):
        if n == 0: return 0.0
        pb = a / (a + b); tot = 0.0
        for w, G, C in rng_cells:
            stay = brute(a, b, n - 1)
            tr = pb * (G + brute(a + 1, b, n - 1)) + (1 - pb) * (-C + brute(a, b + 1, n - 1))
            tot += w * max(stay, tr)
        return tot
    cl = [{"w": w, "G": G, "C": C, "Valt": 0.0} for w, G, C in rng_cells]
    cs = cellarr(cl)
    V, _ = dp_tables(cs, 0.74, 0.62, 6)
    worst = max(abs(V[n][f_][s_] - brute(0.74 + f_, 0.62 + s_, n)) for n in range(1, 5) for f_ in range(0, 3) for s_ in range(0, 3))
    print("recursion vs brute-force tree (2 cells, n<=4, 9 starting states): max abs diff %.3e" % worst)
    # (2) exact prior-average vs V
    N = 20
    Vh, lam = dp_tables(cells, prior[0], prior[1], N)
    from scipy.integrate import quad
    from scipy.stats import beta as B
    tabs = (Vh, lam)
    ex = quad(lambda p: B.pdf(p, *prior) * evaluate(cells, p, N, "C", prior, tabs=tabs) * 100, 0, 1, limit=200)[0]
    print("N=20: V(a0,b0,20)=%.4f chips ; exact prior-integral of forward evaluation of C = %.4f" % (Vh[N][0][0], ex))
    # simulation: draw p ~ prior, play C with sampled cells, 200000 runs
    rng = np.random.default_rng(20260615)
    R = 200000
    w = cells["w"]; G = cells["G"]; C = cells["C"]
    p = rng.beta(prior[0], prior[1], R)
    f = np.zeros(R, int); s = np.zeros(R, int); tot = np.zeros(R)
    for j in range(N):
        c = rng.choice(len(w), R, p=w)
        a = prior[0] + f; b = prior[1] + s; pb = a / (a + b)
        l = lam[N - j][f, s]
        sc = pb * G[c] - (1 - pb) * C[c]
        tr = sc > l
        fold = rng.random(R) < p
        tot += np.where(tr, np.where(fold, G[c], -C[c]), 0.0)
        f += tr & fold; s += tr & ~fold
    se = tot.std() / np.sqrt(R)
    print("simulation 200000 runs seed 20260615: mean gain %.4f +- %.4f chips (V = %.4f)" % (tot.mean(), se, Vh[N][0][0]))
    return {"recursion_maxdiff": worst, "V": Vh[N][0][0], "exact_integral": ex, "sim_mean": tot.mean(), "sim_se": se}


def cmd_robust(cells, prior):
    """C with a wrong believed horizon (half / double the true one); prior wrong = true p all 0.83 or all 0 (also the p columns above)."""
    out = []
    tabs = dp_tables(cells, prior[0], prior[1], 2 * max(HZ))
    sets = [("TEST n>=10", test_ps(10)), ("p=0.83", [0.83]), ("p=0", [0.0])]
    txt = "%-12s %3s | %8s %8s | C(believes N/2) C(believes N) C(believes 2N) | regA regB\n" % ("scenario", "N", "oracle", "base")
    for nm, ps in sets:
        for N in (10, 20, 40):
            r = {}
            for lab, bel in (("half", max(N // 2, 1)), ("true", N), ("double", 2 * N)):
                reg, orc = regret_table(cells, prior, ps, N, believed=bel, tabs=tabs, kinds="C")
                r[lab] = reg["C"]
            ra, _ = regret_table(cells, prior, ps, N, kinds="AB")
            out.append({"scenario": nm, "N": N, **{"C_" + k: v for k, v in r.items()}, "regret_A": ra["A"], "regret_B": ra["B"]})
            txt += "%-12s %3d | %8s %8s | %14.3f %14.3f %14.3f | %.3f %.3f\n" % (nm, N, "", "", r["half"], r["true"], r["double"], ra["A"], ra["B"])
    return out, txt


def cmd_sens(prior_default):
    """sensitivity of the bar at N=10, 20: prior fitted on bots with >=5 / >=10 chances; evaluation on TEST bots with >=1/5/10 chances; reference-table cell mix."""
    txt = ""; out = []
    for cellname in ("cells_house", "cells_ref"):
        cells = cellarr(INP[cellname])
        for pn in ("all", "5", "10"):
            pr = prior_of(pn)
            tabs = dp_tables(cells, pr[0], pr[1], 40)
            for nmin in (10, 5, 1):
                ps = test_ps(nmin)
                for N in (10, 20):
                    reg, orc = regret_table(cells, pr, ps, N, tabs=tabs)
                    r0, _ = regret_table(cells, pr, [0.0], N, tabs=tabs)
                    gap = (reg["A"] - reg["C"]) / reg["A"]; gapb = (reg["A"] - reg["B"]) / reg["A"]
                    out.append({"mix": cellname, "prior": pn, "prior_ab": pr, "test_nmin": nmin, "bots": len(ps), "N": N, "regA": reg["A"], "regB": reg["B"], "regC": reg["C"], "regD": reg["D"], "gapC": gap, "gapB": gapb, "p0_A": r0["A"], "p0_C": r0["C"]})
                    txt += "%-11s prior n>=%-3s Beta(%.2f,%.2f) TEST n>=%-2d (%2d bots) N=%2d | regA %.3f B %.3f C %.3f D %.3f | gapC %6.1f%% gapB %6.1f%% | p0 A %.3f C %.3f\n" % (cellname, pn, pr[0], pr[1], nmin, len(ps), N, reg["A"], reg["B"], reg["C"], reg["D"], 100 * gap, 100 * gapb, r0["A"], r0["C"])
    return out, txt


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    cells = cellarr(INP["cells_house"]); prior = prior_of("all")
    print("prior Beta(%.4f, %.4f) mean %.3f" % (*prior, prior[0] / sum(prior)))
    res = {}
    t0 = time.time()
    if cmd in ("check", "all"):
        res["check"] = cmd_check(cells, prior)
    if cmd in ("main", "all"):
        rows, tabs = main_tables(cells, prior, "house mix")
        print(fmt(rows)); res["main"] = rows
        json.dump(rows, open(os.path.join(OUT, "main.json"), "w"), indent=1)
        open(os.path.join(OUT, "main.txt"), "w").write(fmt(rows))
    if cmd in ("robust", "all"):
        out, txt = cmd_robust(cells, prior); print(txt); res["robust"] = out
        json.dump(out, open(os.path.join(OUT, "robust.json"), "w"), indent=1)
    if cmd in ("sens", "all"):
        out, txt = cmd_sens(prior); print(txt); res["sens"] = out
        json.dump(out, open(os.path.join(OUT, "sens.json"), "w"), indent=1); open(os.path.join(OUT, "sens.txt"), "w").write(txt)
    print("%.1fs" % (time.time() - t0))
