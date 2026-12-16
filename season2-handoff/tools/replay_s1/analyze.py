"""Summarise a replay.py output. Usage: python3 analyze.py out.json [--list-diff]"""
import json
import sys
from collections import Counter


def cls(real, rep):
    if real == rep:
        return "exact"
    if real[0] == rep[0]:
        return "action_only"
    return "action_differs"


def cause(d, which):
    real, rep = d["real"], d[which]
    c = cls(real, rep)
    if c != "action_differs":
        return c
    if real[0] == "fold" and d["can_check"]:
        return "real_fold_when_check_free(timeout/exception signature)"
    return "real_%s_vs_replay_%s" % (real[0], rep[0])


def main(path, list_diff=False):
    js = json.load(open(path))
    D = [d for d in js["decisions"] if d["known"]]
    n = len(D)
    print("decisions compared:", n)
    for w in ("A", "B"):
        c = Counter(cls(d["real"], d[w]) for d in D)
        print("%s: exact %d (%.2f%%)  action-only %d  action-differs %d  | action match %.2f%%" % (
            w, c["exact"], 100 * c["exact"] / n, c["action_only"], c["action_differs"],
            100 * (c["exact"] + c["action_only"]) / n))
        cc = Counter(cause(d, w) for d in D if cls(d["real"], d[w]) != "exact")
        for k, v in cc.most_common():
            print("    ", k, v)
        bs = Counter(d["street"] for d in D if cls(d["real"], d[w]) != "exact")
        print("     by street:", dict(bs))
    diff = [d for d in D if d["A"] != d["B"]]
    print("A != B (validated):", len(diff))
    both = Counter()
    for d in diff:
        ma, mb = d["A"] == d["real"], d["B"] == d["real"]
        both["A matches real" if ma and not mb else "B matches real" if mb and not ma else "neither matches"] += 1
    print("  of which:", dict(both))
    if "A_rng_sensitive" in D[0]:
        rs = [d for d in D if d["A_rng_sensitive"]]
        print("rng-sensitive decisions:", len(rs), " exact(A) among them: %d" % sum(d["A"] == d["real"] for d in rs),
              " exact(A) among rng-insensitive: %d/%d" % (sum(d["A"] == d["real"] for d in D if not d["A_rng_sensitive"]),
                                                          n - len(rs)))
    print("A!=B decisions: %d matches, %d distinct hands; streets %s" % (
        len({d["match"] for d in diff}), len({(d["match"], d["hand"]) for d in diff}), dict(Counter(d["street"] for d in diff))))
    print("A!=B kinds:", dict(Counter("same action, other size" if d["A"][0] == d["B"][0] else "%s/%s" % (d["A"][0], d["B"][0]) for d in diff)))
    for bot in sorted({d["bot"] for d in D}):
        sub = [d for d in D if d["bot"] == bot]
        print("  %-9s decisions %d  A exact %d  B exact %d  A!=B %d  matches %d" % (
            bot, len(sub), sum(d["A"] == d["real"] for d in sub), sum(d["B"] == d["real"] for d in sub),
            sum(d["A"] != d["B"] for d in sub), len({d["match"] for d in sub})))
    print("matches used:", len({d["match"] for d in D}), " hands with a compared decision:", len({(d["match"], d["hand"], d["bot"]) for d in D}))
    ts = sorted(d["tA"] for d in D)
    print("decide() wall time A: median %.3fs  p99 %.3fs  max %.3fs  (>1.0s: %d)" % (
        ts[n // 2], ts[int(n * .99)], ts[-1], sum(t > 1.0 for t in ts)))
    if list_diff:
        for d in diff:
            print(d["match"][:8], "h%d" % d["hand"], d["street"], "real", d["real"], "A", d["A"], "B", d["B"])


if __name__ == "__main__":
    main(sys.argv[1], "--list-diff" in sys.argv)
