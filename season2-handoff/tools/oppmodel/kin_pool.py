#!/usr/bin/env python3
"""Kin pooling tests (offline). Subcommands:  fit | tests | learn | all     (<= 4 processes)

fit    pi0 on FIT data: real FIT matches, develop-house random tables (fit.jsonl), reference-bot tables (ref.jsonl, first 20
       matches). Criterion: sum over the three datasets of the mean log-loss gain of kin pooling over shrinkage (B2).
tests  (a) real TEST: kin minus shrinkage, decision value per 100 seat-hands (overall and hands 1-50)
       (b) homogeneous bench tables (kin_one + ref TEST half): steal and flop, hands 1-50 and 51-150
       (d) develop_mixed tables: no-harm + mean w for same / different archetype pairs after 25, 50, 100, 200 hands
       (e) calibration of w_ij at 50 and 200 hands
learn  (c) hero's re-raise attempts replayed from recorded responses, attempts and chips to the correct side of 0.52.
Shrinkage = the single-type population model (B2, fitted c) with dead-seat path off; kin = the same with kin_pi0.
Writes results/oppmodel/kin_*.json.
"""
import csv, json, math, multiprocessing as mp, os, sys, time
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *   # noqa
from s9.oppmodel import OppModel
from s9.obs import observe_hand, regime
import decision_value as dv

SPEC = json.load(open(os.path.join(S2, "s9data", "types_v0.json")))
B2 = {"keys": SPEC["keys"], "nout": SPEC["nout"], "aux": SPEC["aux"], "pop": SPEC["pop"],
      "types": [{"name": "pop", "prior": 1.0, "alpha": {k: [m * SPEC["pop"][k]["c"] for m in SPEC["pop"][k]["mean"]] for k in SPEC["keys"]}}]}
KSET = set(SPEC["keys"])
KT = float(os.environ.get("KIN_TEMPER", "1.0"))
PI0_GRID = [0.002, 0.01, 0.03, 0.1, 0.3, 0.5]
CHECK = (25, 50, 100, 200)
PROBE = os.path.join(S2, "results", "experiments", "probe_reraise")


def load_bench():
    return [json.loads(l) for l in open(os.path.join(RES, "kin_bench.jsonl"))]


def bench_kin_meta(m):
    return m["kin_meta"]


def base_id(b):
    return b.rsplit("_", 1)[0] if b.rsplit("_", 1)[-1].isdigit() else b


# ------------------------------------------------------------------------------------------- one-match replay
def replay_match(arg):
    """arg = (match dict, pi0 list, want_opps, want_loss). Returns dict with per-model opportunity predictions,
    log-loss sums, hand counts and w snapshots."""
    m, pis, want_opps, want_loss = arg
    models = {"SHR": OppModel(B2, dead=False)}
    for p in pis:
        models["K%g" % p] = OppModel(B2, dead=False, kin_pi0=p, kin_temper=KT)
    out = {"mid": m["match_id"], "n_hands": len(m["hands"]), "players": [len(h["players"]) for h in m["hands"]],
           "opps": [], "loss": {k: [0.0, 0] for k in models}, "snap": {}}
    for hi, h in enumerate(m["hands"]):
        for md in models.values():
            md.set_table(h["players"])
        obs = observe_hand(h)
        if want_opps:
            for o in dv.scan(h):
                if any(k not in KSET for k in o["keys"]):
                    continue
                r = {"hand": hi, "sit": o["sit"], "fold": o["fold"], "win": o["win"], "lose": o["lose"], "be": o["be"],
                     "bots": o["bots"]}
                for name, md in models.items():
                    p = 1.0
                    for b, k in zip(o["bots"], o["keys"]):
                        p *= float(md.predict(b, k)[0])
                    r[name] = p
                out["opps"].append(r)
        if want_loss:
            for b, k, oc in obs:
                if k in KSET and not k.startswith("fbs"):
                    for name, md in models.items():
                        out["loss"][name][0] -= math.log(max(float(md.predict(b, k)[oc]), 1e-12)); out["loss"][name][1] += 1
        for md in models.values():
            for b, k, oc in obs:
                md.observe(b, k, oc)
            md.end_hand(h["players"])
        if hi + 1 in CHECK:
            snap = {}
            for name, md in models.items():
                if name != "SHR":
                    pl = h["players"]
                    snap[name] = [(pl[a], pl[b], md.kin_weight(pl[a], pl[b])) for a in range(len(pl)) for b in range(a + 1, len(pl))]
            out["snap"][hi + 1] = snap
    return out


