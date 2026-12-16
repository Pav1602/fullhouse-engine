"""Atlas analysis. Run from season2-handoff/:  .venv/bin/python results/experiments/atlas/analyze.py
Reads <probe>/matches.jsonl.gz (A arm) and base/matches.jsonl.gz (B arm, shared), pairs them with
bench.compare.analyse, writes summary.json and summary.md next to this file."""
import gzip, json, random, statistics, sys
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[2]))
from bench.compare import analyse

HANDS = 400
TABLES = json.loads((OUT / "table_names.json").read_text())
HOUSE = [0, 1, 2, 3, 4]
FEAT = {"reraise": "probe_reraise"}
ORDER = ["steal", "steal_all", "isolate", "squeeze", "fourbet", "cbet_small", "cbet_big", "barrel", "stab", "raise_bet", "float", "reraise"]


def boot(vals, n=10000, seed=7):
    vals = list(vals); k = len(vals)
    if k < 2:
        return (statistics.fmean(vals) if vals else float("nan"), float("nan"), float("nan"))
    r = random.Random(seed)
    m = sorted(statistics.fmean(vals[r.randrange(k)] for _ in range(k)) for _ in range(n))
    return statistics.fmean(vals), m[int(.025 * n)], m[int(.975 * n) - 1]


def load(name):
    p = OUT / name / "matches.jsonl.gz"
    return [json.loads(l) for l in gzip.open(p, "rt")] if p.exists() else None


def clusters(rep):
    d = defaultdict(list)
    for k, x in rep["paired_match_diffs_chips"].items():
        t, s, r = map(int, k.split("/")); d[(t, s)].append(x)
    return {k: sum(v) / (len(v) * HANDS) for k, v in d.items() if len(v) == 6}


def hero_hands(r):
    h = r["spec"]["tag"]["hero"]; ph = r["per_hand_net"][h]
    if r["final_stacks"].get(h, 0) > 0:
        return len(ph)
    last = max((i for i, x in enumerate(ph) if x != 0), default=-1)
    return last + 1


def classify(resp):
    if not resp:
        return "no_response"
    acts = [a for _, a in resp]
    if any(a in ("raise", "all_in") for a in acts):
        return "raised"
    if any(a in ("call", "check") for a in acts):
        return "called"
    return "all_fold"


def probe_stats(recs, feat, tabs):
    """Per-table and pooled firing / response statistics for one feature from the A-arm records."""
    A = [r for r in recs if r["status"] == "ok" and r["spec"]["tag"]["arm"] == "A" and r["spec"]["tag"]["table"] in tabs]
    hh = sum(hero_hands(r) for r in A)
    fires = sum(r["dbg"].get(r["spec"]["tag"]["hero"], {}).get("counts", {}).get(feat, 0) for r in A)
    rej = sum(r["dbg"].get(r["spec"]["tag"]["hero"], {}).get("counts", {}).get(feat + ".rejected", 0) for r in A)
    err = sum(r["dbg"].get(r["spec"]["tag"]["hero"], {}).get("counts", {}).get(feat + ".error", 0) for r in A)
    pf = sum(r["dbg"].get(r["spec"]["tag"]["hero"], {}).get("counts", {}).get("atlas.parse_fail", 0) for r in A)
    frm = defaultdict(int)
    for r in A:
        for k, v in r["dbg"].get(r["spec"]["tag"]["hero"], {}).get("counts", {}).items():
            if k.startswith(feat + ".from_"):
                frm[k.split(".from_")[1]] += v
    P = [p for r in A for p in r.get("probe", []) if feat in p.get("feats", [])]
    bad = sum(1 for r in A for p in r.get("probe", []) if p.get("bad_align"))
    acts = defaultdict(int)
    for p in P:
        for _, a in p["resp"]:
            acts["raise" if a == "all_in" else a] += 1
    tot = sum(acts.values())
    cls = defaultdict(list)
    for p in P:
        cls[classify(p["resp"])].append(p["net"])
    by_street = {}
    for st in ("preflop", "flop", "turn", "river"):
        q = [p for p in P if p["street"] == st]
        if q:
            ac = defaultdict(int)
            for p in q:
                for _, a in p["resp"]:
                    ac["raise" if a == "all_in" else a] += 1
            t2 = sum(ac.values())
            by_street[st] = {"n": len(q), "per100": 100.0 * len(q) / hh if hh else None,
                             "fold": ac["fold"] / t2 if t2 else None, "net": statistics.fmean(p["net"] for p in q)}
    return {"hero_hands": hh, "fires": fires, "per100": 100.0 * fires / hh if hh else None, "rejected": rej, "errors": err,
            "parse_fail": pf, "bad_align": bad, "from": dict(frm), "n_records": len(P),
            "resp_actions": dict(acts), "fold": acts["fold"] / tot if tot else None,
            "call": (acts["call"] + acts["check"]) / tot if tot else None, "raise": acts["raise"] / tot if tot else None,
            "all_fold_rate": len(cls.get("all_fold", [])) / len(P) if P else None,
            "net_all": statistics.fmean(p["net"] for p in P) if P else None,
            "net_by_resp": {k: [len(v), statistics.fmean(v)] for k, v in sorted(cls.items()) if v},
            "by_street": by_street}


