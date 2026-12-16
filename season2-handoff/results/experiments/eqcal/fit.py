"""Fit, evaluate and write the eq_cal tables (s9/eq_cal.py).

  fit.py cv   [--k K]                         Q2: fit on ghost+house+ref, evaluate on rival, and the reverse (plus own-estimate comparison)
  fit.py write --train FAMS --out PATH [--k K]  write a table module (EQC_FACE, EQC_BET as tuples of milli-equity, one per cell of eq_cal.EQC_DIMS)
  fit.py cells --train FAMS --test FAMS         error by cell group at triggered decisions (which cells carry the error)

Rows: results/experiments/eqcal/rows/*.jsonl.gz (extract.py). Families: ghost, house, ref, rival.
FACE: rows where a bet was owed and the base called or raised; target = true equity against every opponent still in (p_live).
BET:  rows where the base bet or raised and at least one opponent called or raised it; target = true equity against those (p_called).
Shrinkage: a cell's value is (sum + K * parent) / (n + K), parents nested: class -> +street -> +band -> +multi-way -> +opp aggression
-> +re-raised pot (the full cell). The root is the pooled mean.
"""
import argparse, glob, gzip, json, math, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from s9 import eq_cal as E

HERE = Path(__file__).resolve().parent
DIMNAMES = ("street", "cls", "band", "agg", "multi", "rr")
LEVELS = (("cls",), ("street", "cls"), ("street", "cls", "band"), ("street", "cls", "band", "multi"),
          ("street", "cls", "band", "multi", "agg"), DIMNAMES)


MIN_COMMIT = 0.10      # v1: fit only on decisions that take the commitment past a tenth of the hand-start stack (or trigger the rule)


def big(rows, th=MIN_COMMIT):
    return [r for r in rows if r["inv"] + r["add"] > th * r["S0"] or r["trig"]]


def load(fams=None):
    rows = []
    for p in sorted(glob.glob(str(HERE / "rows" / "*.jsonl.gz"))):
        with gzip.open(p, "rt") as f:
            for line in f:
                r = json.loads(line)
                if r.get("nerr"):
                    continue
                if fams is None or r["fam"] in fams:
                    rows.append(r)
    return rows


def feats(r, table):
    band = r["band_face"] if table == "face" else r["band_bet"]
    return {"street": E.EQC_STREETS.index(r["street"]), "cls": r["cls"], "band": band, "agg": min(r["agg"], E.EQC_NAGG - 1),
            "multi": 1 if r["multi"] else 0, "rr": 1 if r["rr"] else 0}


def samples(rows, table):
    out = []
    for r in rows:
        if table == "face":
            if r["owed"] > 0 and r["p_live"] is not None and r["act"] in ("call", "raise"):
                out.append((feats(r, "face"), r["p_live"], r))
        else:
            if r["act"] in ("bet", "raise") and r.get("p_called") is not None:
                out.append((feats(r, "bet"), r["p_called"], r))
    return out


def fit(smp, k=10.0, weight=None):
    """-> function feats -> value, and the stats dict per level."""
    root_n = sum(1 for _ in smp)
    root = sum(y for _, y, _ in smp) / root_n if root_n else 0.5
    stats = []
    for lv in LEVELS:
        d = {}
        for f, y, _ in smp:
            key = tuple(f[x] for x in lv)
            s = d.setdefault(key, [0.0, 0])
            s[0] += y
            s[1] += 1
        stats.append(d)

    def value(f):
        v = root
        for lv, d in zip(LEVELS, stats):
            s = d.get(tuple(f[x] for x in lv))
            if s:
                v = (s[0] + k * v) / (s[1] + k)
        return v
    return value, stats, root


def full_table(value):
    out = []
    for st in range(E.EQC_DIMS[0]):
        for c in range(E.EQC_DIMS[1]):
            for b in range(E.EQC_DIMS[2]):
                for a in range(E.EQC_DIMS[3]):
                    for m in range(E.EQC_DIMS[4]):
                        for rr in range(E.EQC_DIMS[5]):
                            out.append(int(round(1000 * value({"street": st, "cls": c, "band": b, "agg": a, "multi": m, "rr": rr}))))
    assert len(out) == E.EQC_NCELL
    return tuple(out)


