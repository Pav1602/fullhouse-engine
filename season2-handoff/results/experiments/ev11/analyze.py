"""Analysis of the ev11 tests T1-T3 (bars fixed in the brief; nothing tuned). Run from season2-handoff/:  .venv/bin/python results/experiments/ev11/analyze.py
Reads results/experiments/ev11/{T1,T2,T3}/{compare.json,matches.jsonl.gz} and the stored probe run probe_reraise/P1 (seeds 1-20, same tables).
Writes summary.json. A = ev11_debug, B = base_flags_off (B arm of the stored ev1 runs, identical specs, reused)."""
import json, statistics, gzip
from collections import defaultdict
from common import *

P1 = EXP / "probe_reraise" / "P1" / "matches.jsonl.gz"


def summarize(name, tabnames):
    rep = json.loads((OUT / name / "compare.json").read_text())
    recs = load_matches(OUT / name / "matches.jsonl.gz")
    tot, hands, rows = defaultdict(float), 0, []
    busts = {"A": [0, 0], "B": [0, 0]}
    per = defaultdict(lambda: defaultdict(float))
    missing = 0
    late = []                          # re-raises per A match after hand 100
    for r in recs:
        if r["status"] != "ok":
            continue
        t = r["spec"]["tag"]
        hero = t["hero"]
        busts[t["arm"]][0] += int(r["final_stacks"][hero] == 0)
        busts[t["arm"]][1] += 1
        if t["arm"] != "A":
            continue
        d = r.get("dbg", {}).get(hero)
        if d is None or d["dbg_replies"] == 0 or "probe" not in r:
            missing += 1
            continue
        h = hero_hands(r, hero)
        hands += h
        per[t["table"]]["hands"] += h
        for k, v in d["counts"].items():
            if k.startswith("ev."):
                tot[k] += v
                per[t["table"]][k] += v
        rr = r["probe"]
        rows += rr
        late.append(sum(1 for x in rr if x["fired"] and x["hand_num"] >= 100))
    fired = [x for x in rows if x["fired"]]

    def foldrate(sel):
        return (sum(1 for x in sel if x.get("opener_resp") == "fold") / len(sel)) if sel else None
    s = {"overall": rep["overall"], "per_table": rep["per_table"], "n_failed": rep["n_failed"], "matches_A_without_counter_record": missing,
         "bust_rate_A": busts["A"][0] / max(1, busts["A"][1]), "bust_rate_B": busts["B"][0] / max(1, busts["B"][1]), "n_matches": busts["A"][1],
         "hero_hands_A": hands,
         "per100": {k: 100 * tot[k] / hands for k in ("ev.lone", "ev.opp", "ev.opp.fold", "ev.opp.call", "ev.held_guard", "ev.held_rule", "ev.fired", "ev.fired.fold",
                                                       "ev.fired.call", "ev.fired.prior", "ev.fired.obs", "ev.fired.fold.prior", "ev.fired.call.prior", "ev.fired.fold.obs", "ev.fired.call.obs")},
         "totals": {k: tot[k] for k in sorted(tot)},
         "opener_fold_rate_when_fired": foldrate(fired), "n_fired_rows": len(fired),
         "opener_fold_rate_fired_fold": foldrate([x for x in fired if x["base"] == "fold"]), "n_fired_fold_rows": sum(1 for x in fired if x["base"] == "fold"),
         "opener_fold_rate_fired_call": foldrate([x for x in fired if x["base"] == "call"]), "n_fired_call_rows": sum(1 for x in fired if x["base"] == "call"),
         "opener_fold_rate_fired_prior_only": foldrate([x for x in fired if x["prior"]]), "n_fired_prior_rows": sum(1 for x in fired if x["prior"]),
         "opener_fold_rate_fired_with_obs": foldrate([x for x in fired if not x["prior"]]),
         "opener_response_when_fired": {k: sum(1 for x in fired if x.get("opener_resp") == k) for k in ("fold", "call", "raise", "all_in", None)},
         "mean_q_at_fire": (tot["ev.fired.p_milli"] / 1000 / tot["ev.fired"]) if tot["ev.fired"] else None,
         "mean_answers_seen_at_fire": (tot["ev.fired.n_obs"] / tot["ev.fired"]) if tot["ev.fired"] else None,
         "net_per_firing_chips": statistics.fmean(x["net"] for x in fired) if fired else None,
         "reraises_per_match_after_hand_100": statistics.fmean(late) if late else None,
         "reraises_per_match_after_hand_100_by_hands": {"mean": statistics.fmean(late) if late else None, "max": max(late) if late else None}}
    s["per_table_rates"] = {t: {"fired_per100": 100 * c["ev.fired"] / c["hands"] if c["hands"] else None, "fired_fold_per100": 100 * c["ev.fired.fold"] / c["hands"] if c["hands"] else None,
                                "fired_call_per100": 100 * c["ev.fired.call"] / c["hands"] if c["hands"] else None, "opp_per100": 100 * c["ev.opp"] / c["hands"] if c["hands"] else None,
                                "opp_h1_50": c["ev.opp.h1_50"], "fired_h1_50": c["ev.fired.h1_50"], "opp_h301_400": c["ev.opp.h301_400"], "fired_h301_400": c["ev.fired.h301_400"]}
                            for t, c in sorted(per.items())}
    return s, recs


