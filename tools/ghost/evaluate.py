#!/usr/bin/env python3
"""TEST evaluation: sources U, C, O, L through the same range machinery.
  .venv/bin/python tools/ghost/evaluate.py test bench|real [--params bench|real]   -> results/ghost/rows_*.pkl, tables_*.json/md
  .venv/bin/python tools/ghost/evaluate.py speed                                    -> results/ghost/speed.json
Parameters come from results/ghost/fit_<which>.json (FIT data only)."""
import argparse, json, multiprocessing as mp, os, pickle, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ghosteval as E
from ghosteval import G, boot_ratio

SRCS = ("U", "C", "O", "L")
STREETS = ["preflop", "flop", "turn", "river"]
SEEN_B = [(0, 25), (25, 50), (50, 100), (100, 200), (200, 10 ** 9)]
RATIO_B = [(0, 0.4), (0.4, 0.8), (0.8, 1e9)]


def params_from(fitfile):
    f = json.load(open(os.path.join(E.RES, fitfile)))
    return G.Params(beta=f["beta"], tau=f["tau"], preflop=f["ordering"]), f


def to_rows(res, mids):
    snap = {k: [] for k in ("m", "street", "seen", "type") + tuple("lp_" + s for s in SRCS)}
    eq = {k: [] for k in ("m", "street", "ratio", "true", "seen", "type") + tuple("e_" + s for s in SRCS)}
    for mi, m in enumerate(mids):
        snaps, eqs = res[m]
        for st, seen, ty, d in snaps:
            snap["m"].append(mi); snap["street"].append(st); snap["seen"].append(seen); snap["type"].append(ty)
            for s in SRCS:
                snap["lp_" + s].append(d[s])
        for r in eqs:
            eq["m"].append(mi); eq["street"].append(r["street"]); eq["ratio"].append(r["ratio"]); eq["true"].append(r["true"])
            eq["seen"].append(r["seen"]); eq["type"].append(r["type"])
            for s in SRCS:
                eq["e_" + s].append(r[s])
    return ({k: np.array(v) for k, v in snap.items()}, {k: np.array(v) for k, v in eq.items()})


def per_match(m, nM, val, mask):
    num = np.bincount(m[mask], weights=val[mask], minlength=nM)
    den = np.bincount(m[mask], minlength=nM).astype(float)
    return num, den


def stat(m, nM, val, mask):
    num, den = per_match(m, nM, val, mask)
    e, lo, hi = boot_ratio(num, den)
    return {"mean": e, "lo": lo, "hi": hi, "n": int(den.sum())}


def fmt(s, d=3):
    return "%.*f [%.*f, %.*f] n=%d" % (d, s["mean"], d, s["lo"], d, s["hi"], s["n"])