def pmap(fn, args, procs=4):
    with mp.Pool(procs) as p:
        return p.map(fn, args, chunksize=1)


# ------------------------------------------------------------------------------------------- data sets
def datasets():
    real = load_real()
    fit, test = split_real(real)
    ref = load_jsonl("ref")
    house = load_jsonl("fit")
    bench = load_bench()
    return {"real_fit": fit, "real_test": test, "house_fit": house, "ref_fit": ref[:20], "ref_test": ref[20:],
            "kin_one": [m for m in bench if m["match_id"].startswith("kone")], "kin_mix": [m for m in bench if m["match_id"].startswith("kmix")]}


# ------------------------------------------------------------------------------------------- fit
def cmd_fit():
    D = datasets()
    parts = {"real_fit": D["real_fit"], "house_fit": D["house_fit"][:40], "ref_fit": D["ref_fit"]}
    res = {}
    for name, ms in parts.items():
        t = time.time()
        outs = pmap(replay_match, [(m, PI0_GRID, False, True) for m in ms])
        agg = defaultdict(lambda: [0.0, 0])
        for o in outs:
            for k, (s, n) in o["loss"].items():
                agg[k][0] += s; agg[k][1] += n
        res[name] = {k: v[0] / v[1] for k, v in agg.items()}
        print(name, "%.0fs" % (time.time() - t), {k: round(v, 5) for k, v in res[name].items()}, flush=True)
    gain = {}
    for p in PI0_GRID:
        k = "K%g" % p
        gain[k] = {n: res[n]["SHR"] - res[n][k] for n in res}
        gain[k]["sum"] = sum(gain[k].values())
    best = max(gain, key=lambda k: gain[k]["sum"])
    print("gain (log-loss nats/obs, + = kin better):", json.dumps({k: {a: round(b, 5) for a, b in v.items()} for k, v in gain.items()}))
    print("fitted pi0 =", best)
    json.dump({"loss": res, "gain": gain, "pi0": float(best[1:])}, open(os.path.join(RES, "kin_fit.json"), "w"), indent=1)


# ------------------------------------------------------------------------------------------- tests a b d e
PER = [(0, 50), (50, 150)]


def summarise(outs, label, kin, sits=("steal", "rr", "flop"), periods=((0, 50), (50, 150), (0, 10 ** 9)), nboot=2000):
    """kin minus shrinkage, bb per 100 seat-hands, bootstrap over matches. -> dict[(sit_label, period)] = (mean, lo, hi, nopps)"""
    nm = len(outs)
    rnd = np.random.RandomState(3)
    idx = rnd.randint(0, nm, (nboot, nm))
    res = {}
    for sl, ss in [(s, (s,)) for s in sits] + [("all", sits), ("steal+flop", ("steal", "flop"))]:
        for lo, hi in periods:
            num = np.zeros(nm); den = np.zeros(nm); n = 0
            for mi, o in enumerate(outs):
                pl = np.array(o["players"])
                den[mi] = pl[lo:hi].sum()
                for r in o["opps"]:
                    if r["sit"] in ss and lo <= r["hand"] < hi:
                        v = r["win"] if r["fold"] else -r["lose"]
                        num[mi] += (v if r[kin] > r["be"] else 0.0) - (v if r["SHR"] > r["be"] else 0.0)
                        n += 1
            pt = num.sum() / max(den.sum(), 1) * 100
            bs = num[idx].sum(1) / np.maximum(den[idx].sum(1), 1) * 100
            res["%s|%d-%s" % (sl, lo + 1, "end" if hi > 1000 else hi)] = (float(pt), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), n)
    return res


def fmt(t):
    return "%+.2f [%+.2f, %+.2f] n=%d" % t


def calib(snaps, truth_fns, nb=10):
    """snaps: list of (a, b, w, meta) -> for each truth definition, per-bin (mean w, observed rate, n)."""
    out = {}
    for tn, fn in truth_fns.items():
        rows = [(w, fn(a, b, meta)) for a, b, w, meta in snaps]
        rows = [(w, t) for w, t in rows if t is not None]
        w = np.array([r[0] for r in rows]); t = np.array([r[1] for r in rows], float)
        bins = []
        for i in range(nb):
            sel = (w >= i / nb) & ((w < (i + 1) / nb) if i < nb - 1 else (w <= 1.0))
            if sel.sum():
                bins.append((i / nb, float(w[sel].mean()), float(t[sel].mean()), int(sel.sum())))
        out[tn] = {"n": len(rows), "base_rate": float(t.mean()) if len(t) else None, "bins": bins}
    return out