def vs_p1(recs_ev):
    """ev11 (arm A) minus the stored probe P1_debug arm A (seeds 1-20, same tables), paired by (table, seed, rotation); cluster = (table, seed)."""
    p1 = {}
    for l in gzip.open(P1, "rt"):
        r = json.loads(l)
        t = r["spec"]["tag"]
        if r["status"] == "ok" and t["arm"] == "A" and t["seed"] <= 20:
            p1[(t["table"], t["seed"], t["rot"])] = r
    cl, mism, n = defaultdict(list), 0, 0
    for r in recs_ev:
        t = r["spec"]["tag"]
        if r["status"] != "ok" or t["arm"] != "A":
            continue
        q = p1.get((t["table"], t["seed"], t["rot"]))
        if q is None:
            continue
        ids_e = [b for b in r["spec"]["ids"] if b != t["hero"]]
        ids_p = [b for b in q["spec"]["ids"] if b != q["spec"]["tag"]["hero"]]
        if ids_e != ids_p or r["spec"]["seed"] != q["spec"]["seed"] or r["spec"]["match_id"] != q["spec"]["match_id"]:
            mism += 1
        n += 1
        cl[(t["table"], t["seed"])].append((r["chip_delta"][t["hero"]] - q["chip_delta"][q["spec"]["tag"]["hero"]]) / 400.0)
    full = [statistics.fmean(v) for v in cl.values() if len(v) == 6]
    m, lo, hi = boot(full)
    return {"clusters": len(full), "matches_paired": n, "spec_mismatches": mism, "diff_bb100": m, "ci95": [lo, hi]}


if __name__ == "__main__":
    S = {}
    for r in ("T1", "T2", "T3"):
        if (OUT / r / "matches.jsonl.gz").exists():
            S[r], recs = summarize(r, None)
            if r == "T1":
                S["T1_vs_P1"] = vs_p1(recs)
    json.dump(S, open(OUT / "summary.json", "w"), indent=1, default=str)
    for r in ("T1", "T2", "T3"):
        if r not in S:
            continue
        s = S[r]
        o = s["overall"]
        print("== %s: A-B %.2f [%.2f, %.2f] BB/100 (A %.1f, B %.1f), clusters %d, failed %d, matches %d, A matches without counter record %d" %
              (r, o["diff_bb100"], *o["diff_ci95"], o["A_bb100"], o["B_bb100"], o["n_clusters"], s["n_failed"], s["n_matches"], s["matches_A_without_counter_record"]))
        for t, ps in s["per_table"].items():
            print("   table %s: %.2f [%.2f, %.2f]" % (t, ps["diff_bb100"], *ps["diff_ci95"]))
        print("   bust A %.3f B %.3f; hero hands %d" % (s["bust_rate_A"], s["bust_rate_B"], s["hero_hands_A"]))
        print("   per100", json.dumps({k: round(v, 3) for k, v in s["per100"].items()}))
        print("   opener fold rate when fired %s (n %d): fold-base %s (n %d), call-base %s (n %d), prior-only %s (n %d), with obs %s" %
              (s["opener_fold_rate_when_fired"], s["n_fired_rows"], s["opener_fold_rate_fired_fold"], s["n_fired_fold_rows"], s["opener_fold_rate_fired_call"], s["n_fired_call_rows"],
               s["opener_fold_rate_fired_prior_only"], s["n_fired_prior_rows"], s["opener_fold_rate_fired_with_obs"]))
        print("   mean q at fire %s, mean answers seen %s, net per firing %s, re-raises per match after hand 100: %s" % (s["mean_q_at_fire"], s["mean_answers_seen_at_fire"], s["net_per_firing_chips"], s["reraises_per_match_after_hand_100_by_hands"]))
        print("   per table", json.dumps(s["per_table_rates"]))
    if "T1_vs_P1" in S:
        print("== T1 ev11 vs P1_debug:", S["T1_vs_P1"])