def tables(snap, eq, nM):
    T = {}
    m = snap["m"]
    # (a) by street: lp of each source and gain over U
    T["a_street"] = {}
    for si, sn in enumerate(STREETS):
        mk = snap["street"] == si
        T["a_street"][sn] = {s: stat(m, nM, snap["lp_" + s], mk) for s in SRCS}
        T["a_street"][sn].update({"gain_" + s: stat(m, nM, snap["lp_" + s] - snap["lp_U"], mk) for s in ("C", "O", "L")})
        T["a_street"][sn]["L_minus_C"] = stat(m, nM, snap["lp_L"] - snap["lp_C"], mk)
        T["a_street"][sn]["O_minus_C"] = stat(m, nM, snap["lp_O"] - snap["lp_C"], mk)
    # by type (gain over U), postflop streets turn and river combined and all rows
    T["a_type"] = {}
    for ty in sorted(set(snap["type"])):
        for lab, mk0 in (("turn+river", snap["street"] >= 2), ("flop", snap["street"] == 1), ("preflop", snap["street"] == 0)):
            mk = mk0 & (snap["type"] == ty)
            if mk.sum() < 30:
                continue
            T["a_type"]["%s|%s" % (ty, lab)] = {"gain_" + s: stat(m, nM, snap["lp_" + s] - snap["lp_U"], mk) for s in ("C", "O", "L")}
    # by hands seen (turn+river rows; and flop)
    T["a_seen"] = {}
    for lo, hi in SEEN_B:
        mk = (snap["street"] >= 2) & (snap["seen"] >= lo) & (snap["seen"] < hi)
        if mk.sum() < 30:
            continue
        T["a_seen"]["%d-%d" % (lo, min(hi, 9999))] = {"gain_" + s: stat(m, nM, snap["lp_" + s] - snap["lp_U"], mk) for s in ("C", "O", "L")}
        T["a_seen"]["%d-%d" % (lo, min(hi, 9999))]["L_minus_C"] = stat(m, nM, snap["lp_L"] - snap["lp_C"], mk)
    T["a_seen50"] = {}
    for lab, mk0 in (("preflop", snap["street"] == 0), ("flop", snap["street"] == 1), ("turn", snap["street"] == 2),
                     ("river", snap["street"] == 3), ("turn+river", snap["street"] >= 2), ("all", snap["street"] >= 0)):
        mk = mk0 & (snap["seen"] >= 50)
        T["a_seen50"][lab] = {"L_minus_C": stat(m, nM, snap["lp_L"] - snap["lp_C"], mk),
                              "O_minus_C": stat(m, nM, snap["lp_O"] - snap["lp_C"], mk)}
    # (b) equity
    me = eq["m"]
    err = {s: eq["e_" + s] - eq["true"] for s in SRCS}
    T["b"] = {"n_events": int(len(me))}
    def grp(mask):
        d = {}
        for s in SRCS:
            d["ME_" + s] = stat(me, nM, err[s], mask)
            d["MAE_" + s] = stat(me, nM, np.abs(err[s]), mask)
        for s in ("C", "L", "O"):
            d["MAEcut_" + s] = None
        d["MAE_U_minus_O"] = stat(me, nM, np.abs(err["U"]) - np.abs(err["O"]), mask)
        d["MAE_C_minus_L"] = stat(me, nM, np.abs(err["C"]) - np.abs(err["L"]), mask)
        d["MAE_U_minus_C"] = stat(me, nM, np.abs(err["U"]) - np.abs(err["C"]), mask)
        return d
    allm = np.ones(len(me), bool)
    T["b"]["all"] = grp(allm)
    T["b"]["by_street"] = {STREETS[si]: grp(eq["street"] == si) for si in (1, 2, 3) if (eq["street"] == si).sum() > 20}
    T["b"]["by_ratio"] = {"%g-%g" % (lo, min(hi, 99)): grp((eq["ratio"] >= lo) & (eq["ratio"] < hi)) for lo, hi in RATIO_B}
    T["b"]["by_street_ratio"] = {"%s|%g-%g" % (STREETS[si], lo, min(hi, 99)): grp((eq["street"] == si) & (eq["ratio"] >= lo) & (eq["ratio"] < hi))
                                 for si in (1, 2, 3) for lo, hi in RATIO_B if ((eq["street"] == si) & (eq["ratio"] >= lo) & (eq["ratio"] < hi)).sum() > 20}
    T["b"]["by_type"] = {ty: grp(eq["type"] == ty) for ty in sorted(set(eq["type"])) if (eq["type"] == ty).sum() > 20}
    T["b"]["seen50"] = grp(eq["seen"] >= 50)
    T["b"]["by_seen"] = {"%d-%d" % (lo, min(hi, 9999)): grp((eq["seen"] >= lo) & (eq["seen"] < hi)) for lo, hi in SEEN_B if ((eq["seen"] >= lo) & (eq["seen"] < hi)).sum() > 20}
    # calibration: ten bins of model equity
    T["b"]["calibration"] = {}
    for s in SRCS:
        e = eq["e_" + s]
        rows = []
        for b in range(10):
            mk = (e >= b / 10) & (e < (b + 1) / 10 + (1e-9 if b == 9 else 0))
            if mk.sum():
                rows.append({"bin": "%.1f-%.1f" % (b / 10, (b + 1) / 10), "n": int(mk.sum()), "model": float(e[mk].mean()), "true": float(eq["true"][mk].mean())})
        T["b"]["calibration"][s] = rows
    return T


