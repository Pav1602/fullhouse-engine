"""Analysis of the ev2 tests S1, S2, R1, C1, P1. Run from season2-handoff/:  .venv/bin/python results/experiments/ev2/analyze_ev2.py
Reads results/experiments/ev2/<arm>/matches.jsonl.gz (run_arm.py). Tables (indices of tables_all.json): HOUSE 0-4 (develop_), REF 5, DEF 6-8 (v1.1 re-raise defenders),
BLIND 9-10 (blind_caller x5, blind_raiser x5). Seeds 21-40, 6 rotations, 400 hands. Writes summary.json and prints the numbers.
Bars (fixed in the brief, before any run) are evaluated at the bottom."""
import gzip, json, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from bench.compare import analyse, bootstrap_ci            # noqa: E402

OUT = Path(__file__).resolve().parent
HOUSE, REF, DEF, BLIND = [0, 1, 2, 3, 4], [5], [6, 7, 8], [9, 10]
TNAME = {0: "neutral", 1: "tight", 2: "loose", 3: "aggressive", 4: "mixed", 5: "reference_bots", 6: "defender_call", 7: "defender_raise", 8: "defender_mixed", 9: "blind_caller", 10: "blind_raiser"}
H = 400


def load(arm):
    p = OUT / arm / "matches.jsonl.gz"
    return [json.loads(l) for l in gzip.open(p, "rt")] if p.exists() else None


def sel(recs, tables):
    return [r for r in recs if r["spec"]["tag"]["table"] in tables]


def hero_hands(r, hero):
    s, n = 10000, 0
    for d in r["per_hand_net"][hero]:
        n += 1
        s += d
        if s <= 0:
            break
    return n


def vs_base(arm_recs, base_recs, tables):
    """Paired difference A - base by clusters (table, seed), BB/100, for the given tables; also per table."""
    recs = sel(arm_recs, tables) + sel(base_recs, tables)
    rep = analyse(recs, H)
    return rep


def fmt(s):
    return "%+.1f [%+.1f, %+.1f]" % (s["diff_bb100"], s["diff_ci95"][0], s["diff_ci95"][1])


def paired_arms(x_recs, y_recs, tables):
    """X - Y over the same (table, seed, rotation) matches, cluster = (table, seed)."""
    def chips(recs):
        d = {}
        for r in sel(recs, tables):
            t = r["spec"]["tag"]
            if r["status"] == "ok":
                d[(t["table"], t["seed"], t["rot"])] = r["chip_delta"][t["hero"]]
        return d
    a, b = chips(x_recs), chips(y_recs)
    cl = defaultdict(list)
    for k in a:
        if k in b:
            cl[(k[0], k[1])].append((a[k] - b[k]) / H)
    full = {k: statistics.fmean(v) for k, v in cl.items() if len(v) == 6}
    out = {"overall": bootstrap_ci(list(full.values())), "n_clusters": len(full)}
    out["per_table"] = {t: bootstrap_ci([v for k, v in full.items() if k[0] == t]) for t in sorted({k[0] for k in full})}
    return out


