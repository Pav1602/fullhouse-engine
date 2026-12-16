"""Aggression value, step 2: tables from agg_events.csv / agg_seathands.csv.
Run: .venv/bin/python -I tools/real_analysis/agg_analyze.py   (writes agg_*.csv and agg_output.md in data/real_s1/analysis/)
Our own bots (IveyBot 9fa3d814..., skantbot8 695ec11e...) are excluded as actors; attempts whose first responder is ours are dropped.
Bootstrap = resample matches (1000 reps, seed 7).
"""
from __future__ import annotations
import csv, os, sys
from collections import defaultdict
import numpy as np
from scipy import optimize, stats, special

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AN = os.path.join(ROOT, "data", "real_s1", "analysis")
OURS = ("9fa3d814", "695ec11e")
rng = np.random.default_rng(7)
OUT = []


def md(title, header, rows, csvname=None):
    OUT.append(f"\n### {title}\n")
    OUT.append("|" + "|".join(header) + "|")
    OUT.append("|" + "|".join("---" for _ in header) + "|")
    for r in rows:
        OUT.append("|" + "|".join(str(x) for x in r) + "|")
    if csvname:
        with open(os.path.join(AN, f"agg_{csvname}.csv"), "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(header); w.writerows(rows)


# ---------------- load ----------------
EV = []
for r in csv.DictReader(open(os.path.join(AN, "agg_events.csv"))):
    if r["bot"].startswith(OURS):
        continue
    r["attempt"] = int(r["attempt"]); r["allin"] = int(r["allin"]); r["size"] = float(r["size"] or 0)
    r["net"] = float(r["net"]); r["rel"] = float(r["rel"]); r["ntab"] = int(r["ntab"])
    r["foldedout"] = int(r["foldedout"] or 0); r["multiway"] = int(r["multiway"] or 0)
    EV.append(r)
MATCHES = sorted({r["match"] for r in EV})
MIDX = {m: i for i, m in enumerate(MATCHES)}
M = len(MATCHES)
for r in EV:
    r["mi"] = MIDX[r["match"]]
    r["tb"] = "5-6" if r["ntab"] >= 5 else ("3-4" if r["ntab"] >= 3 else "2")
    r["resp_ours"] = r["resp_bot"].startswith(OURS) if r["resp_bot"] else False
PLAYS = ["1_threebet", "2_steal", "3_isolate", "4_squeeze", "5_fourbet", "6_cbet", "7_barrel", "8_flopraise"]
MINOPP = {"1_threebet": 30, "2_steal": 30, "6_cbet": 30}


def key(r):
    return r["play"] + (":" + r["sub"] if r["sub"] else "")


KEYS = sorted({key(r) for r in EV})
BYKEY = defaultdict(list)
for r in EV:
    BYKEY[key(r)].append(r)

# bot frequency per play key (opps, attempts) over non-ours actors
FREQ = {}
for k in KEYS:
    o = defaultdict(lambda: [0, 0])
    for r in BYKEY[k]:
        o[r["bot"]][0] += 1; o[r["bot"]][1] += r["attempt"]
    FREQ[k] = {b: (n, a, a / n) for b, (n, a) in o.items()}


def minopp(k):
    return MINOPP.get(k.split(":")[0], 15)


# thresholds: terciles and top decile among bots with >= minopp opportunities
TH = {}
for k in KEYS:
    f = np.array([v[2] for v in FREQ[k].values() if v[0] >= minopp(k)])
    TH[k] = (np.percentile(f, 33.3), np.percentile(f, 66.7), np.percentile(f, 90), len(f), f.max())


def tercile(k, b):
    n, a, f = FREQ[k][b]
    if n < minopp(k):
        return "few opps"
    return "low" if f <= TH[k][0] else ("mid" if f <= TH[k][1] else "high")


def frequent(k, b):
    n, a, f = FREQ[k][b]
    return n >= minopp(k) and f >= TH[k][2]


def boot(rows, field="net", B=1000):
    """mean and 95% cluster (match) bootstrap interval."""
    if not rows:
        return (np.nan, np.nan, np.nan, 0)
    mi = np.array([r["mi"] for r in rows]); v = np.array([r[field] for r in rows], float)
    S = np.bincount(mi, v, minlength=M); N = np.bincount(mi, minlength=M).astype(float)
    ix = rng.integers(0, M, (B, M))
    s = S[ix].sum(1); n = N[ix].sum(1)
    ok = n > 0
    mm = s[ok] / n[ok]
    return (v.mean(), np.percentile(mm, 2.5), np.percentile(mm, 97.5), len(v))


def f2(x, d=2):
    return "nan" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"


def ci(rows, field="net"):
    m, lo, hi, n = boot(rows, field)
    return f"{f2(m)} [{f2(lo)}, {f2(hi)}]"


def fo_split(rows):
    """mean net and shares for folded-out vs continued hands."""
    a = [r for r in rows if r["foldedout"]]; c = [r for r in rows if not r["foldedout"]]
    n = len(rows)
    if n == 0:
        return ("", "", "", "", "")
    ma = np.mean([r["net"] for r in a]) if a else float("nan")
    mc = np.mean([r["net"] for r in c]) if c else float("nan")
    return (f2(len(a) / n), f2(ma), f2(mc), f2(len(a) / n * (ma if a else 0)), f2(len(c) / n * (mc if c else 0)))


# size buckets
def bucket(k, r):
    p = k.split(":")[0]; s = r["size"]
    if p in ("1_threebet", "4_squeeze"):
        b = "all-in" if r["allin"] else ("<=2.2" if s <= 2.2 else "2.2-3" if s <= 3 else "3-4" if s <= 4 else ">4")
    elif p == "2_steal":
        b = "all-in" if r["allin"] else ("<=2.2" if s <= 2.2 else "2.2-2.75" if s <= 2.75 else "2.75-3.5" if s <= 3.5 else ">3.5")
    elif p == "3_isolate":
        b = "all-in" if r["allin"] else ("<=3.5" if s <= 3.5 else "3.5-5" if s <= 5 else ">5")
    elif p == "5_fourbet":
        b = "all-in" if r["allin"] else ("<=2.2" if s <= 2.2 else "2.2-3" if s <= 3 else ">3")
    elif p in ("6_cbet", "7_barrel"):
        b = "<=0.4" if s <= 0.4 else ("0.4-0.8" if s <= 0.8 else ">0.8")
    else:
        b = "all-in" if r["allin"] else ("<=2.5" if s <= 2.5 else "2.5-3.5" if s <= 3.5 else ">3.5")
    return b


BORDER = ["<=2.2", "2.2-3", "3-4", ">4", "<=2.5", "2.5-3.5", ">3.5", "2.2-2.75", "2.75-3.5", "<=3.5", "3.5-5", ">5", "<=0.4", "0.4-0.8", ">0.8", "all-in"]
ATT = {k: [r for r in BYKEY[k] if r["attempt"] and not r["resp_ours"]] for k in KEYS}
for k in KEYS:
    for r in BYKEY[k]:
        r["bucket"] = bucket(k, r) if r["attempt"] else ""
        r["terc"] = tercile(k, r["bot"]); r["freqy"] = frequent(k, r["bot"])

md("Frequency thresholds per play (bots with enough opportunities)",
   ["play", "bots", "min opps", "tercile cut 1", "tercile cut 2", "top-decile cut ('frequent')", "max freq", "field attempts/opps", "attempts used"],
   [[k, TH[k][3], minopp(k), f2(TH[k][0]), f2(TH[k][1]), f2(TH[k][2]), f2(TH[k][4]),
     f2(sum(v[1] for v in FREQ[k].values()) / sum(v[0] for v in FREQ[k].values()), 3), len(ATT[k])] for k in KEYS], "t0_thresholds")

# ---------------- overview per play ----------------
rows = []
for k in KEYS:
    A = ATT[k]; Fq = [r for r in A if r["freqy"]]
    fs = fo_split(A); ff = fo_split(Fq)
    rows.append([k, len(A), ci(A), f2(np.mean([r["rel"] for r in A])), fs[0], fs[1], fs[2],
                 len(Fq), ci(Fq), f2(np.mean([r["rel"] for r in Fq])) if Fq else "", ff[0], ff[1], ff[2]])
md("Net per attempt (BB, whole hand) by play: all actors, and frequent actors (top decile by own frequency)",
   ["play", "n all", "net all [95% CI]", "net vs fold (all)", "share folded-out", "net if folded-out", "net if continued",
    "n freq", "net freq [95% CI]", "net vs fold (freq)", "freq: share folded-out", "freq: net folded", "freq: net continued"], rows, "t1_overview")

# decomposition contribution
rows = []
for k in KEYS:
    for nm, A in (("all", ATT[k]), ("frequent", [r for r in ATT[k] if r["freqy"]])):
        if A:
            fs = fo_split(A)
            rows.append([k, nm, len(A), f2(np.mean([r["net"] for r in A])), fs[0], fs[3], fs[4]])
md("Part of mean net from immediate folds vs continued hands (contribution = share x mean)",
   ["play", "actors", "n", "mean net", "share folded-out", "contribution folded-out", "contribution continued"], rows, "t2_decomp")

# ---------------- frequency terciles ----------------
rows = []
for k in KEYS:
    for t in ("low", "mid", "high"):
        A = [r for r in ATT[k] if r["terc"] == t]
        if A:
            fs = fo_split(A)
            rows.append([k, t, len({r["bot"] for r in A}), len(A), ci(A), fs[0], fs[1], fs[2]])
md("Net per attempt by the actor's own frequency tercile (bots with enough opportunities)",
   ["play", "tercile", "bots", "n", "net [95% CI]", "share folded-out", "net folded", "net continued"], rows, "t3_terciles")

# ---------------- play 1 detail ----------------
P1 = ATT["1_threebet"]
def sub(rows, f):
    return [r for r in rows if f(r)]
order = ["<=2.2", "2.2-3", "3-4", ">4", "all-in"]
rows = []
for b in order:
    A = sub(P1, lambda r: r["bucket"] == b); Fq = sub(A, lambda r: r["freqy"]); Hi = sub(A, lambda r: r["terc"] == "high")
    fr = [r for r in A if r["resp_act"] in ("fold", "call", "raise")]
    fold_rate = np.mean([r["resp_act"] == "fold" for r in fr]) if fr else float("nan")
    rows.append([b, len(A), ci(A), f2(fold_rate), len(Hi), ci(Hi) if Hi else "", len(Fq), ci(Fq) if Fq else "", f2(np.mean([r["rel"] for r in Fq])) if Fq else ""])
rows.append(["all", len(P1), ci(P1), f2(np.mean([r["resp_act"] == "fold" for r in P1 if r["resp_act"] in ("fold", "call", "raise")])),
             len(sub(P1, lambda r: r["terc"] == "high")), ci(sub(P1, lambda r: r["terc"] == "high")),
             len(sub(P1, lambda r: r["freqy"])), ci(sub(P1, lambda r: r["freqy"])), f2(np.mean([r["rel"] for r in P1 if r["freqy"]]))])
md("Play 1 (re-raise over a single open, no callers): net per attempt by size (multiple of the open), BB",
   ["size", "n all", "net all", "opener fold rate", "n top tercile", "net top tercile", "n frequent", "net frequent", "frequent net vs fold"], rows, "t4_p1_size")

for nm, fld, vals in (("position of the re-raiser", "pos", ["SB", "BB", "BTN", "CO", "HJ", "UTG"]), ("table size", "tb", ["5-6", "3-4", "2"]),
                      ("opener's response", "resp_act", ["fold", "call", "raise", "none"])):
    rows = []
    for v in vals:
        A = sub(P1, lambda r: r[fld] == v); Fq = sub(A, lambda r: r["freqy"]); Hi = sub(A, lambda r: r["terc"] == "high")
        if A:
            rows.append([v, len(A), ci(A), len(Hi), ci(Hi) if len(Hi) > 5 else "n<6", len(Fq), ci(Fq) if len(Fq) > 5 else "n<6"])
    md(f"Play 1 by {nm}", [nm, "n all", "net all", "n top tercile", "net top tercile", "n frequent", "net frequent"], rows, f"t5_p1_{fld}")

# all opportunities in play 1, net by action taken (selection check)
rows = []
for act in ("fold", "call", "raise", "all_in"):
    A = [r for r in BYKEY["1_threebet"] if r["act"] == act or (act == "raise" and r["attempt"] and r["act"] == "raise")]
    A = [r for r in BYKEY["1_threebet"] if (r["act"] == act)]
    if A:
        rows.append([act, len(A), ci(A), f2(np.mean([r["rel"] for r in A]))])
md("Play 1: net by action taken at the decision, all opportunities (non-attempts shown for scale; selection applies)",
   ["action", "n", "net [95% CI]", "net vs fold"], rows, "t6_p1_by_action")

# opener-fold-rate class (leave-one-out) for play 1 attempts
resp_all = [r for r in P1 if r["resp_act"] in ("fold", "call", "raise") and not r["resp_ours"]]
ob = defaultdict(lambda: [0, 0])
for r in resp_all:
    ob[r["resp_bot"]][0] += 1; ob[r["resp_bot"]][1] += r["resp_act"] == "fold"
rows = []
cls = defaultdict(list)
for r in P1:
    if r["resp_ours"] or not r["resp_bot"]:
        continue
    n, f = ob[r["resp_bot"]]
    if r["resp_act"] in ("fold", "call", "raise"):
        n -= 1; f -= r["resp_act"] == "fold"
    c = "unknown(<8 other)" if n < 8 else ("opener folds <50%" if f / n < .5 else "50-80%" if f / n < .8 else "80%+")
    cls[c].append(r)
for c in ("opener folds <50%", "50-80%", "80%+", "unknown(<8 other)"):
    A = cls[c]
    if A:
        Fq = [r for r in A if r["freqy"]]
        rows.append([c, len(A), ci(A), len(Fq), ci(Fq) if len(Fq) > 5 else "n<6"])
md("Play 1: net per attempt by the opener's own fold-to-3-bet rate (leave-one-out, bots with 8+ other instances)",
   ["opener class", "n all", "net all", "n frequent", "net frequent"], rows, "t7_p1_opener_class")

# ---------------- other plays by size / table / etc ----------------
for k in KEYS:
    if k == "1_threebet":
        continue
    rows = []
    for b in [x for x in BORDER if any(r["bucket"] == x for r in ATT[k])]:
        A = sub(ATT[k], lambda r: r["bucket"] == b); Fq = sub(A, lambda r: r["freqy"]); Hi = sub(A, lambda r: r["terc"] == "high")
        fr = [r for r in A if r["resp_act"] in ("fold", "call", "raise")]
        rows.append([b, len(A), ci(A), f2(np.mean([r["resp_act"] == "fold" for r in fr])) if fr else "", len(Hi), ci(Hi) if len(Hi) > 5 else "n<6", len(Fq), ci(Fq) if len(Fq) > 5 else "n<6"])
    md(f"{k} by size bucket", ["size", "n all", "net all", "first responder fold rate", "n top tercile", "net top tercile", "n frequent", "net frequent"], rows, f"t8_{k.replace(':', '_')}_size")
for k in ("2_steal", "3_isolate", "4_squeeze", "5_fourbet", "6_cbet:flop", "7_barrel:turn", "7_barrel:river", "8_flopraise"):
    rows = []
    for nm, fld, vals in (("table", "tb", ["5-6", "3-4", "2"]), ("multiway", "multiway", [0, 1]), ("pos", "pos", ["SB", "BB", "BTN", "CO", "HJ", "UTG"])):
        if nm == "multiway" and k not in ("6_cbet:flop", "7_barrel:turn", "7_barrel:river", "8_flopraise"):
            continue
        for v in vals:
            A = sub(ATT[k], lambda r: r[fld] == v); Fq = sub(A, lambda r: r["freqy"])
            if len(A) >= 5:
                rows.append([nm, v, len(A), ci(A), len(Fq), ci(Fq) if len(Fq) > 5 else "n<6"])
    md(f"{k} by table size / multiway / position", ["split", "value", "n all", "net all", "n frequent", "net frequent"], rows, f"t9_{k.replace(':', '_')}_splits")

# ---------------- response side ----------------
def bb_fit(n, k):
    """beta-binomial MLE; returns mu, sd_true, rho."""
    n = np.asarray(n); k = np.asarray(k)
    def nll(p):
        a, b = np.exp(p)
        return -(special.betaln(k + a, n - k + b) - special.betaln(a, b)).sum()
    best = None
    for st in ([0, 0], [1, 1], [-1, 1], [1, -1]):
        res = optimize.minimize(nll, st, method="Nelder-Mead", options=dict(xatol=1e-4, fatol=1e-6, maxiter=2000))
        if best is None or res.fun < best.fun:
            best = res
    a, b = np.exp(best.x)
    mu = a / (a + b)
    sd = np.sqrt(a * b / ((a + b) ** 2 * (a + b + 1)))
    return mu, sd, a + b


def logit_flat(x, y):
    """LR test of fold ~ size within one bot. Returns (status, p). Ridge 1e-3 on slope (standardised x)."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    if y.min() == y.max():
        return "no variation in fold", 1.0
    if x.max() - x.min() < 1e-9:
        return "no variation in size", 1.0
    z = (x - x.mean()) / x.std()
    X = np.c_[np.ones_like(z), z]
    def nll(w):
        t = X @ w
        return np.sum(np.logaddexp(0, t) - y * t) + 0.5 * 1e-3 * w[1] ** 2
    w = optimize.minimize(nll, [0, 0], method="BFGS").x
    p0 = y.mean()
    ll0 = np.sum(y * np.log(p0) + (1 - y) * np.log(1 - p0))
    ll1 = -nll(w) + 0.5 * 1e-3 * w[1] ** 2
    pv = stats.chi2.sf(2 * (ll1 - ll0), 1)
    return ("size matters" if pv < 0.05 else "flat"), pv


rows = []
RESP = {}
for k in KEYS:
    R_ = [r for r in ATT[k] if r["resp_act"] in ("fold", "call", "raise") and r["resp_bot"] and not r["resp_ours"]]
    RESP[k] = R_
    if not R_:
        continue
    byb = defaultdict(list)
    for r in R_:
        byb[r["resp_bot"]].append(r)
    nb = {b: v for b, v in byb.items() if len(v) >= 10}
    if len(nb) >= 5:
        mu, sd, _ = bb_fit([len(v) for v in nb.values()], [sum(x["resp_act"] == "fold" for x in v) for v in nb.values()])
    else:
        mu = sd = float("nan")
    tested = {b: v for b, v in byb.items() if len(v) >= 15}
    stt = defaultdict(int)
    for b, v in tested.items():
        s, p = logit_flat([x["size"] for x in v], [x["resp_act"] == "fold" for x in v])
        stt[s] += 1
    nt = len(tested)
    var = stt["flat"] + stt["size matters"]
    rows.append([k, len(R_), f2(np.mean([r["resp_act"] == "fold" for r in R_])), f2(np.mean([r["resp_act"] == "raise" for r in R_])),
                 f2(np.mean([r["resp_act"] == "call" for r in R_])), len(nb), f2(mu), f2(sd), nt, stt["no variation in fold"], stt["flat"], stt["size matters"],
                 stt["no variation in size"],
                 f2((stt["flat"] + stt["no variation in fold"] + stt["no variation in size"]) / nt) if nt else "", f2(stt["flat"] / var) if var else ""])
md("Response side per play: first responder's response to our observed attempts (non-our responders)",
   ["play", "responses", "fold", "raise again", "call", "responders (>=10)", "beta-binomial mean fold", "true sd across bots", "bots >=15 (logit test)",
    "no fold variation", "flat", "size matters (p<.05)", "no size variation", "share flat or uninformative", "share flat among bots with variation"], rows, "t10_response")

# response by size bucket for all plays (field fold rate)
rows = []
for k in KEYS:
    for b in [x for x in BORDER if any(r["bucket"] == x for r in RESP[k])]:
        A = [r for r in RESP[k] if r["bucket"] == b]
        if len(A) >= 5:
            rows.append([k, b, len(A), f2(np.mean([r["resp_act"] == "fold" for r in A])), f2(np.mean([r["resp_act"] == "raise" for r in A])), f2(np.mean([r["resp_act"] == "call" for r in A]))])
md("Field response by size bucket (first responder, non-our)", ["play", "size", "n", "fold", "raise again", "call"], rows, "t11_response_by_size")

# ---------------- bot-level ----------------
SH = defaultdict(lambda: [0, 0.0])
for r in csv.DictReader(open(os.path.join(AN, "agg_seathands.csv"))):
    if r["bot"].startswith(OURS):
        continue
    SH[r["bot"]][0] += 1; SH[r["bot"]][1] += float(r["net"])
NAME = {}
for r in EV:
    if r["name"]:
        NAME[r["bot"]] = r["name"]
bots300 = {b: (n, s / n) for b, (n, s) in SH.items() if n >= 300}      # chips per hand = BB per 100 hands
rows = []
for k in KEYS:
    bl = [(b, FREQ[k][b][2], bots300[b][1]) for b in bots300 if b in FREQ[k] and FREQ[k][b][0] >= minopp(k)]
    if len(bl) < 8:
        continue
    x = np.array([v[1] for v in bl]); y = np.array([v[2] for v in bl])
    rho = stats.spearmanr(x, y)[0]
    bs = []
    for _ in range(2000):
        ii = rng.integers(0, len(bl), len(bl))
        if np.ptp(x[ii]) == 0 or np.ptp(y[ii]) == 0:
            continue
        bs.append(stats.spearmanr(x[ii], y[ii])[0])
    p = stats.spearmanr(x, y)[1]
    rows.append([k, len(bl), f2(rho), f"[{f2(np.percentile(bs, 2.5))}, {f2(np.percentile(bs, 97.5))}]", f2(p, 3)])
md("Rank correlation across bots (300+ hands, enough opportunities) between play frequency and BB/100 (chips per hand)",
   ["play", "bots", "Spearman rho", "95% bootstrap CI (bots)", "p"], rows, "t12_spearman")
# combined aggression index: pfr-like: mean rank of 3bet, steal, cbet, flopraise
# top ten re-raisers
fr = [(b, FREQ["1_threebet"][b]) for b in FREQ["1_threebet"] if FREQ["1_threebet"][b][0] >= 30]
fr.sort(key=lambda t: -t[1][2])
rows = []
P1b = defaultdict(list)
for r in P1:
    P1b[r["bot"]].append(r)
for b, (n, a, f) in fr[:10]:
    A = P1b[b]
    ov = bots300.get(b)
    nh = SH[b][0]
    rows.append([b[:8], NAME.get(b, ""), n, a, f2(f), f2(np.mean([r["net"] for r in A])) if A else "", f2(np.mean([r["rel"] for r in A])) if A else "",
                 nh, f2(SH[b][1] / nh) if nh else ""])
md("Ten most frequent re-raisers (play 1; 30+ opportunities): frequency, attempts, net per attempt (BB), overall BB/100",
   ["bot id", "name", "opps", "attempts", "freq", "net/attempt", "net vs fold", "hands", "overall BB/100"], rows, "t13_top10")


# ---- play 1: very-frequent cuts and single-bot dominance
rows = []
for nm, f in (("freq >= 0.10 (top decile)", lambda b: FREQ["1_threebet"][b][2] >= .10), ("freq >= 0.14", lambda b: FREQ["1_threebet"][b][2] >= .14),
              ("freq >= 0.10 without make_no_mistakes", lambda b: FREQ["1_threebet"][b][2] >= .10 and not b.startswith("c313e7a1")),
              ("freq >= 0.14 without make_no_mistakes", lambda b: FREQ["1_threebet"][b][2] >= .14 and not b.startswith("c313e7a1"))):
    A = [r for r in P1 if FREQ["1_threebet"][r["bot"]][0] >= 30 and f(r["bot"])]
    fs = fo_split(A)
    rows.append([nm, len({r["bot"] for r in A}), len(A), ci(A), f2(np.mean([r["rel"] for r in A])), fs[0], fs[1], fs[2]])
md("Play 1: very frequent re-raisers (30+ opportunities)", ["group", "bots", "attempts", "net [95% CI]", "net vs fold", "share folded-out", "net folded", "net continued"], rows, "t18_p1_vfreq")

# ---------------- opportunities per 100 hands ----------------
nh = defaultdict(int)
for r in csv.DictReader(open(os.path.join(AN, "agg_seathands.csv"))):
    if r["bot"].startswith(OURS):
        continue
    n = int(r["ntab"]); nh["5-6" if n >= 5 else ("3-4" if n >= 3 else "2")] += 1
tot = sum(nh.values())
rows = []
for k in KEYS:
    opp = defaultdict(int)
    for r in BYKEY[k]:
        opp[r["tb"]] += 1
    Fq = [r for r in ATT[k] if r["freqy"]]
    fnet = np.mean([r["net"] for r in Fq]) if Fq else float("nan"); frel = np.mean([r["rel"] for r in Fq]) if Fq else float("nan")
    ff = np.mean([FREQ[k][b][2] for b in FREQ[k] if frequent(k, b)]) if Fq else float("nan")
    per = {t: opp[t] / nh[t] * 100 for t in nh}
    allp = sum(opp.values()) / tot * 100
    m, lo, hi, _ = boot(Fq) if Fq else (np.nan,) * 4
    mr, rlo, rhi, _ = boot(Fq, "rel") if Fq else (np.nan,) * 4
    anet = np.mean([r["net"] for r in ATT[k]])
    rows.append([k, f2(per["5-6"]), f2(per["3-4"]), f2(per["2"]), f2(allp), len(Fq), len({r["bot"] for r in Fq}), f2(fnet), f"[{f2(lo)}, {f2(hi)}]",
                 f2(allp * fnet), f"[{f2(allp * lo)}, {f2(allp * hi)}]", f2(mr), f2(allp * mr), f"[{f2(allp * rlo)}, {f2(allp * rhi)}]",
                 f2(allp * anet), f2(allp * ff * fnet)])
md("Opportunities per 100 hands per seat, and rough ceiling (BB/100) = opportunities x frequent-actor net per attempt (BB)",
   ["play", "opps/100 (5-6 players)", "(3-4)", "(2)", "(all, weighted)", "n freq attempts", "freq bots", "freq net/attempt", "CI", "ceiling BB/100 (net)", "ceiling CI", "freq net vs fold", "ceiling BB/100 (vs fold)", "ceiling vs fold CI", "all-actor ceiling (selection-inflated)", "realised by frequent actors (opps x their freq x net)"],
   rows, "t14_ceiling")
md("Seat-hands by table size (non-our)", ["table", "seat-hands"], [[t, nh[t]] for t in nh], "t15_seathands")

# ---------------- item 12 ----------------
rows = []
byo = defaultdict(list)
for r in RESP["1_threebet"]:
    byo[r["resp_bot"]].append(r)
cand = []
for b, v in byo.items():
    if len(v) >= 8:
        n = len(v)
        cand.append((b, n, np.mean([x["resp_act"] == "fold" for x in v]), np.mean([x["resp_act"] == "raise" for x in v]), np.mean([x["resp_act"] == "call" for x in v]),
                     np.mean([x["net"] for x in v])))
nb = len(cand)
rows.append(["openers facing >=8 observed re-raises", nb, "", "", "", ""])
for nm, f in (("fold <50%", lambda c: c[2] < .5), ("raise-back >=20%", lambda c: c[3] >= .2), ("call >=40%", lambda c: c[4] >= .4)):
    sel = [c for c in cand if f(c)]
    rows.append([nm, len(sel), f2(len(sel) / nb) if nb else "", f2(np.mean([c[5] for c in sel])) if sel else "", ", ".join(f"{NAME.get(c[0], c[0][:6])}({c[1]})" for c in sorted(sel, key=lambda c: -c[3])[:8]), ""])
md("Item 12: openers that punish a re-raise (bots with 8+ observed re-raises over them)", ["type", "bots", "share of such openers", "mean net per re-raise vs them (BB)", "names (n)", ""], rows, "t16_punishers")
# pooled raise-back share of all 3-bet attempts
allp = RESP["1_threebet"]
rows = [[x, sum(r["resp_act"] == x for r in allp), f2(np.mean([r["resp_act"] == x for r in allp])), ci([r for r in allp if r["resp_act"] == x])] for x in ("fold", "call", "raise")]
md("Play 1: pooled response of the opener, and net per attempt by response", ["response", "n", "share", "net per attempt [CI]"], rows, "t17_p1_response_net")

open(os.path.join(AN, "agg_output.md"), "w").write("\n".join(OUT))
print("\n".join(OUT))
