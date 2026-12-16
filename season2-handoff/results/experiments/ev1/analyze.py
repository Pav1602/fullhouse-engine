"""Analysis of the ev1 runs. Usage (from season2-handoff/):  .venv/bin/python results/experiments/ev1/analyze.py
Reads results/experiments/ev1/{T1,T2,T3}/{compare.json,matches.jsonl.gz} and probe_reraise/P1/matches.jsonl.gz (seeds 1-20, same tables).
Writes results/experiments/ev1/summary.json and prints a markdown summary. No tuning: bars are in the brief."""
import gzip, json, random, statistics, sys
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results" / "experiments" / "ev1"
P1 = ROOT / "results" / "experiments" / "probe_reraise" / "P1" / "matches.jsonl.gz"


def boot(vals, n=10000, seed=12345):
    vals = list(vals); r = random.Random(seed); k = len(vals)
    ms = sorted(statistics.fmean(vals[r.randrange(k)] for _ in range(k)) for _ in range(n))
    return statistics.fmean(vals), ms[int(.025 * n)], ms[int(.975 * n) - 1]


def load(run):
    f = OUT / run / "matches.jsonl.gz"
    return [json.loads(l) for l in gzip.open(f, "rt")]


def hero_hands(rec, hero):
    """hands the hero played: up to and including the hand it busted in, else all hands played."""
    s, n = 10000, 0
    for d in rec["per_hand_net"][hero]:
        n += 1; s += d
        if s <= 0:
            break
    return n


def arm_stats(recs):
    """per arm A: hands, counters, probe rows."""
    tot = defaultdict(float); hands = 0; rows = []; busts = {"A": [0, 0], "B": [0, 0]}
    for r in recs:
        if r["status"] != "ok":
            continue
        t = r["spec"]["tag"]; hero = t["hero"]
        busts[t["arm"]][0] += int(r["final_stacks"][hero] == 0); busts[t["arm"]][1] += 1
        if t["arm"] != "A":
            continue
        hands += hero_hands(r, hero)
        for k, v in r.get("dbg", {}).get(hero, {}).get("counts", {}).items():
            if k.startswith("ev"):
                tot[k] += v
        rows += r.get("probe", [])
    return tot, hands, rows, busts


def summarize(name):
    rep = json.loads((OUT / name / "compare.json").read_text())
    recs = load(name)
    tot, hands, rows, busts = arm_stats(recs)
    fired = [r for r in rows if r["fired"]]
    resp = defaultdict(int)
    for r in fired:
        resp[r["opener_resp"]] += 1
    s = {"overall": rep["overall"], "per_table": rep["per_table"], "n_failed": rep["n_failed"],
         "bust_rate_A": busts["A"][0] / max(1, busts["A"][1]), "bust_rate_B": busts["B"][0] / max(1, busts["B"][1]),
         "hero_hands_A": hands, "counters": dict(tot),
         "opportunities_per_100": 100 * tot["ev.opp"] / hands, "firings_per_100": 100 * tot["ev.fired"] / hands,
         "held_rule": tot["ev.held_rule"], "held_guard": tot["ev.held_guard"],
         "split": {k: {"opp": tot["ev.opp." + k], "fired": tot["ev.fired." + k], "held_rule": tot["ev.held_rule." + k], "held_guard": tot["ev.held_guard." + k]} for k in ("lt5", "ge5")},
         "opener_response_when_fired": dict(resp),
         "opener_fold_rate_when_fired": resp["fold"] / max(1, len(fired)),
         "net_per_firing_chips": statistics.fmean(r["net"] for r in fired) if fired else None,
         "mean_p_fold_at_fire": (tot["ev.fired.p_milli"] / 1000 / tot["ev.fired"]) if tot["ev.fired"] else None,
         "mean_break_even_at_fire": (tot["ev.fired.be_milli"] / 1000 / tot["ev.fired"]) if tot["ev.fired"] else None}
    # fold rate by model data
    for k in ("lt5", "ge5"):
        fr = [r for r in fired if r["lt5"] == (k == "lt5")]
        s["split"][k]["opener_fold_rate"] = sum(r["opener_resp"] == "fold" for r in fr) / len(fr) if fr else None
        s["split"][k]["n_fired_rows"] = len(fr)
    # per table (T3 needs the firing-rate bar per defender table)
    per = defaultdict(lambda: defaultdict(float))
    for r in recs:
        if r["status"] != "ok" or r["spec"]["tag"]["arm"] != "A":
            continue
        t = r["spec"]["tag"]; hero = t["hero"]
        for k, v in r.get("dbg", {}).get(hero, {}).get("counts", {}).items():
            if k.startswith("ev.opp.h") or k.startswith("ev.fired.h") or k in ("ev.opp", "ev.fired"):
                per[t["table"]][k] += v
        per[t["table"]]["hands"] += hero_hands(r, hero)
    s["per_table_rates"] = {}
    for t, c in sorted(per.items()):
        e = c["ev.fired.h1_50"] / c["ev.opp.h1_50"] if c["ev.opp.h1_50"] else None
        l = c["ev.fired.h301_400"] / c["ev.opp.h301_400"] if c["ev.opp.h301_400"] else None
        s["per_table_rates"][t] = {"opp_h1_50": c["ev.opp.h1_50"], "fired_h1_50": c["ev.fired.h1_50"], "rate_h1_50": e,
                                   "opp_h301_400": c["ev.opp.h301_400"], "fired_h301_400": c["ev.fired.h301_400"], "rate_h301_400": l,
                                   "late_over_early": (l / e) if (e and l is not None) else None, "fired_per_100_hands": 100 * c["ev.fired"] / c["hands"]}
    # firing rate by hand range
    hb = {}
    for k in ("h1_50", "h51_300", "h301_400"):
        o, f = tot["ev.opp." + k], tot["ev.fired." + k]
        hb[k] = {"opp": o, "fired": f, "rate": f / o if o else None}
    s["rate_by_hands"] = hb
    return s, recs