def rung_stats(recs, tables):
    """Counter and row evidence of the A arm on the tables: firings per 100 hero hands per rung, observed fold rates, bust, record confirmation."""
    cnt, hands, rows, missing, n, bust = Counter(), 0, [], 0, 0, 0
    ranges = {"h1_50": [0, 50], "h201_400": [200, 400]}
    rh = Counter()
    for r in sel(recs, tables):
        if r["status"] != "ok":
            continue
        t = r["spec"]["tag"]
        hero = t["hero"]
        n += 1
        bust += int(r["final_stacks"][hero] == 0)
        d = r.get("dbg", {}).get(hero)
        if d is None or d.get("dbg_replies", 0) == 0 or "probe" not in r:
            missing += 1
            continue
        hh = hero_hands(r, hero)
        hands += hh
        for k, (lo, hi) in ranges.items():
            rh[k] += max(0, min(hh, hi) - lo)
        for k, v in d["counts"].items():
            if k.startswith(("ev.", "evs.")):
                cnt[k] += v
        rows += [dict(x, _tbl=t["table"]) for x in r["probe"]]
    pc = lambda k: 100.0 * cnt[k] / hands if hands else None
    steal = [x for x in rows if x.get("kind") == "steal"]
    sf = [x for x in steal if x["fired"]]
    # observed responses to the steal, players before any re-raise
    nresp = nfold = 0
    for x in sf:
        for b, a in x.get("resp", []):
            if a is None:
                break
            nresp += 1
            nfold += a == "fold"
            if a in ("raise", "all_in"):
                break
    rr = [x for x in rows if x.get("kind") != "steal"]
    rf = [x for x in rr if x.get("fired")]
    fr = lambda sel_: (sum(1 for x in sel_ if x.get("opener_resp") == "fold") / len(sel_)) if sel_ else None
    srate = {}
    for k, (lo, hi) in ranges.items():
        c = sum(1 for x in sf if lo <= x["hand_num"] < hi)
        o = sum(1 for x in steal if x["opp"] and lo <= x["hand_num"] < hi)
        fi = sum(1 for x in steal if lo <= x["hand_num"] < hi)
        srate[k] = {"fired": c, "hero_hands": rh[k], "per100": 100.0 * c / rh[k] if rh[k] else None,
                    "opportunities": o, "opportunities_per100": 100.0 * o / rh[k] if rh[k] else None, "first_in_decisions": fi, "fired_share_of_opportunities": c / o if o else None}
    return {
        "matches": n, "matches_without_counter_or_probe_record": missing, "hero_hands": hands, "bust_rate": bust / n if n else None,
        "rung1_per100": {"opp": pc("ev.opp"), "fired": pc("ev.fired"), "fired_fold": pc("ev.fired.fold"), "fired_call": pc("ev.fired.call"),
                         "opp_fold": pc("ev.opp.fold"), "opp_call": pc("ev.opp.call"), "base_raise_lone": pc("ev.base.raise"), "sp_prior_used": pc("ev.sp_prior")},
        "rung1_opener_fold_rate_when_fired": fr(rf), "rung1_fired_rows": len(rf),
        "rung1_fold_rate_fold_base": fr([x for x in rf if x["base"] == "fold"]), "rung1_fold_rate_call_base": fr([x for x in rf if x["base"] == "call"]),
        "rung1_mean_q_at_fire": cnt["ev.fired.p_milli"] / 1000 / cnt["ev.fired"] if cnt["ev.fired"] else None,
        "steal_per100": {"first_in": pc("evs.first_in"), "base_fold": pc("evs.base.fold"), "base_raise": pc("evs.base.raise"), "base_call": pc("evs.base.call"),
                         "opp": pc("evs.opp"), "fired": pc("evs.fired"), "fired_by_base_fold": pc("evs.fired"), "held_guard": pc("evs.held_guard"), "held_short": pc("evs.held_short"),
                         "held_rule": pc("evs.held_rule"), "no_model": pc("evs.no_model")},
        "steal_base_call_total": cnt["evs.base.call"], "steal_fired_total": cnt["evs.fired"],
        "steal_mean_Q_at_fire": cnt["evs.fired.q_milli"] / 1000 / cnt["evs.fired"] if cnt["evs.fired"] else None,
        "steal_mean_answers_seen_per_responder": cnt["evs.fired.n_obs"] / cnt["evs.fired.n_resp"] if cnt["evs.fired.n_resp"] else None,
        "steal_responder_fold_rate_when_fired": nfold / nresp if nresp else None, "steal_responders_counted": nresp,
        "steal_all_fold_rate_when_fired": (sum(1 for x in sf if x.get("all_fold")) / len(sf)) if sf else None, "steal_fired_rows": len(sf),
        "steal_rate_by_hand_range": srate,
        "steal_net_per_firing_chips": statistics.fmean(x["net"] for x in sf) if sf else None,
        "steal_fired_by_rank": {k.split("rank")[1]: cnt[k] for k in cnt if k.startswith("evs.fired.rank")},
        "min_hand_num_in_rows": min((x["hand_num"] for x in steal), default=None),
    }


