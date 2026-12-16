"""Summarise the probe_reraise runs. Usage (from season2-handoff/): .venv/bin/python results/experiments/probe_reraise/analyze.py
Reads results/experiments/probe_reraise/<P>/{compare.json,matches.jsonl.gz}; writes summary.json and summary.md next to it."""
import gzip, json, math, random, statistics, sys
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
TABLES = json.loads((OUT / "table_names.json").read_text())
SHORT = [t.replace("develop_", "") for t in TABLES]
HANDS = 400
VARS = [v for v in ("P1", "P2", "P3") if (OUT / v / "compare.json").exists()]


def boot(vals, n=10000, seed=1):
    r = random.Random(seed); k = len(vals)
    m = sorted(statistics.fmean(vals[r.randrange(k)] for _ in range(k)) for _ in range(n))
    return statistics.fmean(vals), m[int(.025 * n)], m[int(.975 * n) - 1]


def wilson(k, n):
    if n == 0: return (float("nan"),) * 3
    p = k / n; z = 1.96; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h


def load(v):
    return [json.loads(l) for l in gzip.open(OUT / v / "matches.jsonl.gz", "rt")]


def cluster_diffs(rep):
    """(table, seed) -> mean over rotations of per-match A-B chips / HANDS  (BB/100)."""
    d = defaultdict(list)
    for k, x in rep["paired_match_diffs_chips"].items():
        t, s, r = map(int, k.split("/")); d[(t, s)].append(x)
    return {k: sum(v) / (len(v) * HANDS) for k, v in d.items() if len(v) == 6}