def cmd_tests(pi0):
    D = datasets()
    kin = "K%g" % pi0
    res = {"pi0": pi0}
    jobs = {k: D[k] for k in ("real_test", "kin_one", "ref_test", "kin_mix")}
    outs = {}
    for k, ms in jobs.items():
        t = time.time()
        outs[k] = pmap(replay_match, [(m, [pi0], True, False) for m in ms])
        print(k, len(ms), "matches %.0fs" % (time.time() - t), flush=True)
    S = {k: summarise(outs[k], k, kin) for k in outs}
    res["summary"] = {k: {a: list(b) for a, b in v.items()} for k, v in S.items()}
    for k in S:
        print("\n==", k, "kin minus shrinkage, bb per 100 seat-hands")
        for key in ("all|1-end", "all|1-50", "steal|1-50", "steal|51-150", "flop|1-50", "flop|51-150", "steal+flop|1-50", "steal+flop|51-150", "rr|1-50", "rr|51-150"):
            print("  %-18s %s" % (key, fmt(S[k][key])))
    # combined homogeneous
    homog = outs["kin_one"] + outs["ref_test"]
    Sh = summarise(homog, "homog", kin)
    res["summary"]["homog_all"] = {a: list(b) for a, b in Sh.items()}
    print("\n== homogeneous (kin_one + ref_test)")
    for key in ("steal|1-50", "steal|51-150", "flop|1-50", "flop|51-150", "steal+flop|1-50", "steal+flop|51-150"):
        print("  %-18s %s" % (key, fmt(Sh[key])))
    # (d) w sorting on mixed tables + (e) calibration
    meta_mix = {m["match_id"]: m["kin_meta"] for m in D["kin_mix"]}
    meta_one = {m["match_id"]: m["kin_meta"] for m in D["kin_one"]}
    sort = {}
    for c in CHECK:
        same, diff = [], []
        for o in outs["kin_mix"]:
            mm = meta_mix[o["mid"]]
            for a, b, w in o["snap"].get(c, {}).get(kin, []):
                (same if mm[a] == mm[b] else diff).append(w)
        sort[c] = {"same_arch": [float(np.mean(same)) if same else None, len(same)], "diff_arch": [float(np.mean(diff)) if diff else None, len(diff)]}
    res["w_sorting_mixed"] = sort
    print("\n(d) mean w, mixed develop tables:", json.dumps(sort))
    sortone = {}
    for c in CHECK:
        ws = [w for o in outs["kin_one"] for a, b, w in o["snap"].get(c, {}).get(kin, [])]
        sortone[c] = float(np.mean(ws)) if ws else None
    res["w_mean_one_type"] = sortone
    rt = {}
    for c in CHECK:
        ws = [w for o in outs["ref_test"] for a, b, w in o["snap"].get(c, {}).get(kin, [])]
        rt[c] = float(np.mean(ws)) if ws else None
    res["w_mean_ref_table"] = rt
    print("mean w one-type tables:", sortone, " reference table:", rt)
    cal = {}
    for c in (50, 200):
        snaps = []
        for src, meta in (("kin_mix", meta_mix), ("kin_one", meta_one)):
            for o in outs[src]:
                mm = meta[o["mid"]]
                for a, b, w in o["snap"].get(c, {}).get(kin, []):
                    snaps.append((a, b, w, ("bench", mm)))
        for o in outs["ref_test"]:
            for a, b, w in o["snap"].get(c, {}).get(kin, []):
                snaps.append((a, b, w, ("ref", None)))
        for o in outs["real_test"]:
            for a, b, w in o["snap"].get(c, {}).get(kin, []):
                snaps.append((a, b, w, ("real", None)))
        tf = {"same_archetype(bench only)": lambda a, b, m: (float(m[1][a] == m[1][b]) if m[0] == "bench" else None),
              "same_bot_id(all pairs)": lambda a, b, m: float(base_id(a) == base_id(b)),
              "same_bot_id(bench only)": lambda a, b, m: (float(base_id(a) == base_id(b)) if m[0] == "bench" else None)}
        cal[c] = calib(snaps, tf)
        for tn, v in cal[c].items():
            print("(e) hands=%d %-28s n=%d base=%.3f bins(w_lo, mean_w, observed, n): %s" % (c, tn, v["n"], v["base_rate"] or 0, [(round(b[1], 2), round(b[2], 2), b[3]) for b in v["bins"]]))
    res["calibration"] = cal
    # kinship of real test pairs: distribution
    for c in (50, 200):
        ws = [w for o in outs["real_test"] for a, b, w in o["snap"].get(c, {}).get(kin, [])]
        res["real_w_%d" % c] = {"n": len(ws), "mean": float(np.mean(ws)) if ws else None, "share_above_0.5": float(np.mean(np.array(ws) > 0.5)) if ws else None}
        print("real TEST pairs at %d hands: n=%d mean w %.3f share>0.5 %.3f" % (c, len(ws), np.mean(ws), np.mean(np.array(ws) > 0.5)))
    json.dump(res, open(os.path.join(RES, "kin_tests.json"), "w"), indent=1)


