"""eq_cal=both, call side: fit the fold-decision table, check it, replay it, write it.

  nice -n 19 .venv/bin/python results/experiments/eqcal/callfit.py rel        reliability by band on held-out seeds (parity), with and without heads-up/multiway
  nice -n 19 .venv/bin/python results/experiments/eqcal/callfit.py replay [--multi]   calls added, share right, first-order value, fold rates (cross-fit)
  nice -n 19 .venv/bin/python results/experiments/eqcal/callfit.py write [--multi]    s9/eq_cal3_tables.py from every row

Rows: callside_rows.json.gz (callrows.py; ev6 develop records). Fit rows: hero folds facing a bet after the flop that are NOT stack-risk
(inv0 + owed <= 0.25 x hand-start stack: the call side acts only there). Target: true equity against every opponent still in.
Keys (the analyst's, results/experiments/callside/price.py): own-estimate band (<.1 .2 .3 .4 .5, >=.5, none), street, bet size band
(owed / pot before it: <=.5, .5-1, >1), bettor frequency band (<.21 .30 .40 .50, >=.50, fewer than 10 actions); optional heads-up/multiway.
Nested shrinkage K = 30: root -> own -> +street -> +size -> +bettor band [-> +multiway].
Rule: call when the table value >= price = owed / (pot after calling). Margin 0.
"""
import collections, gzip, json, random, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
S2 = HERE.parents[2]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "results/experiments/callside")); sys.path.insert(0, str(HERE))
import price as PR
import fo as FO

K = 30.0
QUARTER = 0.25
NOWN, NST, NSZ, NFB = 7, 3, 3, 6
VETO_TABLES = {"rival": "tables/eqc_noRival_v1.py", "ghost": "tables/eqc_noGhost_v1.py", "houseref": "tables/eqc_noHouseRef_v1.py"}


def load():
    d = json.load(gzip.open(HERE / "callside_rows.json.gz", "rt"))
    return d["matches"], d["rows"]


def risk(r):
    return r["inv0"] + r["owed"] > QUARTER * r["S0"]


def keys(r, multi):
    k = (PR.own_band(r["own"]), PR.STREETS.index(r["street"]), PR.sband(r["ratio"]), PR.fband(r["b_freq"], r["b_n"]))
    return k + ((1 if r["n_live"] > 1 else 0,) if multi else ())


class Tab:
    def __init__(self, rows, multi=False):
        self.multi = multi
        self.L = 6 if multi else 5
        self.lv = [collections.defaultdict(lambda: [0, 0.0]) for _ in range(self.L)]
        for r in rows:
            kk = keys(r, multi)
            for i in range(self.L):
                c = self.lv[i][kk[:i]]
                c[0] += 1
                c[1] += r["p"]

    def predk(self, kk):
        c = self.lv[0].get((), [0, 0.0])
        m = c[1] / c[0] if c[0] else 0.0
        for i in range(1, self.L):
            c = self.lv[i].get(kk[:i])
            if c and c[0]:
                m = (c[1] + K * m) / (c[0] + K)
        return m

    def pred(self, r):
        return self.predk(keys(r, self.multi))


def folds(rows):
    return [r for r in rows if r["hero"] and r["act"] == "fold" and "p" in r and r.get("price") is not None]


def crossfit(rows, multi, fit_filter=lambda r: not risk(r)):
    """{id(row): prediction from the table fitted on the other seed parity (all units pooled)}."""
    fr = folds(rows)
    out = {}
    for par in (0, 1):
        t = Tab([r for r in fr if r["seed"] % 2 == par and fit_filter(r)], multi)
        for r in fr:
            if r["seed"] % 2 != par:
                out[id(r)] = t.pred(r)
    return out


def reliability(rows, pred, sel, label):
    pts = [(pred[id(r)], r["p"]) for r in folds(rows) if sel(r)]
    band = lambda v: min(4, int(v * 5))
    out = {"label": label, "n": len(pts), "signed": round(sum(c - y for c, y in pts) / len(pts), 4),
           "mae": round(sum(abs(c - y) for c, y in pts) / len(pts), 4), "brier": round(sum((c - y) ** 2 for c, y in pts) / len(pts), 4), "bands": []}
    ok = abs(out["signed"]) <= 0.05
    for b in range(5):
        s = [(c, y) for c, y in pts if band(c) == b]
        if s:
            mc, my = sum(c for c, _ in s) / len(s), sum(y for _, y in s) / len(s)
            out["bands"].append([b, len(s), round(mc, 3), round(my, 3), round(mc - my, 3)])
            ok = ok and not (len(s) >= 50 and abs(mc - my) > 0.08)
    # the decisions the rule acts on: predicted >= price
    act = [(c, y) for (c, y), r in zip(pts, [r for r in folds(rows) if sel(r)]) if c >= r["price"]]
    if act:
        out["acted"] = [len(act), round(sum(c for c, _ in act) / len(act), 3), round(sum(y for _, y in act) / len(act), 3)]
    out["pass"] = ok
    return out


def boot(per, key, n=4000, seed=7):
    H = [m["hands"] for m in per]
    V = [m.get(key, 0.0) for m in per]
    pt = sum(V) / max(1, sum(H))
    rng = random.Random(seed)
    idx = range(len(per))
    bs = []
    for _ in range(n):
        s = [rng.choice(idx) for _ in idx]
        bs.append(sum(V[i] for i in s) / max(1, sum(H[i] for i in s)))
    bs.sort()
    return [round(pt, 3), round(bs[int(.025 * n)], 3), round(bs[int(.975 * n) - 1], 3)]