def bust(recs, arm, tabs):
    R = [r for r in recs if r["status"] == "ok" and r["spec"]["tag"]["arm"] == arm and r["spec"]["tag"]["table"] in tabs]
    return sum(r["final_stacks"].get(r["spec"]["tag"]["hero"], 0) == 0 for r in R) / len(R) if R else None


def analyse_probe(name, base):
    A = load(name)
    if A is None:
        return None
    recs = [r for r in A if r["spec"]["tag"]["arm"] == "A"] + base
    rep = analyse(recs, HANDS)
    cl = clusters(rep)
    feat = FEAT.get(name, name)
    out = {"failed": rep["n_failed"], "tables": {}, "clusters": {"%d/%d" % k: v for k, v in cl.items()}}
    for t in range(len(TABLES)):
        s = rep["per_table"].get(t)
        if not s:
            continue
        ps = probe_stats(A, feat, {t})
        out["tables"][TABLES[t]] = {"diff": s["diff_bb100"], "ci": list(s["diff_ci95"]), "A": s["A_bb100"], "B": s["B_bb100"],
                                    "bust_A": bust(A, "A", {t}), "bust_B": bust(base, "B", {t}), **ps}
    ks = [k for k in cl if k[0] in HOUSE]
    out["house"] = {"diff": list(boot([cl[k] for k in ks])), "n": len(ks), **probe_stats(A, feat, set(HOUSE)),
                    "bust_A": bust(A, "A", set(HOUSE)), "bust_B": bust(base, "B", set(HOUSE))}
    out["worst_house_table"] = min((TABLES[t] for t in HOUSE if TABLES[t] in out["tables"]), key=lambda n: out["tables"][n]["diff"], default=None)
    return out


NOTE = OUT.parents[2] / "docs/season2/notes/probe-atlas.md"