# ------------------------------------------------------------------------------------------- learning by doing (c)
def load_attempts(path):
    rows = list(csv.DictReader(open(path)))
    by = defaultdict(list)
    for r in rows:
        if r["opener_response"] in ("fold", "call", "raise", "all_in"):
            by[(r["scenario"], r["table"], r["match"])].append(r)
    for k in by:
        by[k].sort(key=lambda r: int(r["hand_num"]))
    return by, rows


def learn_one(arg):
    attempts, bench_match, pi0, true_fold, side_pred = arg
    mods = {"SHR": OppModel(B2, dead=False), "KIN": OppModel(B2, dead=False, kin_pi0=pi0, kin_temper=KT)}
    hands = bench_match["hands"]
    openers = list(true_fold)
    nh = 0
    res = {}
    done = {k: None for k in mods}
    chips = 0.0
    trace = {k: {} for k in mods}

    def ok(md):
        for o in openers:
            p = float(md.predict(o, "pf_own_vs_rr1|r6")[0])
            if (p > 0.52) != (true_fold[o] > 0.52):
                return False
        return True
    for k_att in range(len(attempts) + 1):
        H = int(attempts[k_att]["hand_num"]) if k_att < len(attempts) else len(hands)
        while nh < min(H, len(hands)):
            for md in mods.values():
                md.update_hand(hands[nh])
            nh += 1
        for name, md in mods.items():
            md.set_table(hands[min(nh, len(hands) - 1)]["players"])
            if done[name] is None and ok(md):
                done[name] = (k_att, chips)
            if k_att in (5, 10, 25):
                trace[name][k_att] = float(np.mean([abs(float(md.predict(o, "pf_own_vs_rr1|r6")[0]) - true_fold[o]) for o in openers]))
        if k_att == len(attempts):
            break
        a = attempts[k_att]
        oc = 0 if a["opener_response"] == "fold" else (1 if a["opener_response"] == "call" else 2)
        key = "pf_own_vs_rr1|" + regime(int(a["players"]))
        for md in mods.values():
            md.observe(a["opener_id"], key, oc)
        chips += float(a["hero_net_chips"])
    out = {}
    for name in mods:
        d = done[name]
        out[name] = {"attempts": d[0] if d else None, "chips": d[1] if d else None, "n_att": len(attempts), "total_chips": chips, "trace": trace[name]}
    return out