def bust_base(base_recs, tables):
    n = b = 0
    for r in sel(base_recs, tables):
        if r["status"] == "ok":
            t = r["spec"]["tag"]
            n += 1
            b += int(r["final_stacks"][t["hero"]] == 0)
    return b / n if n else None


def main():
    base = load("base")
    arms = {k: load(k) for k in ("steal", "crude", "r12", "r11", "ev2", "ev2sp")}
    S = {}
    ok = lambda v: "PASS" if v else "FAIL"

    def block(arm, groups, key):
        recs = arms[arm]
        if recs is None:
            return
        res = {}
        for gname, tabs in groups.items():
            rep = vs_base(recs, base, tabs)
            res[gname] = {"overall": rep["overall"], "per_table": rep["per_table"], "n_failed": rep["n_failed"], "worst_table": rep["worst_table"]}
            res[gname]["rung"] = rung_stats(recs, tabs)
            res[gname]["bust_base"] = bust_base(base, tabs)
        S[key] = res

    block("steal", {"house": HOUSE, "ref": REF, "blind": BLIND}, "S")
    block("r12", {"house": HOUSE, "ref": REF, "def": DEF}, "R12")
    block("r11", {"house": HOUSE, "ref": REF, "def": DEF}, "R11")
    block("ev2", {"house": HOUSE, "ref": REF, "spar": DEF + BLIND}, "C1")
    block("ev2sp", {"house": HOUSE, "ref": REF, "spar": DEF + BLIND}, "C1sp")
    if arms["steal"] and arms["crude"]:
        S["S1_vs_crude"] = {"house": paired_arms(arms["steal"], arms["crude"], HOUSE), "ref": paired_arms(arms["steal"], arms["crude"], REF)}
    if arms["ev2"] and arms["ev2sp"]:
        S["P1"] = paired_arms(arms["ev2sp"], arms["ev2"], HOUSE + REF + DEF + BLIND)
    if arms["crude"]:
        S["crude_vs_base"] = {g: {"overall": vs_base(arms["crude"], base, t)["overall"]} for g, t in {"house": HOUSE, "ref": REF}.items()}
    json.dump(S, open(OUT / "summary.json", "w"), indent=1, default=str)

    # ---- print
    d = lambda o: "%+.1f [%+.1f, %+.1f]" % (o["diff_bb100"], o["diff_ci95"][0], o["diff_ci95"][1])
    tup = lambda t: "%+.1f [%+.1f, %+.1f]" % t
    L = []
    if "S" in S:
        s = S["S"]
        h, r = s["house"]["overall"], s["ref"]["overall"]
        L.append("S1 steal alone: house %s (A %.1f B %.1f); ref %s" % (d(h), h["A_bb100"], h["B_bb100"], d(r)))
        L.append("   per table: " + ", ".join("%s %s" % (TNAME[int(t)], d(v)) for t, v in s["house"]["per_table"].items()))
        if "S1_vs_crude" in S:
            L.append("   vs crude (steal - crude): house %s ref %s" % (tup(S["S1_vs_crude"]["house"]["overall"]), tup(S["S1_vs_crude"]["ref"]["overall"])))
        s1 = (h["diff_bb100"] >= 8 and h["diff_ci95"][0] > 4 and r["diff_bb100"] >= 20 and r["diff_ci95"][0] > 12)
        if "S1_vs_crude" in S:
            s1 = s1 and S["S1_vs_crude"]["house"]["overall"][0] >= -3 and S["S1_vs_crude"]["ref"]["overall"][0] >= -3
        L.append("   S1 %s" % ok(s1))
        bl = s["blind"]
        L.append("S2 blind tables: " + ", ".join("%s %s" % (TNAME[int(t)], d(v)) for t, v in bl["per_table"].items()))
        s2 = True
        for t in ("9", "10"):
            rr = bl["rung"]
        # steals per 100 hands by hand range, per table
        for t in BLIND:
            st = rung_stats(arms["steal"], [t])
            e, l = st["steal_rate_by_hand_range"]["h1_50"], st["steal_rate_by_hand_range"]["h201_400"]
            L.append("   %s: steals per 100 hero hands: hands 1-50 %s (n %d of %d hero hands), hands 201-400 %s (n %d of %d hero hands), bust %s; opportunities per 100: %s / %s; fired share of opportunities %s / %s" % (
                TNAME[t], None if e["per100"] is None else round(e["per100"], 2), e["fired"], e["hero_hands"], None if l["per100"] is None else round(l["per100"], 2), l["fired"], l["hero_hands"], round(st["bust_rate"], 3),
                None if e["opportunities_per100"] is None else round(e["opportunities_per100"], 2), None if l["opportunities_per100"] is None else round(l["opportunities_per100"], 2),
                None if e["fired_share_of_opportunities"] is None else round(e["fired_share_of_opportunities"], 2), None if l["fired_share_of_opportunities"] is None else round(l["fired_share_of_opportunities"], 2)))
            third = (e["per100"] is not None and l["per100"] is not None and l["per100"] < e["per100"] / 3)
            s2 = s2 and third and S["S"]["blind"]["per_table"][str(t) if str(t) in S["S"]["blind"]["per_table"] else t]["diff_bb100"] >= -3.75
        L.append("   S2 %s" % ok(s2))
    if "R12" in S:
        s = S["R12"]
        h, r = s["house"]["overall"], s["ref"]["overall"]
        L.append("R1 v1.2: house %s; ref %s; defenders " % (d(h), d(r)) + ", ".join("%s %s" % (TNAME[int(t)], d(v)) for t, v in s["def"]["per_table"].items()))
        r1 = h["diff_bb100"] >= 45 and h["diff_ci95"][0] > 38 and r["diff_bb100"] >= -6 and all(v["diff_bb100"] >= -3.75 for v in s["def"]["per_table"].values())
        L.append("   R1 %s" % ok(r1))
        if "R11" in S:
            s = S["R11"]
            L.append("   v1.1 same seeds: house %s; ref %s; defenders " % (d(s["house"]["overall"]), d(s["ref"]["overall"])) + ", ".join("%s %s" % (TNAME[int(t)], d(v)) for t, v in s["def"]["per_table"].items()))
    if "C1" in S:
        s = S["C1"]
        h, r = s["house"]["overall"], s["ref"]["overall"]
        L.append("C1 ev2: house %s; ref %s; sparring " % (d(h), d(r)) + ", ".join("%s %s" % (TNAME[int(t)], d(v)) for t, v in s["spar"]["per_table"].items()))
        if "S" in S and "R12" in S:
            L.append("   sum of single-rung gains: house %.1f (steal %.1f + r1.2 %.1f); ref %.1f (steal %.1f + r1.2 %.1f)" % (
                S["S"]["house"]["overall"]["diff_bb100"] + S["R12"]["house"]["overall"]["diff_bb100"], S["S"]["house"]["overall"]["diff_bb100"], S["R12"]["house"]["overall"]["diff_bb100"],
                S["S"]["ref"]["overall"]["diff_bb100"] + S["R12"]["ref"]["overall"]["diff_bb100"], S["S"]["ref"]["overall"]["diff_bb100"], S["R12"]["ref"]["overall"]["diff_bb100"]))
        c1 = h["diff_bb100"] >= 55 and h["diff_ci95"][0] > 45 and r["diff_bb100"] >= 15 and r["diff_ci95"][0] > 8 and all(v["diff_bb100"] >= -5 for v in s["spar"]["per_table"].values())
        L.append("   C1 %s" % ok(c1))
    if "P1" in S:
        p = S["P1"]
        L.append("P1 ev2+sp - ev2 (info): overall %s; per table " % tup(p["overall"]) + ", ".join("%s %s" % (TNAME[t], tup(v)) for t, v in p["per_table"].items()))
    print("\n".join(L))
    (OUT / "verdicts.txt").write_text("\n".join(L) + "\n")


main()
