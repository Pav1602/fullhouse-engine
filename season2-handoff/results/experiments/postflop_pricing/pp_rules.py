"""Compute the changed decisions of each rule from dec/*.json.gz and write forced replies for the counterfactual passes.
Rules: A1 (equity vs the top share of hands equal to the bettor's shrunk bet frequency), A2 (calibration table, fit on the other seed half),
B (size by measured call rate, population curve fold = .33 + .32 x bet/pot), Bc (crude: pot on flop/turn, 1.5 pot on river).
Half = seed parity; everything fitted from the OTHER half (population rates, the table). Shrinkage weight C = 2 (s9/ev_tables.py C_PRIOR).
Output: forced/<RULE>_p<k>/<match_id>.json and forced/meta_<RULE>.jsonl (one row per changed decision, with its pass number k)."""
import glob, gzip, itertools, json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
import pp_lib as L

HERE = L.HERE
C = 2.0
K_TABLE = 5.0
F_EDGES = (0.15, 0.30, 0.50)
R_EDGES = (0.5, 0.75, 1.3)


def band(x, edges):
    for i, e in enumerate(edges):
        if x < e:
            return i
    return len(edges)


def load_all():
    D = []
    for f in sorted(glob.glob(str(HERE / "dec" / "*.json.gz"))):
        D.append(L.load(f))
    return D


def pops(D):
    P = {0: defaultdict(lambda: [0, 0]), 1: defaultdict(lambda: [0, 0])}
    for d in D:
        h = d["tag"]["seed"] % 2
        for k, v in d["pop"].items():
            P[h][k][0] += v[0]; P[h][k][1] += v[1]
    return P


def prate(P, half, key, default):
    v = P[1 - half].get(key)
    return (v[0] / v[1]) if v and v[1] > 0 else default


def curve(r):
    return min(0.85, 0.33 + 0.32 * r)


def price_of(r):
    owed = min(r["owed"], r["stack"])
    return owed / float(r["pot"] + owed)


def add_f(D, P):
    for d in D:
        h = d["tag"]["seed"] % 2
        for r in d["A"]:
            m = prate(P, h, "bet|%s|%s" % (r["role"], L.cls_of(r["street"])), 0.3)
            x, n = r["cnt"]
            r["f"] = (x + m * C) / (n + C)
            r["half"] = h
            r["cell"] = (r["street"], band(r["f"], F_EDGES), band(r["r"], R_EDGES), min(9, int(r["pct"] * 10)))


class Table:
    def __init__(self, rows):
        self.s = defaultdict(lambda: [0.0, 0])
        for r in rows:
            c = r["cell"]
            for key in self.keys(c):
                v = self.s[key]; v[0] += r["teq"]; v[1] += 1
        tot = self.s[("root",)]
        self.root = tot[0] / tot[1]

    @staticmethod
    def keys(c):
        st, fb, sb, pd = c
        return [(st, fb, sb, pd), (st, fb, pd), (st, pd), (pd,), ("root",)]

    def est(self, c):
        p = self.root
        for key in reversed(self.keys(c)[:-1]):
            v = self.s.get(key)
            n = v[1] if v else 0
            p = ((v[0] if v else 0.0) + K_TABLE * p) / (n + K_TABLE)
        return p


def rule_A(D):
    rows = [(d, r) for d in D for r in d["A"] if r["teq"] is not None]
    tabs = {h: Table([r for d, r in rows if r["half"] == h]) for h in (0, 1)}   # fitted on half h, priced on 1-h
    out = {"A1": [], "A2": []}
    for d, r in rows:
        if r["act"] not in ("fold", "call"):
            continue
        pr = price_of(r)
        e1 = L.interp(r["eqg"], r["f"])
        e2 = tabs[1 - r["half"]].est(r["cell"])
        for name, e in (("A1", e1), ("A2", e2)):
            new = "call" if e > pr else "fold"
            if new != r["act"]:
                out[name].append({**meta(r), "new": new, "reply": {"action": new}, "est": e, "price": pr, "f": r["f"], "teq": r["teq"],
                                  "sgrp": ["lt50", "50_75", "ge75"][min(2, band(r["r"], R_EDGES[:2]))]})
    return out


def meta(r):
    return {k: r[k] for k in ("match", "family", "table", "seed", "hand", "idx", "street", "npot", "act", "pot", "owed")} | {"r": r.get("r")}


