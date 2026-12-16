"""Q1: busts. Run: .venv/bin/python -m tools.real_analysis.eg_q1"""
import os, sys, csv, statistics as st
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from collections import Counter, defaultdict
from tools.real_analysis.eg_build import build

AN = os.path.join(ROOT, "data", "real_s1", "analysis")


def groups(M):
    g = {"400": [m for m in M if m["target"] == 400], "800": [m for m in M if m["target"] == 800]}
    g["all"] = M
    return g


def bust_events(m):
    """[(hand_num, n_busts)] from the raw alive series; final hand's busts = alive at last hand - nz. None if truncated."""
    if m["truncated"]:
        return None
    hn, ra = m["hn"], m["ra"]
    ev = []
    for a, b in zip(hn, hn[1:]):
        if ra[a] > ra[b]:
            ev.append((a, ra[a] - ra[b]))
    if ra[hn[-1]] > m["nz"]:
        ev.append((hn[-1], ra[hn[-1]] - m["nz"]))
    return ev


def alive_at(m, k):
    """players alive at start of hand_num k; after the match ends, the survivors; None if beyond a truncated log."""
    hn, ra = m["hn"], m["ra"]
    if k > hn[-1]:
        return None if m["truncated"] else m["nz"]
    # last logged hand_num <= k
    j = max(x for x in hn if x <= k)
    return ra[j]


def main():
    M, excl, ed = build()
    G = groups(M)
    rows = []
    out = {}
    for name, ms in G.items():
        n = len(ms)
        nb = Counter(6 - m["nz"] for m in ms)
        entries = n * 6
        zero = sum(1 for m in ms for v in m["fin"].values() if v == 0)
        single = sum(1 for m in ms if m["nz"] == 1)
        out[name] = dict(n=n, busts_dist=dict(sorted(nb.items())), mean_busts=sum(6 - m["nz"] for m in ms) / n,
                         entries=entries, zero=zero, zero_share=zero / entries, single=single, single_share=single / n)
        print(name, out[name])
    # by source
    print("--- by source (all lengths)")
    for src in sorted({m["src"] for m in M}):
        ms = [m for m in M if m["src"] == src]
        nb = Counter(6 - m["nz"] for m in ms)
        zero = sum(1 for m in ms for v in m["fin"].values() if v == 0)
        print(src, len(ms), dict(sorted(nb.items())), "zero share %.3f" % (zero / (6 * len(ms))), "single", sum(m["nz"] == 1 for m in ms), "five busts", nb.get(5, 0),
              Counter(m["target"] for m in ms))
    # colleague check, alikilic set incl. nine-seat file
    ali = [m for m in M if m["src"] == "alikilic1631"]
    print("alikilic six-seat complete:", len(ali), "five busts:", sum(m["nz"] == 1 for m in ali), "zero share", sum(v == 0 for m in ali for v in m["fin"].values()) / (6 * len(ali)))
    # bust events and survival curve
    ev_rows = []
    for m in M:
        ev = bust_events(m)
        if ev is None:
            continue
        for h, k in ev:
            ev_rows.append((m["src"], m["mid"][:8], m["target"], h, k))
    with open(os.path.join(AN, "eg_bust_hand_numbers.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["source", "match", "target", "hand_num", "n_busts_that_hand"]); w.writerows(ev_rows)
    # consistency
    bad = [(m["mid"][:8]) for m in M if not m["truncated"] and sum(k for _, k in bust_events(m)) != 6 - m["nz"]]
    print("bust-events inconsistent with finals:", bad)
    grid = [0, 10, 25, 50, 100, 150, 200, 300, 399, 400, 500, 600, 700, 799]
    surv = []
    for name, ms in G.items():
        for k in grid:
            vals = [alive_at(m, k) for m in ms]
            vals = [v for v in vals if v is not None]
            if k > {"400": 399, "800": 799, "all": 399}[name]:
                continue
            surv.append((name, k, len(vals), round(sum(vals) / len(vals), 2) if vals else "", round(sum(v == 1 for v in vals) / len(vals), 3) if vals else ""))
    with open(os.path.join(AN, "eg_survival_curve.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["group", "hand_num", "n_matches_observed", "mean_players_remaining", "share_single_left"]); w.writerows(surv)
    for r in surv: print(r)
    print("--- by source x length: matches, busts distribution, single survivor, zero share")
    for src in sorted({m["src"] for m in M}):
        for t in (400, 800):
            ms = [m for m in M if m["src"] == src and m["target"] == t]
            if not ms: continue
            nb = Counter(6 - m["nz"] for m in ms)
            print(src, t, len(ms), dict(sorted(nb.items())), "single", sum(m["nz"] == 1 for m in ms), "zero share %.3f" % (sum(v == 0 for m in ms for v in m["fin"].values()) / (6 * len(ms))))
    # bust timing
    hs = sorted(h for _, _, _, h, k in ev_rows for _ in range(k))
    print("bust hand median", st.median(hs), "n busts timed", len(hs))
    for name in ("400", "800"):
        hs = sorted(h for s, mm, t, h, k in ev_rows if str(t) == name for _ in range(k))
        qs = st.quantiles(hs, n=10)
        print(name, "n", len(hs), "median", st.median(hs), "p10", qs[0], "p90", qs[-1])
    # first bust, last bust
    for name in ("400", "800"):
        fb = [bust_events(m)[0][0] for m in G[name] if not m["truncated"] and bust_events(m)]
        print(name, "first bust hand median", st.median(fb), "n", len(fb), "matches with 0 busts", sum(1 for m in G[name] if m["nz"] == 6))
    print("truncated:", sum(m["truncated"] for m in M))


if __name__ == "__main__":
    main()