def evaluate(train, test, k=10.0, quiet=False, label=""):
    vf, _, _ = fit(samples(train, "face"), k)
    vb, _, _ = fit(samples(train, "bet"), k)
    res = {}
    for name, table, vfun, pick in (("calls", "face", vf, lambda r: r["act"] == "call"), ("raises_face", "face", vf, lambda r: r["act"] == "raise"),
                                    ("bets_raises", "bet", vb, lambda r: True)):
        smp = [(f, y, r) for f, y, r in samples(test, table) if r["trig"] and pick(r)]
        n = len(smp)
        if not n:
            continue
        err = [vfun(f) - y for f, y, r in smp]
        own = [(r["own"] - y) for f, y, r in smp if r.get("own") is not None]
        cal_own = [(vfun(f) - y) for f, y, r in smp if r.get("own") is not None]
        res[name] = {"n": n, "mae": sum(map(abs, err)) / n, "mse_signed": sum(err) / n, "mean_true": sum(y for _, y, _ in smp) / n,
                     "mean_cal": sum(vfun(f) for f, _, _ in smp) / n,
                     "n_own": len(own), "own_mae": (sum(map(abs, own)) / len(own)) if own else None, "own_signed": (sum(own) / len(own)) if own else None,
                     "cal_mae_same_rows": (sum(map(abs, cal_own)) / len(cal_own)) if cal_own else None}
    # pooled over calls + bets/raises (the two kinds the bar is about)
    allr = []
    for f, y, r in samples(test, "face"):
        if r["trig"] and r["act"] == "call":
            allr.append((vf(f) - y, r))
    for f, y, r in samples(test, "bet"):
        if r["trig"]:
            allr.append((vb(f) - y, r))
    if allr:
        own = [r for e, r in allr if r.get("own") is not None]
        res["pooled"] = {"n": len(allr), "mae": sum(abs(e) for e, _ in allr) / len(allr), "signed": sum(e for e, _ in allr) / len(allr)}
    # chip value of the veto on calls, first order (this street only): folding a call of c into pot P saves c - p*(P+c)
    saved = n_veto = 0
    for f, y, r in samples(test, "face"):
        if r["trig"] and r["act"] == "call":
            c = r["owed"]
            price = r["call_price"]
            if vf(f) < price:
                n_veto += 1
                saved += c - y * (r["pot"] - (r["owed"] - c) + c)
    res["veto_calls"] = {"n_veto": n_veto, "chips_saved_first_order": round(saved)}
    if not quiet:
        print(label, json.dumps(res, indent=1, default=lambda x: round(x, 4)))
    return res


def reliability(train, test, k=10.0, label=""):
    """Q2 (revised): triggered calls (FACE) and triggered bets/raises that were called (BET), sorted into five bands of calibrated
    equity (0-.2-.4-.6-.8-1); per band the mean calibrated value against the mean true equity, and the base's own estimate on the same
    bands of its own value. Pass: every band with >= 50 decisions within 0.08, overall signed error within 0.05."""
    vf, _, _ = fit(samples(train, "face"), k)
    vb, _, _ = fit(samples(train, "bet"), k)
    pts = []
    for f, y, r in samples(test, "face"):
        if r["trig"] and r["act"] == "call":
            pts.append((vf(f), y, r.get("own"), "face"))
    for f, y, r in samples(test, "bet"):
        if r["trig"]:
            pts.append((vb(f), y, r.get("own"), "bet"))
    band = lambda v: min(4, int(v * 5))
    out = {"label": label, "n": len(pts), "signed": sum(c - y for c, y, _, _ in pts) / max(1, len(pts)), "bands": [], "own_bands": []}
    ok = abs(out["signed"]) <= 0.05
    for b in range(5):
        sel = [(c, y) for c, y, _, _ in pts if band(c) == b]
        if sel:
            mc, my = sum(c for c, _ in sel) / len(sel), sum(y for _, y in sel) / len(sel)
            out["bands"].append([b, len(sel), round(mc, 3), round(my, 3), round(mc - my, 3)])
            if len(sel) >= 50 and abs(mc - my) > 0.08:
                ok = False
        so = [(o, y) for _, y, o, _ in pts if o is not None and band(o) == b]
        if so:
            mo, my = sum(o for o, _ in so) / len(so), sum(y for _, y in so) / len(so)
            out["own_bands"].append([b, len(so), round(mo, 3), round(my, 3), round(mo - my, 3)])
    own = [(o - y) for _, y, o, _ in pts if o is not None]
    out["own_signed"] = sum(own) / max(1, len(own))
    out["own_n"] = len(own)
    out["pass"] = ok
    print(json.dumps(out))
    return out


