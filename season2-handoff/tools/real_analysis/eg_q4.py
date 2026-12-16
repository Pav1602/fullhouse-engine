"""Q4: final score distribution. Run: .venv/bin/python -m tools.real_analysis.eg_q4"""
import os, sys, csv, statistics as st
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from collections import Counter
from tools.real_analysis.eg_build import build
AN = os.path.join(ROOT, "data", "real_s1", "analysis")


def main():
    M, *_ = build()
    edges = list(range(-10000, 55000, 5000))
    def b(x):
        for i in range(len(edges) - 1):
            if edges[i] <= x < edges[i + 1]: return i
        return len(edges) - 2   # +50000 and above (max possible 50000 when all five others bust)
    H = {}
    out = []
    for name, ms in (("400", [m for m in M if m["target"] == 400]), ("800", [m for m in M if m["target"] == 800]), ("all", M)):
        sc = [f - 10000 for m in ms for f in m["fin"].values()]
        c = Counter(b(x) for x in sc)
        H[name] = c
        print(name, "entries", len(sc), "mean %.0f median %.0f" % (st.mean(sc), st.median(sc)), "at -10000: %.3f" % (sum(x == -10000 for x in sc) / len(sc)), "above 0: %.3f" % (sum(x > 0 for x in sc) / len(sc)), ">=+20000: %.3f" % (sum(x >= 20000 for x in sc) / len(sc)))
        shares = []
        for m in ms:
            d = [f - 10000 for f in m["fin"].values()]
            pos = sum(x for x in d if x > 0)
            shares.append((max(d) / pos, max(d), pos, len([x for x in d if x > 0])))
        print("   table winner share of total winnings: mean %.3f median %.3f (min %.2f max %.2f); winner profit mean %.0f; mean # of positive entries %.2f; winner = only positive entry in %d of %d" % (
            st.mean(s[0] for s in shares), st.median(s[0] for s in shares), min(s[0] for s in shares), max(s[0] for s in shares), st.mean(s[1] for s in shares), st.mean(s[3] for s in shares), sum(s[3] == 1 for s in shares), len(shares)))
        # by ending type
        for lab, f in (("single survivor", lambda m: m["nz"] == 1), ("2+ alive at end", lambda m: m["nz"] >= 2)):
            s2 = [m for m in ms if f(m)]
            if s2:
                sh = [max(x - 10000 for x in m["fin"].values()) / sum(x - 10000 for x in m["fin"].values() if x > 10000) for m in s2]
                print("     %s: n=%d winner share mean %.3f" % (lab, len(s2), st.mean(sh)))
    with open(os.path.join(AN, "eg_score_histogram.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["bin_from", "bin_to", "entries_400", "entries_800", "entries_all"])
        for i in range(len(edges) - 1):
            w.writerow([edges[i], edges[i + 1] if i < len(edges) - 2 else "50000 (max)", H["400"][i], H["800"][i], H["all"][i]])
    for i in range(len(edges) - 1):
        print("%7d..%7d  400:%3d 800:%3d all:%3d" % (edges[i], edges[i + 1], H["400"][i], H["800"][i], H["all"][i]))
    # winner of table = distribution of top score
    top = sorted(max(f for f in m["fin"].values()) - 10000 for m in M)
    print("table winner profit: median %.0f p10 %.0f p90 %.0f" % (st.median(top), st.quantiles(top, n=10)[0], st.quantiles(top, n=10)[-1]))


if __name__ == "__main__":
    main()
