#!/usr/bin/env python3
"""Replay real TEST matches; log-loss of B0,B1,B2,M,MT per observation; bootstrap over matches.
Usage: evaluate.py [--kappa K] [--temper T]   (kappa/temper chosen on FIT only by select_dials.py)
Writes results/oppmodel/eval_real.json and prints the tables."""
import argparse, json, math, os, sys, time
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *   # noqa
from s9.oppmodel import OppModel
from s9.obs import observe_hand

BUCKETS = [(0, 10), (10, 25), (25, 50), (50, 100), (100, 200), (200, 10 ** 9)]
BNAME = ["0-10", "10-25", "25-50", "50-100", "100-200", ">200"]
FAMILIES = {
    "fold_late_open_from_blind": lambda b: b == "pf_vs_raise_bl_late",
    "fold_to_rerrase": lambda b: b == "pf_own_vs_rr1",
    "fold_to_flop_bet": lambda b: b.startswith("fb_flop_"),
}
FAMILIES["fold_to_rerrase"] = FAMILIES.pop("fold_to_rerrase")


def family_of(base):
    for f, fn in FAMILIES.items():
        if fn(base):
            return f
    if base.startswith("pf_first"): return "pf_first_in"
    if base.startswith("pf_"): return "pf_other_facing"
    if base.startswith(("cbet", "probe")): return "post_bet_or_check"
    if base.startswith(("fb_", "rrbet")): return "post_facing_other"
    if base.startswith("fbs_"): return "aux_stack_share"
    if base.startswith("sz_"): return "sizes"
    if base.startswith("crash"): return "crash"
    return "other"


def make_models(spec, kappa, temper):
    S = spec["keys"]
    def single(name, alpha):
        return {"keys": S, "nout": spec["nout"], "aux": spec["aux"],
                "types": [{"name": name, "prior": 1.0, "alpha": alpha}]}
    pop = spec["pop"]
    b0 = single("pop", {k: [m * 1e6 for m in pop[k]["mean"]] for k in S})
    b1 = single("flat", {k: [1.0] * spec["nout"][k] for k in S})
    b2 = single("pop_shrunk", {k: [m * pop[k]["c"] for m in pop[k]["mean"]] for k in S})
    return {"B0": OppModel(b0, dead=False), "B1": OppModel(b1, dead=False), "B2": OppModel(b2, dead=False),
            "M": OppModel(spec, kappa=0.0, temper=temper), "MT": OppModel(spec, kappa=kappa, temper=temper)}


def replay(matches, spec, kappa, temper, models_fn=make_models):
    """rows: dict of arrays. One row per (opponent action observation) with key in the model."""
    rows = defaultdict(list)
    kset = set(spec["keys"])
    for mi, m in enumerate(matches):
        models = models_fn(spec, kappa, temper)
        seen = defaultdict(int)
        for h in m["hands"]:
            for md in models.values():
                md.set_table(h["players"])
            for bot, key, o in observe_hand(h):
                if key not in kset:
                    continue
                rows["match"].append(mi); rows["bot"].append(bot); rows["key"].append(key); rows["o"].append(o)
                rows["seen"].append(seen[bot])
                for name, md in models.items():
                    p = md.predict(bot, key)
                    rows["lp_" + name].append(math.log(max(p[o], 1e-12)))
                    rows["pf_" + name].append(float(p[0]))
            for md in models.values():
                for bot, key, o in observe_hand(h):
                    md.observe(bot, key, o)
                md.end_hand(h["players"])
            for b in h["players"]:
                seen[b] += 1
    return {k: np.array(v) for k, v in rows.items()}


def bucket_of(seen):
    out = np.zeros(len(seen), int)
    for i, (lo, hi) in enumerate(BUCKETS):
        out[(seen >= lo) & (seen < hi)] = i
    return out


def boot_diff(rows, mask, a, b, nm, nboot=2000, seed=1):
    """mean(loss_a - loss_b) over rows[mask]; positive = b better. cluster bootstrap over matches."""
    la, lb = -rows["lp_" + a][mask], -rows["lp_" + b][mask]
    mt = rows["match"][mask]
    s = np.bincount(mt, weights=la - lb, minlength=nm)
    c = np.bincount(mt, minlength=nm).astype(float)
    if c.sum() == 0:
        return None
    rnd = np.random.RandomState(seed)
    idx = rnd.randint(0, nm, (nboot, nm))
    bs = s[idx].sum(1) / np.maximum(c[idx].sum(1), 1)
    return float(s.sum() / c.sum()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), int(c.sum())


def boot_loss(rows, mask, a, nm, nboot=2000, seed=1):
    la = -rows["lp_" + a][mask]
    mt = rows["match"][mask]
    s = np.bincount(mt, weights=la, minlength=nm)
    c = np.bincount(mt, minlength=nm).astype(float)
    if c.sum() == 0:
        return None
    rnd = np.random.RandomState(seed)
    idx = rnd.randint(0, nm, (nboot, nm))
    bs = s[idx].sum(1) / np.maximum(c[idx].sum(1), 1)
    return float(s.sum() / c.sum()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), int(c.sum())