def cmd_learn(pi0):
    D = datasets()
    byP, rowsP = load_attempts(os.path.join(PROBE, "attempts_P1.csv"))
    byR, rowsR = load_attempts(os.path.join(PROBE, "attempts_R1.csv"))
    ref_bench = D["ref_test"]
    one_bench = {a: [m for m in D["kin_one"] if m["match_id"].startswith("kone_" + a)] for a in ("neutral", "tight", "loose", "aggressive")}
    res = {}
    # reference-bot table
    true_ref = defaultdict(list)
    for r in rowsR:
        if r["opener_response"] in ("fold", "call", "raise", "all_in"):
            true_ref[r["opener_id"]].append(r["opener_response"] == "fold")
    tf_ref = {o: float(np.mean(v)) for o, v in true_ref.items()}
    tasks = []
    for i, (key, att) in enumerate(sorted(byR.items())):
        tasks.append((att, ref_bench[i % len(ref_bench)], pi0, tf_ref, None))
    outs = pmap(learn_one, tasks)
    res["reference_table"] = {"true_fold": tf_ref, "n_matches": len(tasks), "outs": outs}
    # house one-type tables (P1)
    for a, tn in (("neutral", "0"), ("tight", "1"), ("loose", "2"), ("aggressive", "3")):
        sc = "develop_one_" + a
        tr = defaultdict(list)
        for r in rowsP:
            if r["scenario"] == sc and r["opener_response"] in ("fold", "call", "raise", "all_in"):
                tr[r["opener_id"]].append(r["opener_response"] == "fold")
        tfh = {o: float(np.mean(v)) for o, v in tr.items()}
        keys = sorted(k for k in byP if k[0] == sc)[:40]
        tasks = [(byP[k], one_bench[a][i % len(one_bench[a])], pi0, tfh, None) for i, k in enumerate(keys)]
        res["house_" + a] = {"true_fold": tfh, "n_matches": len(tasks), "outs": pmap(learn_one, tasks)}

    def summ(outs, name):
        att = [o[name]["attempts"] for o in outs]
        ch = [o[name]["chips"] for o in outs]
        cens = sum(a is None for a in att)
        att_f = np.array([a if a is not None else o[name]["n_att"] for a, o in zip(att, outs)], float)
        ch_f = np.array([c if c is not None else o[name]["total_chips"] for c, o in zip(ch, outs)], float)
        rnd = np.random.RandomState(5)
        idx = rnd.randint(0, len(outs), (2000, len(outs)))
        return {"mean_attempts": float(att_f.mean()), "ci_attempts": [float(np.percentile(att_f[idx].mean(1), 2.5)), float(np.percentile(att_f[idx].mean(1), 97.5))],
                "median_attempts": float(np.median(att_f)), "mean_chips": float(ch_f.mean()), "ci_chips": [float(np.percentile(ch_f[idx].mean(1), 2.5)), float(np.percentile(ch_f[idx].mean(1), 97.5))],
                "median_chips": float(np.median(ch_f)), "censored": int(cens), "n": len(outs),
                "abs_err_at": {k: float(np.mean([o[name]["trace"].get(k, np.nan) for o in outs])) for k in (5, 10, 25)}}
    def km_median(outs, name):
        t = np.array([o[name]["attempts"] if o[name]["attempts"] is not None else o[name]["n_att"] for o in outs], float)
        ev = np.array([o[name]["attempts"] is not None for o in outs])
        surv, S_ = 1.0, None
        for u in sorted(set(t[ev])):
            d = ((t == u) & ev).sum(); n_ = (t >= u).sum()
            surv *= 1 - d / n_
            if surv <= 0.5 and S_ is None:
                S_ = float(u)
        return S_

    def stopped_by(outs, name, N):
        sel = [o for o in outs if o[name]["n_att"] >= N]
        return (float(np.mean([o[name]["attempts"] is not None and o[name]["attempts"] <= N for o in sel])), len(sel)) if sel else (None, 0)
    final = {}
    for tbl in [k for k in res if k != "pi0"]:
        final[tbl] = {n: summ(res[tbl]["outs"], n) for n in ("SHR", "KIN")}
        a, b = final[tbl]["SHR"], final[tbl]["KIN"]
        for nm_, x in (("SHR", a), ("KIN", b)):
            x["km_median_attempts"] = km_median(res[tbl]["outs"], nm_)
            x["stopped_by"] = {N: stopped_by(res[tbl]["outs"], nm_, N) for N in (3, 5, 8, 12)}
        print("%-22s n=%d true_fold=%s" % (tbl, a["n"], {k: round(v, 2) for k, v in res[tbl]["true_fold"].items()}))
        for nme, x in (("shrinkage", a), ("kin", b)):
            print("   %-9s attempts mean %.1f [%.1f,%.1f] median %.1f | chips mean %.0f [%.0f,%.0f] (bb %.1f) | censored %d | |err| after 5/10/25 attempts %s" % (
                nme, x["mean_attempts"], *x["ci_attempts"], x["median_attempts"], x["mean_chips"], *x["ci_chips"], x["mean_chips"] / 100.0, x["censored"], {k: round(v, 3) for k, v in x["abs_err_at"].items()}))
            print("             Kaplan-Meier median attempts to stop: %s ; share stopped within N attempts (among matches with >= N): %s" % (x["km_median_attempts"], {N: (round(v[0], 2) if v[0] is not None else None, v[1]) for N, v in x["stopped_by"].items()}))
    json.dump({"pi0": pi0, "final": final}, open(os.path.join(RES, "kin_learn.json"), "w"), indent=1)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "fit":
        cmd_fit()
    else:
        pi0 = float(sys.argv[2]) if len(sys.argv) > 2 else json.load(open(os.path.join(RES, "kin_fit.json")))["pi0"]
        {"tests": cmd_tests, "learn": cmd_learn}[cmd](pi0)