def main():
    res, md = {}, []
    reps = {v: json.loads((OUT / v / "compare.json").read_text()) for v in VARS}
    cd = {v: cluster_diffs(reps[v]) for v in VARS}
    for v in VARS:
        rep, recs = reps[v], load(v)
        R = {"failed": rep["n_failed"], "tables": {}}
        for ti in range(5):
            s = rep["per_table"].get(str(ti)) or rep["per_table"].get(ti)
            ms = [r for r in recs if r["status"] == "ok" and r["spec"]["tag"]["table"] == ti]
            A = [r for r in ms if r["spec"]["tag"]["arm"] == "A"]; B = [r for r in ms if r["spec"]["tag"]["arm"] == "B"]
            def hero(r): return r["spec"]["tag"]["hero"]
            def bust(rs): return sum(r["final_stacks"][hero(r)] == 0 for r in rs) / len(rs)
            def top(rs): return sum(r["final_stacks"][hero(r)] >= max(r["final_stacks"].values()) for r in rs) / len(rs)
            def hp(rs): return sum(r["n_hands_played"] for r in rs)
            Ad = [r for r in A if "dbg" in r]      # a few P3 matches ran without the collector (see note); decisions are unaffected
            fires = sum(r["dbg"].get(hero(r), {}).get("counts", {}).get("probe_reraise", 0) for r in Ad)
            rej = sum(r["dbg"].get(hero(r), {}).get("counts", {}).get("probe_reraise.rejected", 0) for r in Ad)
            R["tables"][SHORT[ti]] = {"diff": s["diff_bb100"], "diff_ci": s["diff_ci95"], "A": s["A_bb100"], "B": s["B_bb100"],
                "bust_A": bust(A), "bust_B": bust(B), "top_A": top(A), "top_B": top(B),
                "fires_per100": 100 * fires / hp(Ad), "hands_played_A": hp(A), "hands_played_B": hp(B), "rejected": rej, "n": len(A)}
        # opponent behaviour from probe records
        P = []
        for r in recs:
            if r["status"] == "ok" and r["spec"]["tag"]["arm"] == "A":
                for p in r.get("probe", []): p["table"] = r["spec"]["tag"]["table"]; p["match"] = r["spec"]["match_id"]; P.append(p)
        R["n_probe"] = len(P)
        def foldrate(ps): k = sum(p["opener_resp"] == "fold" for p in ps); return wilson(k, len(ps))
        def uncontested(p): return all(a == "fold" for _, a in p["responses"])
        R["opener_fold"] = foldrate(P)
        R["opener_fold_by_table"] = {SHORT[t]: foldrate([p for p in P if p["table"] == t]) for t in range(5)}
        R["all_fold"] = wilson(sum(uncontested(p) for p in P), len(P))
        R["opener_resp"] = {a: sum(p["opener_resp"] == a for p in P) for a in ("fold", "call", "raise", "all_in")}
        ratios = [p["our"] / p["open_to"] for p in P if isinstance(p["our"], int) and p["open_to"]]
        R["ratio_quartiles"] = [statistics.quantiles(ratios, n=4)[i] for i in range(3)] if len(ratios) > 3 else None
        bins = defaultdict(list)
        for p in P:
            if isinstance(p["our"], int) and p["open_to"]:
                q = p["our"] / p["open_to"]; bins["<1.7x" if q < 1.7 else ("1.7-2.5x" if q < 2.5 else ">=2.5x")].append(p)
        R["fold_by_ratio"] = {k: [len(x)] + list(foldrate(x)) for k, x in sorted(bins.items())}
        early = [p for p in P if p["hand_num"] < 100]; late = [p for p in P if p["hand_num"] >= 300]
        R["fold_first100"] = [len(early)] + list(foldrate(early)); R["fold_last100"] = [len(late)] + list(foldrate(late))
        # late-minus-early by table (opponent drift), pooled over tables as a difference of rates
        R["fold_drift"] = (R["fold_last100"][1] - R["fold_first100"][1])
        # what goes wrong
        flop = [p for p in P if p["saw_flop"]]; fb = [p for p in P if p["opener_resp"] in ("raise", "all_in")]
        unc = [p for p in P if uncontested(p) and not p["saw_flop"]]
        fold4 = [p for p in fb if p["hero_acted_again"] and not p["saw_flop"]]
        R["outcomes"] = {"n": len(P), "uncontested_win": [len(unc), statistics.fmean(p["net"] for p in unc) if unc else None],
                         "flop_seen": [len(flop), statistics.fmean(p["net"] for p in flop) if flop else None],
                         "flop_showdown": [sum(p["showdown"] for p in flop), statistics.fmean(p["net"] for p in flop if p["showdown"]) if any(p["showdown"] for p in flop) else None],
                         "flop_no_showdown": [sum(not p["showdown"] for p in flop), statistics.fmean(p["net"] for p in flop if not p["showdown"]) if any(not p["showdown"] for p in flop) else None],
                         "opener_4bet": [len(fb), statistics.fmean(p["net"] for p in fb) if fb else None],
                         "fold_to_4bet_preflop": [len(fold4), statistics.fmean(p["net"] for p in fold4) if fold4 else None],
                         "all_probe_mean_net_chips": statistics.fmean(p["net"] for p in P) if P else None,
                         "flop_lost_share": (sum(p["net"] < 0 for p in flop) / len(flop)) if flop else None}
        res[v] = R
    # size / filter comparisons via cluster differences (same B arm in every run)
    def pair(x, y, tabs=None):
        ks = [k for k in cd[x] if k in cd[y] and (tabs is None or k[0] in tabs)]
        return boot([cd[x][k] - cd[y][k] for k in ks]) if ks else None
    cmpr = {}
    for x, y, nm in (("P2", "P1", "size 3x minus min (any hand)"), ("P3", "P1", "top50 minus any (min size)")):
        if x in cd and y in cd:
            cmpr[nm] = {"all": pair(x, y), **{SHORT[t]: pair(x, y, {t}) for t in range(5)}}
    # drift pooled across variants
    out = {"variants": res, "contrasts": cmpr}
    (OUT / "summary.json").write_text(json.dumps(out, indent=1))
    f = lambda x: "%.1f [%.1f, %.1f]" % tuple(x)
    for v in VARS:
        R = res[v]
        md += ["## %s (failed matches %d)" % (v, R["failed"]), "", "| table | diff BB/100 [95%] | A | B | fires/100h | bust A/B | top stack A/B |", "|---|---|---|---|---|---|---|"]
        for t, x in R["tables"].items():
            md.append("| %s | %s | %.1f | %.1f | %.2f | %.3f/%.3f | %.3f/%.3f |" % (t, f([x["diff"]] + list(x["diff_ci"])), x["A"], x["B"], x["fires_per100"], x["bust_A"], x["bust_B"], x["top_A"], x["top_B"]))
        pf = lambda x: "%.3f [%.3f, %.3f]" % tuple(x)
        md += ["", "firings %d; opener fold %s; all fold %s; opener answers %s" % (R["n_probe"], pf(R["opener_fold"]), pf(R["all_fold"]), R["opener_resp"]),
               "opener fold by table: " + "; ".join("%s %.3f" % (k, x[0]) for k, x in R["opener_fold_by_table"].items()),
               "fold by size ratio (n, rate, lo, hi): %s; ratio quartiles %s" % (R["fold_by_ratio"], R["ratio_quartiles"]),
               "fold first 100 hands (n, rate, lo, hi) %s; last 100 (hands 300-399) %s" % (R["fold_first100"], R["fold_last100"]),
               "outcomes (n, mean chips): %s" % json.dumps(R["outcomes"]), ""]
    for k, x in cmpr.items():
        md.append("%s: %s" % (k, {a: (f(b) if b else None) for a, b in x.items()}))
    (OUT / "summary.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


main()