def replay(matches, rows, multi):
    pred = crossfit(rows, multi)
    res = {}
    for u in ("rival", "ghost", "houseref"):
        ms = [m for m in matches if m["unit"] == u]
        H = sum(m["hands"] for m in ms)
        fr = [r for r in folds(rows) if r["unit"] == u]
        acc = collections.defaultdict(lambda: collections.defaultdict(float))
        for r in fr:
            if pred[id(r)] < r["price"]:
                continue
            g = "risk" if risk(r) else "scoped"
            a = acc[r["mid"]]
            v = PR.value(r)                          # chips: p * (pot_eff + owed) - owed
            a[g + "_n"] += 100.0
            a[g + "_right"] += 100.0 * (r["p"] > r["price"])
            a[g + "_v"] += v
            ex = "exact" if (r["street"] == "river" or r["closed"]) else "bound"
            a[g + "_v_" + ex] += v
            a[g + "_v_" + r["street"]] += v
        per = [dict(acc.get(m["mid"], {}), hands=m["hands"]) for m in ms]
        out = {"matches": len(ms), "hero_hands": H}
        for g in ("scoped", "risk"):
            n = sum(p.get(g + "_n", 0) for p in per) / 100
            out[g] = {"calls_per100": boot(per, g + "_n")[0], "n": int(n),
                      "share_right": round(sum(p.get(g + "_right", 0) for p in per) / 100 / max(1, n), 3),
                      "value_bb100": boot(per, g + "_v"), "exact_bb100": boot(per, g + "_v_exact"), "bound_bb100": boot(per, g + "_v_bound"),
                      "by_street_bb100": {s: boot(per, g + "_v_" + s)[0] for s in ("flop", "turn", "river")}}
        # fold rates before (base + veto_calls vetoes) and after, four spots x size band
        T = FO.load(VETO_TABLES[u])
        hf = [r for r in rows if r["unit"] == u and r["hero"]]
        cells = collections.defaultdict(lambda: [0, 0, 0])     # n facing, folds before, calls added
        for r in hf:
            spot = ("flop_" + r["role"]) if r["street"] == "flop" else r["street"]
            veto = r["act"] == "call" and r.get("trig") and r.get("cell_face") is not None and T.EQC_FACE[r["cell_face"]] / 1000 < r["call_price"]
            fold_before = r["act"] == "fold" or veto
            added = r["act"] == "fold" and "p" in r and r.get("price") is not None and not risk(r) and pred.get(id(r), -1) >= r["price"]
            for sz in (PR.SIZE_NAMES[PR.sband(r["ratio"])], "all"):
                c = cells[spot + "|" + sz]
                c[0] += 1
                c[1] += fold_before
                c[2] += added
        out["fold_rates"] = {k: [v[0], round(v[1] / v[0], 3), round((v[1] - v[2]) / v[0], 3)] for k, v in sorted(cells.items())}
        res[u] = out
    return res


def write(rows, multi, path):
    t = Tab([r for r in folds(rows) if not risk(r)], multi)
    vals = []
    dims = (NOWN, NST, NSZ, NFB) + ((2,) if multi else ())
    import itertools
    for kk in itertools.product(*[range(d) for d in dims]):
        vals.append(int(round(1000 * t.predk(kk))))
    n = len([r for r in folds(rows) if not risk(r)])
    txt = ('"""eq_cal=both call-side table (generated by results/experiments/eqcal/callfit.py; do not edit). Mean true equity x 1000 at hero\n'
           'folds facing a bet after the flop that are not stack-risk, ev6 develop records (rival 421-516, ghost and house+reference 421-460).\n'
           'Index row-major over EQC3_DIMS = (own-estimate band, street, bet size band, bettor frequency band%s)."""\n' % (", heads-up/multiway" if multi else ""))
    txt += "EQC3_META = %r\n" % ({"rows": n, "k": K, "multi": multi, "own_edges": (0.1, 0.2, 0.3, 0.4, 0.5), "size_edges": (0.5, 1.0),
                                  "fb_edges": PR.FB_EDGES, "min_n": PR.MIN_N},)
    txt += "EQC3_DIMS = %r\nEQC3_TAB = (%s)\n" % (dims, ",".join(map(str, vals)))
    Path(path).write_text(txt)
    print("wrote", path, len(txt), "bytes, rows", n, "cells", len(vals))


def main():
    mode = sys.argv[1]
    multi = "--multi" in sys.argv
    matches, rows = load()
    if mode == "rel":
        for m in (False, True):
            pred = crossfit(rows, m)
            for u in ("all", "rival", "ghost", "houseref"):
                sel = (lambda r, u=u: not risk(r) and (u == "all" or r["unit"] == u))
                print(json.dumps(reliability(rows, pred, sel, "multi=%s %s scoped folds" % (m, u))))
    elif mode == "replay":
        res = replay(matches, rows, multi)
        json.dump(res, open(HERE / ("callside_replay%s.json" % ("_multi" if multi else "")), "w"), indent=1)
        for u, o in res.items():
            print(u, o["matches"], "matches", o["hero_hands"], "hands")
            for g in ("scoped", "risk"):
                print("  ", g, {k: v for k, v in o[g].items()})
            for k, v in o["fold_rates"].items():
                if k.endswith("|all") or u == "rival":
                    print("   fold", k, v)
    elif mode == "write":
        write(rows, multi, S2 / "s9" / "eq_cal3_tables.py")


if __name__ == "__main__":
    main()
