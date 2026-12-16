"""Score U, F, E, R, B on TEST big-pot call events.  Needs bpr_eq_fit/test.pkl, bpr_F.pkl, bpr_B.json, bpr_fit.json.
  .venv/bin/python tools/real_analysis/bpr_score.py   -> results/real_analysis/bpr_score.json + printed tables"""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpr_lib as L
from bpr_lib import *       # noqa
from bpr_eval import est_rows, load_eq, BOOT
import ghosteval as GE

EST = ["U", "F", "FO", "E", "R", "B"]
rng = np.random.default_rng(12345)


def boot(mids, num, den=None, B=BOOT):
    """cluster bootstrap over matches of sum(num)/sum(den) (den=None -> count)."""
    mids = np.asarray(mids); u, inv = np.unique(mids, return_inverse=True)
    n = np.bincount(inv, weights=np.asarray(num, float), minlength=len(u))
    d = np.bincount(inv, weights=np.asarray(den, float), minlength=len(u)) if den is not None else np.bincount(inv, minlength=len(u)).astype(float)
    est = n.sum() / d.sum()
    ix = rng.integers(0, len(u), size=(B, len(u)))
    r = n[ix].sum(1) / np.maximum(d[ix].sum(1), 1e-12)
    return est, float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))


def boot_pair(mids, a, b, B=BOOT, ratio_of=None):
    """CI of the mean of (a - b) per row, and of 1 - mean(a)/mean(b), clustered by match, same resamples."""
    mids = np.asarray(mids); u, inv = np.unique(mids, return_inverse=True)
    na = np.bincount(inv, weights=np.asarray(a, float), minlength=len(u)); nb = np.bincount(inv, weights=np.asarray(b, float), minlength=len(u))
    c = np.bincount(inv, minlength=len(u)).astype(float)
    ix = rng.integers(0, len(u), size=(B, len(u)))
    A, Bb, C = na[ix].sum(1), nb[ix].sum(1), c[ix].sum(1)
    diff = (A - Bb) / C
    cut = 1 - A / Bb
    return ((na.sum() - nb.sum()) / c.sum(), float(np.percentile(diff, 2.5)), float(np.percentile(diff, 97.5)),
            1 - na.sum() / nb.sum(), float(np.percentile(cut, 2.5)), float(np.percentile(cut, 97.5)))


def f3(t):
    return "%.3f [%.3f, %.3f]" % t