def calibration(rows, mask, name, nb=10):
    p = rows["pf_" + name][mask]
    y = (rows["o"][mask] == 0).astype(float)
    out = []
    for i in range(nb):
        sel = (p >= i / nb) & (p < (i + 1) / nb if i < nb - 1 else p <= 1.0)
        if sel.sum():
            out.append((i / nb, (i + 1) / nb, float(p[sel].mean()), float(y[sel].mean()), int(sel.sum())))
    return out


def report(rows, nm, label):
    base = np.array([k.split("|")[0] for k in rows["key"]])
    fam = np.array([family_of(b) for b in base])
    bk = bucket_of(rows["seen"])
    res = {"label": label, "n_rows": int(len(base)), "tables": {}}
    names = ["B0", "B1", "B2", "M", "MT"]
    def pack(mask):
        return {n: boot_loss(rows, mask, n, nm) for n in names}
    res["by_family_le50"] = {f: {"loss": pack((fam == f) & (rows["seen"] <= 50)),
                                   "B2_minus_M": boot_diff(rows, (fam == f) & (rows["seen"] <= 50), "B2", "M", nm),
                                   "B2_minus_MT": boot_diff(rows, (fam == f) & (rows["seen"] <= 50), "B2", "MT", nm)}
                             for f in sorted(set(fam))}
    res["by_family_all"] = {f: pack(fam == f) for f in sorted(set(fam))}
    res["by_seen"] = {BNAME[i]: {"loss": pack(bk == i),
                                  "B2_minus_M": boot_diff(rows, bk == i, "B2", "M", nm),
                                  "B2_minus_MT": boot_diff(rows, bk == i, "B2", "MT", nm)} for i in range(len(BNAME))}
    res["bar"] = {}
    for f in FAMILIES:
        for lo, hi, nmk in ((0, 50, "<=50"), (0, 10, "0-10"), (10, 25, "10-25"), (25, 50, "25-50")):
            mk = (fam == f) & (rows["seen"] >= lo) & (rows["seen"] <= hi)
            res["bar"][f + "|" + nmk] = {"B2_minus_M": boot_diff(rows, mk, "B2", "M", nm),
                                         "B2_minus_MT": boot_diff(rows, mk, "B2", "MT", nm), "B0": boot_loss(rows, mk, "B0", nm),
                                         "B1": boot_loss(rows, mk, "B1", nm), "B2": boot_loss(rows, mk, "B2", nm),
                                         "M": boot_loss(rows, mk, "M", nm), "MT": boot_loss(rows, mk, "MT", nm)}
    res["calibration"] = {}
    for f in FAMILIES:
        for sub, mk in (("le50", (fam == f) & (rows["seen"] <= 50)), ("all", fam == f)):
            res["calibration"][f + "|" + sub] = {n: calibration(rows, mk, n) for n in ("B2", "M", "MT")}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kappa", type=float, default=1.0)
    ap.add_argument("--temper", type=float, default=1.0)
    ap.add_argument("--spec", default=os.path.join(S2, "s9data", "types_v0.json"))
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    real = load_real()
    fit, test = split_real(real)
    assert set(m["match_id"] for m in test) == set(spec["split"]["test"])
    fit_bots = {b for m in fit for h in m["hands"] for b in h["players"]}
    t = time.time()
    rows = replay(test, spec, a.kappa, a.temper)
    print("replayed %d TEST matches, %d observations, %.0fs" % (len(test), len(rows["o"]), time.time() - t))
    nm = len(test)
    res = {"all": report(rows, nm, "all TEST bots"), "kappa": a.kappa, "temper": a.temper}
    new = np.array([b not in fit_bots for b in rows["bot"]])
    res["never_in_fit_rows"] = int(new.sum())
    res["never_in_fit_bots"] = len(set(rows["bot"][new]))
    sub = {k: v[new] for k, v in rows.items()}
    res["unseen_bots"] = report(sub, nm, "bots never in FIT")
    json.dump(res, open(os.path.join(RES, "eval_real.json"), "w"), indent=1)
    for part in ("all", "unseen_bots"):
        print("\n==", res[part]["label"])
        for k, v in res[part]["bar"].items():
            if "<=50" in k or "|0-10" in k:
                d, dt = v["B2_minus_M"], v["B2_minus_MT"]
                f = lambda x: "n/a" if x is None else "%.4f" % x[0]
                print("%-38s n=%-6s B0 %s B1 %s B2 %s M %s MT %s | B2-M %s [%.4f,%.4f] | B2-MT %s [%.4f,%.4f]" % (
                    k, d[3] if d else 0, f(v["B0"]), f(v["B1"]), f(v["B2"]), f(v["M"]), f(v["MT"]),
                    f(d), d[1] if d else 0, d[2] if d else 0, f(dt), dt[1] if dt else 0, dt[2] if dt else 0))


if __name__ == "__main__":
    main()