def sizes(r):
    cb, bet0, pot, stack, minr = r["cb"], r["bet0"], r["pot"], r["stack"], r["minr"]
    call_amt = cb - bet0
    pac = pot + call_amt
    c = {"base": r["amt"], "pot": cb + pac, "p15": int(round(cb + 1.5 * pac)), "allin": bet0 + stack}
    for k in ("pot", "p15"):
        c[k] = max(c[k], minr)
    for k in c:
        if c[k] >= bet0 + stack:
            c[k] = bet0 + stack
    return c


def ev_size(r, to):
    bet0, stack, pot = r["bet0"], r["stack"], r["pot"]
    x = min(to - bet0, stack)
    q, y, a, e = [], [], [], []
    for o in r["opps"]:
        owed = to - o["bet"]
        pre = max(1.0, pot + x - owed)
        rr = owed / pre
        b = L.bin_of(rr)
        fx, fn = o["fold"][b]
        fold = (fx + curve(rr) * C) / (fn + C)
        qj = min(0.99, max(0.01, 1 - fold))
        q.append(qj)
        yj = min(owed, o["stack"])
        y.append(yj); a.append(min(x, yj + o["bet"] - bet0)); e.append(L.interp(r["eqg"], qj))
    n = len(q)
    if n == 0:
        return 0.0
    ev = 0.0
    for S in itertools.product((0, 1), repeat=n):
        p = 1.0
        for j in range(n):
            p *= q[j] if S[j] else 1 - q[j]
        if not any(S):
            ev += p * pot
            continue
        inv = max(a[j] for j in range(n) if S[j])
        potS = pot + inv + sum(y[j] for j in range(n) if S[j])
        eS = 1.0
        for j in range(n):
            if S[j]:
                eS *= e[j]
        ev += p * (eS * potS - inv)
    return ev


def rule_B(D):
    out = {"B": [], "Bc": []}
    for d in D:
        for r in d["B"]:
            if r["excl_other_worker"] or r["act"] != "raise" or not r["opps"]:
                continue
            c = sizes(r)
            base = c["base"]
            # measured
            evs = {k: ev_size(r, v) for k, v in c.items()}
            best = max(evs, key=lambda k: (evs[k], k == "base"))
            to = c[best]
            if best != "base" and to != base:
                out["B"].append({**meta(r), "new": best, "to": to, "base_to": base, "reply": rep(r, to), "ev_best": evs[best], "ev_base": evs["base"], "cat": r["cat"], "is_bet": r["is_bet"]})
            tgt = c["p15"] if r["street"] == "river" else c["pot"]
            to2 = max(base, tgt)
            if to2 > base:
                out["Bc"].append({**meta(r), "new": "crude", "to": to2, "base_to": base, "reply": rep(r, to2), "cat": r["cat"], "is_bet": r["is_bet"]})
    return out


def rep(r, to):
    if to >= r["bet0"] + r["stack"]:
        return {"action": "all_in"}
    return {"action": "raise", "amount": int(to)}


def emit(rule, rows):
    rows.sort(key=lambda m: (m["match"], m["hand"], m["idx"]))
    cnt = defaultdict(int); byp = defaultdict(lambda: defaultdict(dict))
    for m in rows:
        k = cnt[(m["match"], m["hand"])] = cnt[(m["match"], m["hand"])] + 1
        m["pass"] = k
        byp[k][m["match"]][str(m["hand"])] = {"idx": m["idx"], "reply": m["reply"]}
    for k, dd in byp.items():
        p = HERE / "forced" / ("%s_p%d" % (rule, k)); p.mkdir(parents=True, exist_ok=True)
        for f in p.glob("*.json"):
            f.unlink()
        for mid, v in dd.items():
            (p / (mid + ".json")).write_text(json.dumps(v))
    with open(HERE / "forced" / ("meta_%s.jsonl" % rule), "w") as f:
        for m in rows:
            f.write(json.dumps(m) + "\n")
    print(rule, len(rows), "changed;", {k: sum(len(v) for v in dd.values()) for k, dd in byp.items()})


if __name__ == "__main__":
    D = load_all()
    P = pops(D)
    add_f(D, P)
    dealt = sum(d["dealt"] for d in D)
    nA = sum(len(d["A"]) for d in D)
    print(len(D), "matches", dealt, "hero hands,", nA, "A decisions")
    for k, v in rule_A(D).items():
        emit(k, v)
    for k, v in rule_B(D).items():
        emit(k, v)