def main():
    fitj = json.load(open(os.path.join(OUT, "bpr_fit.json")))
    kE, kR = fitj["kE"], fitj["kR"]
    ms = load_split(); GE.install_ctx()
    fit = [m for m in ms if m["split"] == "fit"]
    test = [m for m in ms if m["split"] == "test"]
    fr = field_rates(fit)
    table = Table(build_obs(fit))
    ev = [e for e in build_events(ms) if e["split"] == "test" and e["big"]]
    eqd = load_eq("test")
    snaps = snapshots(test, {(e["mid"], e["hn"]) for e in ev})
    Fd = pickle.load(open(os.path.join(OUT, "bpr_F.pkl"), "rb"))
    Fd = {k: v for k, v in Fd.items() if k in eqd}
    rows = est_rows(ev, eqd, table, fr, snaps, kE, kR, Fd=Fd)
    # B join (ours, postflop, known cards)
    Bj = json.load(open(os.path.join(OUT, "bpr_B.json")))
    bmap = defaultdict(list)
    for d in Bj["decisions"]:
        if "B" in d:
            bmap[(d["mid"], d["hn"], d["bot"], d["pot"])].append(d)
    evk = {(e["mid"], e["hn"], e["t"]): e for e in ev}
    nB = 0
    for r in rows:
        if r["side"] != "f" or r["st"] == 0:
            continue
        e = evk[r["key"]]
        c = bmap.get((e["mid"], e["hn"], e["p"], e["pot_before"]))
        if c:
            r["B"] = c[0]["B"]; r["B_kind"] = c[0]["B_kind"]; r["B_nsims"] = c[0]["B_nsims"]; nB += 1
    fw = [r for r in rows if r["side"] == "f"]
    rv = [r for r in rows if r["side"] == "r"]
    R = {"kE": kE, "kR": kR, "n_fwd": len(fw), "n_fwd_hu": sum(r["nlive"] == 2 for r in fw), "n_rev": len(rv), "n_B": nB,
         "n_fwd_postflop": sum(r["st"] > 0 for r in fw), "matches": len({r["mid"] for r in fw})}
    print({k: v for k, v in R.items()})

    def table_mae(rs, title, ests=EST):
        mids = [r["mid"] for r in rs]
        out = {}
        for k in ests:
            ok = [r for r in rs if k in r and np.isfinite(r[k])]
            if not ok:
                continue
            out[k] = dict(n=len(ok), mae=boot([r["mid"] for r in ok], [abs(r[k] - r["true"]) for r in ok]),
                          me=boot([r["mid"] for r in ok], [r[k] - r["true"] for r in ok]))
        print("\n== MAE", title)
        for k, v in out.items():
            print("  %-3s n=%-4d MAE %s  ME %s" % (k, v["n"], f3(v["mae"]), f3(v["me"])))
        return out
    R["mae_fwd_all"] = table_mae(fw, "forward, all big TEST decisions")
    R["mae_fwd_hu"] = table_mae([r for r in fw if r["nlive"] == 2], "forward, heads-up")
    for st, nm in ((0, "preflop"), (1, "flop"), (2, "turn"), (3, "river")):
        R["mae_fwd_" + nm] = table_mae([r for r in fw if r["st"] == st], "forward " + nm)
    R["mae_rev_all"] = table_mae(rv, "reverse (O hand vs P's calling range)", ["U", "F", "FO", "E", "R"])
    bs = [r for r in fw if "B" in r]
    R["mae_fwd_Bsubset"] = table_mae(bs, "forward, subset where B exists (our bot as P, postflop)")
    # cuts vs U and vs B
    def cuts(rs, base):
        res = {}
        for k in ("F", "E", "R"):
            ok = [r for r in rs if np.isfinite(r.get(k, np.nan)) and np.isfinite(r.get(base, np.nan))]
            res[k] = boot_pair([r["mid"] for r in ok], [abs(r[k] - r["true"]) for r in ok], [abs(r[base] - r["true"]) for r in ok])
            print("  cut of %s vs %s: n=%d  diff %.3f [%.3f,%.3f]  cut %.3f [%.3f,%.3f]" % ((k, base, len(ok)) + res[k]))
        return res
    print("\n== cut vs U (all forward)"); R["cut_vs_U_all"] = cuts(fw, "U")
    print("== cut vs U (B subset)"); R["cut_vs_U_Bsub"] = cuts(bs, "U")
    print("== cut vs B (B subset)"); R["cut_vs_B"] = cuts(bs, "B")
    print("== paired MAE differences, all forward decisions")
    for a_, b_ in (("E", "F"), ("R", "E"), ("R", "F"), ("E", "FO")):
        d = boot_pair([r["mid"] for r in fw], [abs(r[a_] - r["true"]) for r in fw], [abs(r[b_] - r["true"]) for r in fw])
        R["paired_%s_minus_%s" % (a_, b_)] = d
        print("  MAE(%s)-MAE(%s): %.4f [%.4f, %.4f]   relative cut %.3f [%.3f, %.3f]" % ((a_, b_) + d))
    # all-in lines, and a row-level (unclustered) interval for the B comparison, since the B subset has only 10 matches
    R["mae_fwd_allin"] = table_mae([r for r in fw if r["allin"]], "forward, bettor all-in")
    R["mae_fwd_allin_preflop"] = table_mae([r for r in fw if r["allin"] and r["st"] == 0], "forward, preflop all-in")
    R["mae_fwd_allin_postflop"] = table_mae([r for r in fw if r["allin"] and r["st"] > 0], "forward, postflop all-in")
    R["mae_fwd_noallin"] = table_mae([r for r in fw if not r["allin"]], "forward, no all-in")
    rr = np.random.default_rng(7); dE = np.array([abs(r["E"] - r["true"]) for r in bs]); dR = np.array([abs(r["R"] - r["true"]) for r in bs]); dB = np.array([abs(r["B"] - r["true"]) for r in bs])
    for nm, x in (("E", dE), ("R", dR)):
        ix = rr.integers(0, len(bs), size=(BOOT, len(bs))); c = 1 - x[ix].mean(1) / dB[ix].mean(1)
        R["cut_vs_B_rowboot_" + nm] = (float(1 - x.mean() / dB.mean()), float(np.percentile(c, 2.5)), float(np.percentile(c, 97.5)))
        print("row-level bootstrap, cut of %s vs B (n=%d): %.3f [%.3f, %.3f]" % ((nm, len(bs)) + R["cut_vs_B_rowboot_" + nm]))
    # decision quality
    def gain(r, est):
        price = r["call"] / (r["pot"] + r["call"])
        v = r["true"] * (r["pot"] + r["call"]) - r["call"]
        return v if r[est] > price else 0.0
    def dq(rs, title, ests):
        print("\n== decision quality (chips per 100 decisions), heads-up forward:", title, "n=%d" % len(rs))
        out = {}
        mids = [r["mid"] for r in rs]
        base = [r["true"] * (r["pot"] + r["call"]) - r["call"] for r in rs]
        out["always_call(actual)"] = tuple(100 * x for x in boot(mids, base))
        orac = [max(b, 0.0) for b in base]
        out["oracle(true cards)"] = tuple(100 * x for x in boot(mids, orac))
        calls = {}
        for k in ests:
            g = [gain(r, k) for r in rs]
            out[k] = tuple(100 * x for x in boot(mids, g))
            dd = boot_pair(mids, g, base)
            calls[k] = float(np.mean([r[k] > r["call"] / (r["pot"] + r["call"]) for r in rs]))
            out[k + "_minus_always_call"] = tuple(100 * x for x in dd[:3])
        for k, v in out.items():
            print("  %-26s %8.0f [%8.0f, %8.0f]" % ((k,) + v), ("  call share %.2f" % calls[k]) if k in calls else "")
        out["call_share"] = calls
        return out
    hu = [r for r in fw if r["nlive"] == 2]
    R["dq_hu"] = dq(hu, "all", ["U", "F", "E", "R"])
    hub = [r for r in hu if "B" in r]
    R["dq_hu_Bsub"] = dq(hub, "B subset", ["U", "F", "E", "R", "B"])
    R["dq_hu_allin"] = dq([r for r in hu if r["allin"]], "facing an all-in", ["U", "F", "E", "R"])
    R["dq_hu_big_commit"] = dq([r for r in hu if r["call"] >= 0.25 * r["pot"] and r["call"] >= 1000], "big calls (call >= 1000 and >= 25% of pot)", ["U", "F", "E", "R"])
    # line coverage
    dep = np.array([r["Lf_depth"] for r in fw]); nn = np.array([r["Lf_n"] for r in fw])
    R["coverage_depth_counts"] = {int(d): int((dep == d).sum()) for d in sorted(set(dep))}
    print("\ncoverage (deepest populated depth) of forward lines:", R["coverage_depth_counts"], " median n at that cell", float(np.median(nn)))
    R["coverage_full_cell_ge10"] = float(np.mean([(r["Lf_depth"] == 0 and r["Lf_n"] >= 10) for r in fw]))
    R["coverage_full_cell_ge30"] = float(np.mean([(r["Lf_depth"] == 0 and r["Lf_n"] >= 30) for r in fw]))
    print("share of forward decisions whose full-line cell has >=10 / >=30 FIT observations: %.2f / %.2f" % (R["coverage_full_cell_ge10"], R["coverage_full_cell_ge30"]))
    json.dump(R, open(os.path.join(OUT, "bpr_score.json"), "w"), indent=1, default=lambda o: float(o) if hasattr(o, "item") else str(o))
    pickle.dump(rows, open(os.path.join(OUT, "bpr_rows_test.pkl"), "wb"))


if __name__ == "__main__":
    main()
