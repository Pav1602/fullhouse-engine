"""Addendum tables: E1 vs E5 error, union-table experiment, rule d, E5 rules, and the split of every result by the hero's preflop rung. -> rule3_tables.md
Usage: analyze3.py"""
import gzip, json, sys, glob, random, collections
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_jobs3 as MJ3
from lib import *
import est, rules2, rules3
from split_rung import rung_of
ms = [json.loads(l) for l in open(BUST / "matches.jsonl")]; orig = {m["mid"]: m for m in ms}
out = []
def P(s=""): out.append(s); print(s)
flags = {}
for m in MJ3.ms:
    for h in m["hands"]: flags[(m["match_id"], h["hid"])] = rung_of(h)
CATS = ("reraise rung", "steal rung only", "none")
# ---- estimator errors incl. E5 and the union table
def e5_of(d, fam): return float(MJ3.arr5[fam][tuple(d["e5"])]) if d.get("e5") else None
P("### Equity error at the priced decisions (original paths; E1/E1c/E5 fitted on the other family); E5 only where the spot is 'first bet faced'\n")
P("| scope | priced for | n | n with E5 cell | MAE bot | MAE E1 | MAE E5 | MAE E1 on the E5 subset | MAE bot on the E5 subset | mean signed error E1 / E5 (subset) |"); P("|---|---|---|---|---|---|---|---|---|---|")
def rows_for(which):
    for m in MJ3.ms:
        fam = m["tag"]["family"]
        for h in m["hands"]:
            for d in h["dec"]:
                if rules3.in_scope(d, which): yield fam, d
for which in ("a", "b", "d"):
    for fam_sel in ("ghost", "house", "both"):
        R = [(f, d) for f, d in rows_for(which) if fam_sel == "both" or f == fam_sel]
        if not R: continue
        mae = lambda xs: (sum(xs) / len(xs)) if xs else float("nan")
        bot = [abs(rules2.bot_eq(d) - d["p_true"]) for f, d in R if rules2.bot_eq(d) is not None]
        e1 = [abs(est.e1_lookup(MJ3.arr[f], d["e1key"]) - d["p_true"]) for f, d in R if d.get("e1key")]
        sub = [(f, d) for f, d in R if d.get("e5") and d.get("e1key")]
        e5 = [abs(e5_of(d, f) - d["p_true"]) for f, d in sub]
        e1s = [abs(est.e1_lookup(MJ3.arr[f], d["e1key"]) - d["p_true"]) for f, d in sub]
        bs = [abs(rules2.bot_eq(d) - d["p_true"]) for f, d in sub if rules2.bot_eq(d) is not None]
        sg1 = mae([est.e1_lookup(MJ3.arr[f], d["e1key"]) - d["p_true"] for f, d in sub]); sg5 = mae([e5_of(d, f) - d["p_true"] for f, d in sub])
        P("| (%s) | %s | %d | %d | %.3f | %.3f | %s | %s | %s | %s |" % (which, fam_sel, len(R), len(sub), mae(bot), mae(e1), "%.3f" % mae(e5) if e5 else "-", "%.3f" % mae(e1s) if e1s else "-", "%.3f" % mae(bs) if bs else "-", ("%+.3f / %+.3f" % (sg1, sg5)) if sub else "-"))
# union experiment: E5 cell x made-hand class, heads-up rows, fitted on the other family's 201-206 records (shrinkage k=5 along the E5 chain, class dropped first)
def fit_union(rows):
    S = collections.defaultdict(lambda: [0.0, 0])
    for key, y in rows:
        for kk in (key, key[:4], key[:3] + (None,), (key[0], key[3]), (key[3],), ()):
            kk = (len(kk),) + tuple(kk) if kk != key[:3] + (None,) else ("fbdrop",) + key[:1] + key[2:4]
            v = S[kk]; v[0] += y; v[1] += 1
    return S
def est_union(S, key):
    def g(kk):
        v = S.get(kk); return v if v else (0.0, 0)
    root = S[(0,)][0] / S[(0,)][1]; p = root
    chain = [(1, key[3]), (2, key[0], key[3]), ("fbdrop", key[0], key[2], key[3]) , (4,) + tuple(key[:4]), (5,) + tuple(key)]
    chain = [(1, key[3]), (2, key[0], key[3]), (3,) + tuple(key[:3]) if False else (4,) + tuple(key[:4]), (5,) + tuple(key)]
    for kk in chain:
        v = S.get(kk); n = v[1] if v else 0
        p = ((v[0] if v else 0.0) + 5.0 * p) / (n + 5.0)
    return p
def ukey(d): return tuple(d["e5"]) + (d["e1key"][0],)
fit_rows = {"ghost": [], "house": []}
for m in MJ3.ms:
    for h in m["hands"]:
        for d in h["dec"]:
            if d.get("e5") and d.get("e1key") and "p_true" in d and d["n_live"] == 1: fit_rows[m["tag"]["family"]].append((ukey(d), d["p_true"]))
def fitU(rows):
    S = collections.defaultdict(lambda: [0.0, 0])
    for key, y in rows:
        for kk in ((0,), (1, key[3]), (2, key[0], key[3]), (4,) + tuple(key[:4]), (5,) + tuple(key)):
            v = S[kk]; v[0] += y; v[1] += 1
    return S
