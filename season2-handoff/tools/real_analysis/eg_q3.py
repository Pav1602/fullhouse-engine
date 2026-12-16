"""Q3: how busts happen; Q7: what separates winners. Run: .venv/bin/python -m tools.real_analysis.eg_q3"""
import os, sys, csv, random, statistics as st
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from collections import Counter, defaultdict
from tools.real_analysis.eg_build import build
from tools.real_analysis.eg_acts import analyse
AN = os.path.join(ROOT, "data", "real_s1", "analysis")


def rank(x):
    o = sorted(range(len(x)), key=lambda i: x[i]); r = [0.0] * len(x); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]: j += 1
        for k in range(i, j + 1): r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    if len(x) < 4: return float("nan")
    rx, ry = rank(x), rank(y)
    mx, my = st.mean(rx), st.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else float("nan")


def pct(a, b): return a / b if b else float("nan")


def main():
    M, *_ = build()
    ent, busts, ff, dec = analyse(M)
    byid = {m["mid"]: m for m in M}
    # ---------------- Q3 ----------------
    print("busts identified:", len(busts), "of", sum(6 - m["nz"] for m in M if not m["truncated"]), "(non-truncated matches); skipped = hands not reconstructable")
    for name, f in (("400", lambda b: b["target"] == 400), ("800", lambda b: b["target"] == 800), ("all", lambda b: True)):
        B = [b for b in busts if f(b)]
        n = len(B)
        pre = [b for b in B if b["street"] == 0]; post = [b for b in B if b["street"] and b["street"] > 0]
        print(name, "n", n, "preflop all-in", len(pre), "%.3f" % (len(pre) / n), "postflop", len(post), "%.3f" % (len(post) / n), "street counts", dict(sorted(Counter(b["street"] for b in B).items())))
        print("   role", dict(Counter(b["kind"] for b in B)), " preflop roles", dict(Counter(b["kind"] for b in pre)), " postflop roles", dict(Counter(b["kind"] for b in post)))
        sb = sorted(b["stack_bb"] for b in B if b["stack_bb"] is not None)
        q = st.quantiles(sb, n=4)
        print("   stack_bb at losing all-in: median %.1f quartiles %.1f-%.1f  share <=10bb %.2f  10-30 %.2f  30-60 %.2f >60 %.2f" % (
            st.median(sb), q[0], q[2], pct(sum(x <= 10 for x in sb), n), pct(sum(10 < x <= 30 for x in sb), n), pct(sum(30 < x <= 60 for x in sb), n), pct(sum(x > 60 for x in sb), n)))
        for lab, S in (("preflop", pre), ("postflop", post)):
            s2 = sorted(b["stack_bb"] for b in S if b["stack_bb"] is not None)
            if s2: print("   %s stack_bb median %.1f quartiles %s" % (lab, st.median(s2), [round(v, 1) for v in st.quantiles(s2, n=4)]))
        V = [b for b in B if b["kind"] != "blind"]
        vp = [b for b in V if b["street"] == 0]; vq = [b for b in V if b["street"] and b["street"] > 0]
        sv = sorted(b["stack_bb"] for b in V)
        print("   EXCLUDING busts forced by a blind post (stack <= 1 blind): n=%d preflop %d (%.3f) postflop %d; stack_bb median %.1f quartiles %s; <=10bb %.2f 10-30 %.2f 30-60 %.2f >60 %.2f" % (
            len(V), len(vp), pct(len(vp), len(V)), len(vq), st.median(sv), [round(v, 1) for v in st.quantiles(sv, n=4)],
            pct(sum(x <= 10 for x in sv), len(V)), pct(sum(10 < x <= 30 for x in sv), len(V)), pct(sum(30 < x <= 60 for x in sv), len(V)), pct(sum(x > 60 for x in sv), len(V))))
        print("   voluntary roles", dict(Counter(b["kind"] for b in V)), "aggressor share %.3f" % pct(sum(b["kind"] == "aggressor" for b in V), len(V)),
              " preflop: aggr %d call %d ; postflop: aggr %d call %d" % (sum(b["kind"] == "aggressor" for b in vp), sum(b["kind"] == "caller" for b in vp), sum(b["kind"] == "aggressor" for b in vq), sum(b["kind"] == "caller" for b in vq)))
        print("   blind-forced busts: start stack median %.0f chips" % st.median([b["start_stack"] for b in B if b["kind"] == "blind"]))
        print("   n_alive at bust", dict(sorted(Counter(b["n_alive"] for b in B).items())))
    with open(os.path.join(AN, "eg_bust_events.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["source", "match", "target", "bot_id", "hand_num", "players_at_hand", "all_in_street(0=preflop)", "role", "stack_bb_going_in", "stack_at_hand_start"])
        for b in busts: w.writerow([b["src"], b["mid"][:8], b["target"], b["bot"][:8], b["hand"], b["n_alive"], b["street"], b["kind"], b["stack_bb"], b["start_stack"]])
    # types: bot-id level, leave-one-match-out
    tot = defaultdict(Counter)
    for (mid, b), c in ent.items(): tot[b].update(c)
    def typ(mid, b):
        c = Counter(tot[b]); c.subtract(ent[(mid, b)])
        if c["hands"] < 100: return None
        return dict(vpip=c["vpip"] / c["hands"], pfr=c["pfr"] / c["hands"], allin=c["allin"] / c["hands"], hands=c["hands"])
    # entries: busted or not, with LOO type
    rows = []
    for m in M:
        if m["truncated"]: continue
        for b, f in m["fin"].items():
            t = typ(m["mid"], b)
            if t is None: continue
            rows.append(dict(mid=m["mid"], bot=b, bust=int(f == 0), final=f, **t))
    print("entries with >=100 hands of the same bot elsewhere:", len(rows), "of", sum(6 for m in M if not m["truncated"]))
    for k in ("vpip", "pfr", "allin"):
        x = [r[k] for r in rows]
        print(" spearman(%s, busted) = %.3f ; spearman(%s, final score) = %.3f" % (k, spearman(x, [r["bust"] for r in rows]), k, spearman(x, [r["final"] for r in rows])))
    # terciles by vpip
    xs = sorted(r["vpip"] for r in rows); t1, t2 = xs[len(xs) // 3], xs[2 * len(xs) // 3]
    for lab, lo, hi in (("low VPIP", -1, t1), ("mid VPIP", t1, t2), ("high VPIP", t2, 9)):
        S = [r for r in rows if lo < r["vpip"] <= hi]
        print("  %s (%.2f-%.2f): n=%d bust rate %.3f mean final %.0f" % (lab, min(r["vpip"] for r in S), max(r["vpip"] for r in S), len(S), sum(r["bust"] for r in S) / len(S), st.mean(r["final"] for r in S)))
    xs = sorted(r["pfr"] for r in rows); t1, t2 = xs[len(xs) // 3], xs[2 * len(xs) // 3]
    for lab, lo, hi in (("low PFR", -1, t1), ("mid PFR", t1, t2), ("high PFR", t2, 9)):
        S = [r for r in rows if lo < r["pfr"] <= hi]
        print("  %s (%.2f-%.2f): n=%d bust rate %.3f mean final %.0f" % (lab, min(r["pfr"] for r in S), max(r["pfr"] for r in S), len(S), sum(r["bust"] for r in S) / len(S), st.mean(r["final"] for r in S)))
    # first to bust: percentile rank of its type within the six
    pr = {"vpip": [], "pfr": []}
    for m in M:
        if m["truncated"]: continue
        evs = sorted([b for b in busts if b["mid"] == m["mid"]], key=lambda b: (b["hand"]))
        if not evs: continue
        T = {b: typ(m["mid"], b) for b in m["fin"]}
        T = {b: v for b, v in T.items() if v is not None}
        fb = evs[0]["bot"]
        if fb not in T or len(T) < 4: continue
        for k in pr:
            v = T[fb][k]
            pr[k].append((sum(T[b][k] < v for b in T) + 0.5 * (sum(T[b][k] == v for b in T) - 1)) / (len(T) - 1))   # 0 = lowest in the match, 1 = highest
    for k, v in pr.items():
        print(" first bust: mean %s rank (0 lowest .. 1 highest of six) %.3f over %d matches (0.5 = no signal); se %.3f" % (k, st.mean(v), len(v), st.stdev(v) / len(v) ** .5))
    # ---------------- Q7 ----------------
    E = []
    for m in M:
        for b, f in m["fin"].items():
            c = ent.get((m["mid"], b))
            if not c or c["hands"] < 300: continue
            h = c["hands"]
            E.append(dict(mid=m["mid"], bot=b, target=m["target"], hands=h, score=f - 10000, vpip=c["vpip"] / h, pfr=c["pfr"] / h,
                          rr=(c["succ3"] / c["opp3"] if c["opp3"] >= 5 else None), f3=(c["fold_f3"] / c["opp_f3"] if c["opp_f3"] >= 3 else None),
                          allin=c["allin"] / h, ours=int(b.startswith(("9fa3d814", "695ec11e")))))
    print("Q7 entries >=300 hands:", len(E), "in", len({e["mid"] for e in E}), "matches; mean score %.0f" % st.mean(e["score"] for e in E))
    def boot(keys):
        res = {}
        mids = sorted({e["mid"] for e in E}); by = defaultdict(list)
        for e in E: by[e["mid"]].append(e)
        random.seed(7)
        for k in keys:
            S = [e for e in E if e[k] is not None]
            r0 = spearman([e[k] for e in S], [e["score"] for e in S])
            bs = []
            mm = sorted({e["mid"] for e in S}); bys = defaultdict(list)
            for e in S: bys[e["mid"]].append(e)
            for _ in range(1000):
                sample = [e for mi in (random.choice(mm) for _ in mm) for e in bys[mi]]
                bs.append(spearman([e[k] for e in sample], [e["score"] for e in sample]))
            bs = sorted(x for x in bs if x == x)
            res[k] = (len(S), r0, bs[25], bs[974])
        return res
    R = boot(["vpip", "pfr", "rr", "f3", "allin"])
    for k, (n, r, lo, hi) in R.items(): print("  Q7 spearman(score, %s): n=%d rho=%.3f  95%% CI (match-cluster bootstrap) %.3f to %.3f" % (k, n, r, lo, hi))
    # within-match version: rank score and measure inside each match, then correlate pooled
    for k in ("vpip", "pfr", "rr", "f3", "allin"):
        xs, ys = [], []
        by = defaultdict(list)
        for e in E:
            if e[k] is not None: by[e["mid"]].append(e)
        for mi, L in by.items():
            if len(L) < 3: continue
            rx, ry = rank([e[k] for e in L]), rank([e["score"] for e in L])
            xs += [(a - (len(L) + 1) / 2) / len(L) for a in rx]; ys += [(a - (len(L) + 1) / 2) / len(L) for a in ry]
        mm = sorted(by); random.seed(9); bs = []
        cache = {}
        for mi, L in by.items():
            if len(L) < 3: continue
            rx, ry = rank([e[k] for e in L]), rank([e["score"] for e in L])
            cache[mi] = ([(a - (len(L) + 1) / 2) / len(L) for a in rx], [(a - (len(L) + 1) / 2) / len(L) for a in ry])
        ks = sorted(cache)
        for _ in range(1000):
            sm = [random.choice(ks) for _ in ks]
            X = [v for q in sm for v in cache[q][0]]; Y = [v for q in sm for v in cache[q][1]]
            mx, my = st.mean(X), st.mean(Y)
            num = sum((a - mx) * (b - my) for a, b in zip(X, Y)); den = (sum((a - mx) ** 2 for a in X) * sum((b - my) ** 2 for b in Y)) ** .5
            bs.append(num / den if den else 0)
        bs.sort()
        mx, my = st.mean(xs), st.mean(ys)
        r = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / ((sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys)) ** .5)
        print("  Q7 within-match rank corr (%s): n=%d in %d matches rho=%.3f CI %.3f to %.3f" % (k, len(xs), len(cache), r, bs[25], bs[974]))
    with open(os.path.join(AN, "eg_q7_entries.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["match", "bot_id", "target", "hands", "score", "vpip", "pfr", "rereaise_freq", "fold_to_rereaise", "allin_freq"])
        for e in E: w.writerow([e["mid"][:8], e["bot"][:8], e["target"], e["hands"], e["score"], round(e["vpip"], 3), round(e["pfr"], 3), e["rr"] and round(e["rr"], 3), e["f3"] and round(e["f3"], 3), round(e["allin"], 4)])
    # entries excluded for <300 hands: how many, what scores
    allent = sum(6 for m in M)
    print("entries total", allent, "with >=300 hands", len(E), "; mean score of entries <300 hands:", round(st.mean(f - 10000 for m in M for f in m["fin"].values()) , 0))
    # Q7 with pooled per-bot: partial info
    print("range: vpip", min(e["vpip"] for e in E), max(e["vpip"] for e in E))


if __name__ == "__main__":
    main()