def md_tables(T, title):
    L = ["# %s" % title, "", "## (a) log-prob of the true hole cards after the player's last action on the street (nats; mean [95%% CI over matches])", ""]
    L.append("| street | n | U | C | O | L | gain C | gain O | gain L | L-C |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for sn, d in T["a_street"].items():
        L.append("| %s | %d | %s |" % (sn, d["U"]["n"], " | ".join("%.3f" % d[s]["mean"] for s in SRCS) + " | " + " | ".join(fmt(d["gain_" + s], 3).split(" n=")[0] for s in ("C", "O", "L")) + " | " + fmt(d["L_minus_C"], 3).split(" n=")[0]))
    L += ["", "gain by player type (turn+river rows unless marked)", "", "| type|rows | gain C | gain O | gain L |", "|---|---|---|---|"]
    for k, d in T["a_type"].items():
        L.append("| %s | %s | %s | %s |" % (k, *[fmt(d["gain_" + s], 3) for s in ("C", "O", "L")]))
    L += ["", "by hands of that player seen so far (turn+river rows)", "", "| seen | gain C | gain O | gain L | L-C |", "|---|---|---|---|---|"]
    for k, d in T["a_seen"].items():
        L.append("| %s | %s | %s | %s | %s |" % (k, *[fmt(d["gain_" + s], 3) for s in ("C", "O", "L")], fmt(d["L_minus_C"], 3)))
    L += ["", "opponents with >= 50 hands seen", "", "| rows | L-C | O-C |", "|---|---|---|"]
    for k, d in T["a_seen50"].items():
        L.append("| %s | %s | %s |" % (k, fmt(d["L_minus_C"], 4), fmt(d["O_minus_C"], 4)))
    b = T["b"]
    L += ["", "## (b) equity of the player facing a bet vs the model range of the bettor, minus equity vs the true hand (events: %d)" % b["n_events"], ""]
    def tab(name, g):
        L.append("| %s | n | ME U | ME C | ME L | ME O | MAE U | MAE C | MAE L | MAE O | U-O | C-L |" % name)
        L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for k, d in g.items():
            L.append("| %s | %d | %s | %s |" % (k, d["ME_U"]["n"], " | ".join("%.3f" % d["ME_" + s]["mean"] for s in ("U", "C", "L", "O")),
                     " | ".join("%.3f" % d["MAE_" + s]["mean"] for s in ("U", "C", "L", "O")) + " | " + fmt(d["MAE_U_minus_O"], 3).split(" n=")[0] + " | " + fmt(d["MAE_C_minus_L"], 3).split(" n=")[0]))
        L.append("")
    tab("all", {"all": b["all"]})
    tab("street", b["by_street"]); tab("bet/pot", b["by_ratio"]); tab("street|bet/pot", b["by_street_ratio"]); tab("type", b["by_type"])
    tab("bettor seen", b["by_seen"]); tab(">=50 seen", {">=50": b["seen50"]})
    L.append("calibration: mean model equity vs mean true equity per bin of model equity")
    L.append("")
    for s in SRCS:
        L.append("%s: " % s + "; ".join("%s n=%d model %.3f true %.3f" % (r["bin"], r["n"], r["model"], r["true"]) for r in b["calibration"][s]))
        L.append("")
    return "\n".join(L)


def cmd_test(a):
    E.install_ctx()
    which = a.which
    tapes = pickle.load(open(os.path.join(E.RES, "tapes_%s.pkl" % which), "rb"))
    E.TAPES[which] = tapes
    pf = a.params or which
    params, fit = params_from("fit_%s.json" % pf)
    print("params from", pf, "beta", params.beta, "tau", params.tau, "preflop", params.preflop, flush=True)
    mids = sorted(m for m, t in tapes.items() if t["split"] == "test")
    t0 = time.time()
    pool = mp.get_context("fork").Pool(4)
    res = E.run(pool, which, mids, SRCS, params, eq=True)
    snap, eq = to_rows(res, mids)
    tag = "%s_p%s" % (which, pf)
    pickle.dump({"snap": snap, "eq": eq, "mids": mids, "params": (params.beta, params.tau, params.preflop)}, open(os.path.join(E.RES, "rows_%s.pkl" % tag), "wb"))
    T = tables(snap, eq, len(mids))
    json.dump(T, open(os.path.join(E.RES, "tables_%s.json" % tag), "w"), indent=1)
    open(os.path.join(E.RES, "tables_%s.md" % tag), "w").write(md_tables(T, "%s TEST (params fitted on %s FIT: beta=%s tau=%s preflop=%s); %d matches, %d snapshot rows, %d equity events" % (which, pf, params.beta, params.tau, params.preflop, len(mids), len(snap["m"]), len(eq["m"]))))
    print("done %.0fs" % (time.time() - t0), len(snap["m"]), len(eq["m"]))


def cmd_md(a):
    d = pickle.load(open(os.path.join(E.RES, "rows_%s.pkl" % a.which), "rb"))
    T = tables(d["snap"], d["eq"], len(d["mids"]))
    json.dump(T, open(os.path.join(E.RES, "tables_%s.json" % a.which), "w"), indent=1)
    open(os.path.join(E.RES, "tables_%s.md" % a.which), "w").write(md_tables(T, "%s; params %s; %d matches" % (a.which, d["params"], len(d["mids"]))))


def cmd_speed(a):
    import random
    E.install_ctx()
    G.CTX_CACHE = {}
    p = G.Params(**json.load(open(os.path.join(E.RES, "fit_bench.json")))["params_used"]) if False else G.DEFAULT
    rnd = random.Random(5)
    out = {"load_avg": os.getloadavg(), "params": [str(p.beta), p.tau, p.samples]}
    def tm(f, n):
        ts = []
        for _ in range(n):
            t = time.perf_counter(); f(); ts.append((time.perf_counter() - t) * 1000)
        return {"mean_ms": float(np.mean(ts)), "max_ms": float(np.max(ts)), "n": n}
    # warm updates
    r = G.Range()
    r.update(2, (0.7, 0.2, 0.1), "fcr")
    out["update_preflop"] = tm(lambda: r.update(1, (0.5, 0.3, 0.2), "fcr"), 400)
    deals = []
    for _ in range(60):
        d = rnd.sample(range(52), 9)
        deals.append([G.CARDS[c] for c in d])
    cold = {1: [], 2: [], 3: []}
    warm = {1: [], 2: [], 3: []}
    eqt = {1: [], 2: [], 3: []}
    dec = {1: [], 2: [], 3: []}
    for d in deals:
        hero, board = d[:2], d[2:7]
        for st in (1, 2, 3):
            b = board[:st + 2]
            G._BOARD_CACHE.clear()
            r = G.Range(known=hero)
            t = time.perf_counter(); r.update(1, (0.5, 0.3, 0.2), "fcr", board=b, street=st); cold[st].append((time.perf_counter() - t) * 1000)
            t = time.perf_counter(); r.update(2, (0.5, 0.3, 0.2), "fcr", board=b, street=st); warm[st].append((time.perf_counter() - t) * 1000)
            t = time.perf_counter(); G.equity_vs_range(hero, b, r, samples=24); eqt[st].append((time.perf_counter() - t) * 1000)
            # a full decision: three opponents each updated once on this street (cold board once), equity vs each
            G._BOARD_CACHE.clear()
            t = time.perf_counter()
            rs = [G.Range(known=hero) for _ in range(3)]
            for rr in rs:
                rr.update(1, (0.5, 0.3, 0.2), "fcr", board=b, street=st)
                rr.update(2, (0.6, 0.3, 0.1), "fcr", board=b, street=st)
            for rr in rs:
                G.equity_vs_range(hero, b, rr, samples=24)
            dec[st].append((time.perf_counter() - t) * 1000)
    for nm, dct in (("update_cold_board", cold), ("update_warm_board", warm), ("equity_vs_range_samples24", eqt), ("decision_3opp_2updates_each", dec)):
        out[nm] = {STREETS[st]: {"mean_ms": float(np.mean(v)), "max_ms": float(np.max(v)), "n": len(v)} for st, v in dct.items()}
    json.dump(out, open(os.path.join(E.RES, "speed.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["test", "speed", "md"])
    ap.add_argument("which", nargs="?", default="bench")
    ap.add_argument("--params", default=None)
    a = ap.parse_args()
    {"test": cmd_test, "speed": cmd_speed, "md": cmd_md}[a.cmd](a)