def vs_p1(recs_ev):
    """ev1 (arm A) minus P1_debug (arm A of the stored probe run, seeds 1-20, same tables): paired by (table, seed, rot)."""
    p1 = {}
    for l in gzip.open(P1, "rt"):
        r = json.loads(l)
        t = r["spec"]["tag"]
        if r["status"] == "ok" and t["arm"] == "A" and t["seed"] <= 20:
            p1[(t["table"], t["seed"], t["rot"])] = r
    cl = defaultdict(list); mism = 0; n = 0
    for r in recs_ev:
        t = r["spec"]["tag"]
        if r["status"] != "ok" or t["arm"] != "A":
            continue
        k = (t["table"], t["seed"], t["rot"])
        q = p1.get(k)
        if q is None:
            continue
        ids_e = [b for b in r["spec"]["ids"] if b != t["hero"]]; ids_p = [b for b in q["spec"]["ids"] if b != q["spec"]["tag"]["hero"]]
        if ids_e != ids_p or r["spec"]["seed"] != q["spec"]["seed"] or r["spec"]["match_id"] != q["spec"]["match_id"]:
            mism += 1
        n += 1
        cl[(t["table"], t["seed"])].append((r["chip_delta"][t["hero"]] - q["chip_delta"][q["spec"]["tag"]["hero"]]) / 400.0)
    full = [statistics.fmean(v) for v in cl.values() if len(v) == 6]
    m, lo, hi = boot(full)
    return {"clusters": len(full), "matches_paired": n, "spec_mismatches": mism, "diff_bb100": m, "ci95": [lo, hi]}


if __name__ == "__main__":
    S = {}
    runs = [r for r in ("T1", "T2", "T3") if (OUT / r / "matches.jsonl.gz").exists()]
    for r in runs:
        S[r], recs = summarize(r)
        if r == "T1":
            S["T1_vs_P1"] = vs_p1(recs)
    json.dump(S, open(OUT / "summary.json", "w"), indent=1, default=str)
    for r in runs:
        s = S[r]; o = s["overall"]
        print("== %s: A-B %.2f [%.2f, %.2f] BB/100 (A %.1f, B %.1f), clusters %d, failed %d" % (r, o["diff_bb100"], *o["diff_ci95"], o["A_bb100"], o["B_bb100"], o["n_clusters"], s["n_failed"]))
        for t, ps in s["per_table"].items():
            print("   table %s: %.2f [%.2f, %.2f]" % (t, ps["diff_bb100"], *ps["diff_ci95"]))
        print("   bust A %.3f  B %.3f; hero hands %d; opp/100 %.2f; fired/100 %.2f; held rule %d guard %d" % (s["bust_rate_A"], s["bust_rate_B"], s["hero_hands_A"], s["opportunities_per_100"], s["firings_per_100"], s["held_rule"], s["held_guard"]))
        print("   fold rate when fired %.3f (n=%d) %s; mean p at fire %s be %s" % (s["opener_fold_rate_when_fired"], sum(s["opener_response_when_fired"].values()), s["opener_response_when_fired"], s["mean_p_fold_at_fire"], s["mean_break_even_at_fire"]))
        print("   split", json.dumps(s["split"]))
        print("   by hands", json.dumps(s["rate_by_hands"]))
        print("   per table rates", json.dumps(s["per_table_rates"]))
    if "T1_vs_P1" in S:
        print("== T1 ev1 vs P1_debug:", S["T1_vs_P1"])