U = {f: fitU(fit_rows[MJ3.OTHER[f]]) for f in MJ3.OTHER}
P("\n### Union table experiment (E5 cell x made-hand class = 480 x 8 = 3,840 cells, same shrinkage; heads-up first-bet-faced priced decisions of (a) and (b), fitted on the other family's seed 201-206 records only)\n")
P("| priced for | n | MAE bot | MAE E1 | MAE E5 | MAE union |"); P("|---|---|---|---|---|---|")
for fam_sel in ("ghost", "house", "both"):
    R = [(f, d) for w in ("a", "b") for f, d in rows_for(w) if (fam_sel == "both" or f == fam_sel) and d.get("e5") and d.get("e1key") and d["n_live"] == 1]
    if not R: continue
    m_ = lambda xs: sum(xs) / len(xs) if xs else float("nan")
    P("| %s | %d | %.3f | %.3f | %.3f | %.3f |" % (fam_sel, len(R), m_([abs((rules2.bot_eq(d) if rules2.bot_eq(d) is not None else 0.5) - d["p_true"]) for f, d in R]), m_([abs(est.e1_lookup(MJ3.arr[f], d["e1key"]) - d["p_true"]) for f, d in R]),
        m_([abs(e5_of(d, f) - d["p_true"]) for f, d in R]), m_([abs(est_union(U[f], ukey(d)) - d["p_true"]) for f, d in R])))
# ---- pricing with rung split
rng = random.Random(77); hands_dealt = {m["mid"]: m["hands_dealt"] for m in ms}
def boot(items, fam):
    by = collections.defaultdict(float); cnt = collections.defaultdict(int)
    for c, d, f in items:
        if fam and f != fam: continue
        by[c] += d; cnt[c] += 1
    keys = list(by); n = sum(cnt.values()); m = sum(by.values()) / n / 400.0; bs = []
    for _ in range(1500):
        s = [rng.choice(keys) for _ in keys]; t = sum(cnt[k] for k in s); bs.append(sum(by[k] for k in s) / t / 400.0)
    bs.sort(); return m, bs[37], bs[1462]
CEIL = {"a": 9.76, "b": 5.47}
def price(name, rdir, firstf, collect=None):
    files = sorted(glob.glob(str(BUST / rdir / (name + "__*.json.gz"))))
    if not files: return None
    first = json.load(open(firstf)); delta = {m["mid"]: 0 for m in ms}; nv = collections.Counter(); catgain = collections.Counter(); catn = collections.Counter()
    for f in files:
        d = json.load(gzip.open(f)); mid = d["match_id"]; delta[mid] = d["final_stacks"]["hero"] - orig[mid]["final"]
        fvh = first.get(mid)
        if fvh:
            c = flags.get((mid, fvh[0]), "none"); catgain[c] += delta[mid]; catn[c] += 1
        for h in d["hands"]:
            for x in h["dec"]:
                if "veto" in x: nv[flags.get((mid, x["hid"]), "none") if (mid, x["hid"]) in flags else "none"] += 1
    items = [(m["table"] + "|" + str(m["seed"]), delta[m["mid"]], m["family"]) for m in ms]
    return boot(items, None), boot(items, "ghost"), boot(items, "house"), sum(nv.values()), catgain, catn, nv, len(files)
P("\n### Match-level price (BB/100 [95% CI over (table, seed)]) and its split by the first veto's hand: gain in BB/100 contributed by matches whose first veto fell in a hand with a re-raise rung / steal rung only / no rung (counts of matches)\n")
P("| variant | touched | vetoes /100 hands | pooled | ghost (house-fit) | house (ghost-fit) | rung re-raise | steal only | none | bar (combinations) |"); P("|---|---|---|---|---|---|---|---|---|---|")
allv = []
import make_jobs2 as MJ2
for n in MJ2.VARIANTS: allv.append((n, "rules2", BUST / ("first2_%s.json" % n)))
for n in MJ3.VARIANTS3: allv.append((n, "rules3", BUST / ("first3_%s.json" % n)))
res = {}
for n, rd, ff in allv:
    if not ff.exists(): continue
    r = price(n, rd, str(ff))
    if r is None: continue
    a, g, h_, nv, cg, cn, nvc, nf = r; res[n] = a
    tot_h = sum(hands_dealt.values())
    bar = ""
    if n.startswith("abc") and "true" not in n:
        bar = "PASS" if (g[0] >= 3 and g[1] > 0 and h_[0] >= 3 and h_[1] > 0) else "no"
    P("| %s | %d | %.2f | %+.2f [%+.2f, %+.2f] | %+.2f [%+.2f, %+.2f] | %+.2f [%+.2f, %+.2f] | %+.2f (%d; %d vetoes) | %+.2f (%d; %d) | %+.2f (%d; %d) | %s |" % (
        n, nf, 100.0 * nv / tot_h, *a, *g, *h_, *[x for c in CATS for x in (cg[c] / len(ms) / 400.0 * 1.0, cn[c], nvc[c])], bar))
open(BUST / "rule3_tables.md", "w").write("\n".join(out))