def interim(name):
    """Analyse one probe and append its row to the Interim rows section of the note (once)."""
    import datetime
    base = load("base")
    base = [r for r in base if r["spec"]["tag"]["arm"] == "B"]
    r = analyse_probe(name, base)
    r.pop("clusters", None)
    (OUT / name / "summary.json").write_text(json.dumps(r, indent=1))
    f = lambda m: "%.1f [%.1f, %.1f]" % tuple(m)
    pc = lambda x: "-" if x is None else "%.0f%%" % (100 * x)
    h = r["house"]; rf = r["tables"].get("reference_bots")
    pt = "; ".join("%s %s" % (t.replace("one_", ""), f([x["diff"]] + x["ci"])) for t, x in r["tables"].items() if t != "reference_bots")
    row = "| %s | %s | %s | %s | %.1f | %s / %s / %s | %s / %s | %s |" % (
        name, f(h["diff"]), pt, f([rf["diff"]] + rf["ci"]) if rf else "-", h["per100"] or 0, pc(h["fold"]), pc(h["call"]), pc(h["raise"]),
        pc(h["bust_A"]), pc(h["bust_B"]), datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    hdr = ["## Interim rows", "", "BB/100, paired against the unchanged bot, 20 seeds, 6 rotations, 400 hands. Pooled = five develop tables (100 clusters), 95% bootstrap interval.", "",
           "| probe | pooled house diff | per-table diff | reference_bots diff | fires/100h (house) | opp fold / call / raise | bust A / B (house) | written |", "|---|---|---|---|---|---|---|---|"]
    txt = NOTE.read_text() if NOTE.exists() else ""
    if "## Interim rows" not in txt:
        txt = (txt.rstrip("\n") + "\n\n" if txt else "") + "\n".join(hdr) + "\n"
    if "\n| %s |" % name not in txt:
        txt = txt.rstrip("\n") + "\n" + row + "\n"
    NOTE.write_text(txt)
    print(row)


def main():
    if len(sys.argv) > 1:
        return interim(sys.argv[1])
    base = load("base")
    if base is None:
        print("no base"); return
    base = [r for r in base if r["spec"]["tag"]["arm"] == "B"]
    res = {}
    names = ORDER + ["all"]
    for n in names:
        r = analyse_probe(n, base)
        if r:
            res[n] = r
    # combined variant versus the sum of its parts (cluster level, house tables)
    if "all" in res:
        meta = json.loads((OUT / "all" / "meta.json").read_text()) if (OUT / "all" / "meta.json").exists() else {"included": []}
        inc = [n for n in meta["included"] if n in res or n == "reraise"]
        ca = {tuple(map(int, k.split("/"))): v for k, v in res["all"]["clusters"].items()}
        parts = {n: {tuple(map(int, k.split("/"))): v for k, v in res[n]["clusters"].items()} for n in inc if n in res}
        if "reraise" in inc:        # not re-run here: other worker's probe_reraise runs (P1 house tables, R1 reference), seeds 1-20
            tmp = defaultdict(list)
            for fn, fix in (("P1", None), ("R1", 5)):
                rr = json.loads((OUT.parent / "probe_reraise" / fn / "compare.json").read_text())
                for k, x in rr["paired_match_diffs_chips"].items():
                    t, sd, ro = map(int, k.split("/"))
                    if sd <= 20:
                        tmp[(t if fix is None else fix, sd)].append(x)
            parts["reraise"] = {k: sum(v) / (6 * HANDS) for k, v in tmp.items() if len(v) == 6}
        ks = [k for k in ca if k[0] in HOUSE and all(k in parts[n] for n in inc)]
        res["all"]["parts"] = {"included": inc,
                               "sum_of_parts": list(boot([sum(parts[n][k] for n in inc) for k in ks])),
                               "combined": list(boot([ca[k] for k in ks])),
                               "combined_minus_sum": list(boot([ca[k] - sum(parts[n][k] for n in inc) for k in ks])),
                               "sum_without_steal": list(boot([sum(parts[n][k] for n in inc if n != "steal") for k in ks])),
                               "combined_minus_sum_without_steal": list(boot([ca[k] - sum(parts[n][k] for n in inc if n != "steal") for k in ks])),
                               "per_table": {TABLES[t]: {"combined": statistics.fmean(ca[k] for k in ks if k[0] == t),
                                                         "sum": statistics.fmean(sum(parts[n][k] for n in inc) for k in ks if k[0] == t)} for t in HOUSE}}
        if len(TABLES) > 5 and all((5, s) in ca for s in range(1, 21)) and all((5, s) in parts[n] for n in inc for s in range(1, 21)):
            ks5 = [k for k in ca if k[0] == 5]
            res["all"]["parts"]["reference"] = {"sum_of_parts": list(boot([sum(parts[n][k] for n in inc) for k in ks5])),
                                                "combined": list(boot([ca[k] for k in ks5]))}
    for v in res.values():
        v.pop("clusters", None)
    (OUT / "summary.json").write_text(json.dumps(res, indent=1))
    f = lambda m: "%.1f [%.1f, %.1f]" % tuple(m)
    pc = lambda x: "-" if x is None else "%.0f%%" % (100 * x)
    ranked = sorted((n for n in res if n != "all"), key=lambda n: -res[n]["house"]["diff"][0])
    L = ["| probe | house pooled diff BB/100 [95%] | reference_bots diff | fires/100h (house) | opp fold | bust A/B (house) | worst house table |", "|---|---|---|---|---|---|---|"]
    for n in ranked + (["all"] if "all" in res else []):
        r = res[n]; rf = r["tables"].get("reference_bots")
        L.append("| %s | %s | %s | %.1f | %s | %s/%s | %s %.1f |" % (n, f(r["house"]["diff"]), f([rf["diff"]] + rf["ci"]) if rf else "-", r["house"]["per100"] or 0,
                 pc(r["house"]["fold"]), pc(r["house"]["bust_A"]), pc(r["house"]["bust_B"]), r["worst_house_table"], r["tables"][r["worst_house_table"]]["diff"]))
    L += ["", "Per table (diff BB/100 [95%]; fires/100h; opp fold):", "", "| probe | " + " | ".join(TABLES) + " |", "|---|" + "---|" * len(TABLES)]
    for n in ranked + (["all"] if "all" in res else []):
        L.append("| %s | " % n + " | ".join("%s; %.1f; %s" % (f([x["diff"]] + x["ci"]), x["per100"] or 0, pc(x["fold"])) for x in (res[n]["tables"][t] for t in TABLES if t in res[n]["tables"])) + " |")
    L += ["", "Mean net chips per firing (hand result) by opponents' response: n / mean", ""]
    for n in ranked + (["all"] if "all" in res else []):
        r = res[n]["house"]
        L.append("- %s (all %s): %s" % (n, "%.0f" % r["net_all"] if r["net_all"] is not None else "-", "; ".join("%s %d/%.0f" % (k, v[0], v[1]) for k, v in r["net_by_resp"].items())))
        for st, x in r["by_street"].items():
            L.append("    - %s: n %d, %.1f/100h, fold %s, net %.0f" % (st, x["n"], x["per100"], pc(x["fold"]), x["net"]))
    L += ["", "Diagnostics (house): " + "; ".join("%s rej %d err %d parse_fail %d from %s" % (n, res[n]["house"]["rejected"], res[n]["house"]["errors"], res[n]["house"]["parse_fail"], res[n]["house"]["from"]) for n in ranked)]
    if "all" in res and "parts" in res["all"]:
        p = res["all"]["parts"]
        L += ["", "atlas_all vs sum of parts (house, BB/100): included %s; sum %s; combined %s; combined minus sum %s; sum without steal (steal is inside steal_all) %s, combined minus that %s" % (p["included"], f(p["sum_of_parts"]), f(p["combined"]), f(p["combined_minus_sum"]), f(p["sum_without_steal"]), f(p["combined_minus_sum_without_steal"]))]
        L += ["per table combined/sum: " + "; ".join("%s %.1f/%.1f" % (t, x["combined"], x["sum"]) for t, x in p["per_table"].items())]
    (OUT / "summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


main()