def write(train_fams, out, k=30.0):
    rows = big(load(train_fams))
    vf, _, _ = fit(samples(rows, "face"), k)
    vb, _, _ = fit(samples(rows, "bet"), k)
    face, bet = full_table(vf), full_table(vb)
    nf, nb = len(samples(rows, "face")), len(samples(rows, "bet"))
    txt = ('"""eq_cal tables (generated by results/experiments/eqcal/fit.py; do not edit). Families: %s; K = %g; rows: FACE %d, BET %d.\n'
           'Cells: eq_cal.EQC_DIMS = %r (street, class, band, opp aggression, multi-way, re-raised); values = mean true equity x 1000."""\n'
           'EQC_META = %r\n' % (",".join(sorted(train_fams)), k, nf, nb, E.EQC_DIMS, {"fams": sorted(train_fams), "k": k, "n_face": nf, "n_bet": nb, "min_commit": MIN_COMMIT}))
    txt += "EQC_FACE = (%s)\n" % ",".join(map(str, face))
    txt += "EQC_BET = (%s)\n" % ",".join(map(str, bet))
    Path(out).write_text(txt)
    print("wrote", out, len(txt), "bytes", "face rows", nf, "bet rows", nb)


def cells(train_fams, test_fams, k=10.0):
    tr, te = load(train_fams), load(test_fams)
    vf, _, _ = fit(samples(tr, "face"), k)
    vb, _, _ = fit(samples(tr, "bet"), k)
    for table, vfun in (("face", vf), ("bet", vb)):
        g = {}
        for f, y, r in samples(te, table):
            if not r["trig"] or (table == "face" and r["act"] != "call"):
                continue
            key = (r["street"], f["cls"], f["band"])
            s = g.setdefault(key, [0, 0.0, 0.0, 0.0])
            e = vfun(f) - y
            s[0] += 1; s[1] += e; s[2] += abs(e); s[3] += (r["own"] - y) if r.get("own") is not None else 0
        print("== %s: street, class, band: n, signed, |err| sum (top by |signed sum|)" % table)
        for key, s in sorted(g.items(), key=lambda kv: -abs(kv[1][1]))[:15]:
            print(key, s[0], round(s[1] / s[0], 3), round(s[2] / s[0], 3), "signed sum", round(s[1], 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode")
    ap.add_argument("--k", type=float, default=30.0)
    ap.add_argument("--train", default="ghost,house,ref")
    ap.add_argument("--test", default="rival")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.mode == "cv":
        A, B = ("ghost", "house", "ref"), ("rival",)
        evaluate(load(A), load(B), a.k, label="fit ghost+house+ref -> eval rival")
        evaluate(load(B), load(A), a.k, label="fit rival -> eval ghost+house+ref")
    elif a.mode == "rel":
        A, B = ("ghost", "house", "ref"), ("rival",)
        reliability(big(load(A)), load(B), a.k, label="fit ghost+house+ref -> rival")
        reliability(big(load(B)), load(A), a.k, label="fit rival -> ghost+house+ref")
    elif a.mode == "write":
        write(tuple(a.train.split(",")), a.out, a.k)
    elif a.mode == "cells":
        cells(tuple(a.train.split(",")), tuple(a.test.split(",")), a.k)


if __name__ == "__main__":
    main()
