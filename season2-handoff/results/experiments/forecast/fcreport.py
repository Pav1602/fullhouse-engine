"""Hero report for Parts 2 and 4. python fcreport.py PART RUN_EV3G RUN_BASE OUT.md   (records from results/runs/<run>/matches.jsonl)"""
import json, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(S2))
from bench.scorecard import boot
H = 400
def load(run):
    best = {}
    p = S2 / "results/runs" / run / "matches.jsonl"
    for l in p.read_text().splitlines():
        r = json.loads(l); t = r["spec"]["tag"]; k = (t["seed"], t["rot"])
        if k not in best or (r["status"] == "ok" and best[k]["status"] != "ok"): best[k] = r
    return best
def opp_err(r): return any(v for b, v in (r.get("bot_errors") or {}).items() if b != "hero")
def okm(r): return r["status"] == "ok" and not opp_err(r)
def hc(r): return r["chip_delta"]["hero"]
def full(D):
    d = defaultdict(dict)
    for (s, k), r in D.items():
        if okm(r):
            assert sum(r["chip_delta"].values()) == 0; d[s][k] = r
    return {s: v for s, v in d.items() if len(v) == 6}
def fmt(t): return "%+.1f [%+.1f, %+.1f]" % t
def level(F): return boot([statistics.fmean(hc(r) for r in v.values()) / H for v in F.values()])
def bust(F):
    ms = [r for v in F.values() for r in v.values()]; return sum(1 for r in ms if r["final_stacks"].get("hero", 0) == 0) / len(ms)
def hero_hands(r):
    s, n = 10000, 0
    for x in r["per_hand_net"]["hero"]:
        n += 1; s += x
        if s <= 0: break
    return n
def counters(F):
    c, hh = Counter(), 0
    for v in F.values():
        for r in v.values():
            x = (r.get("dbg") or {}).get("hero")
            if x and x.get("dbg_replies"):
                hh += hero_hands(r)
                for k, n in x["counts"].items(): c[k] += n
    return c, hh
def rows(F): return [x for v in F.values() for r in v.values() for x in (r.get("probe") or [])]
def pc(x): return "-" if x is None else "%.0f%%" % (100 * x)
def out_md(part, A, B, path):
    FA, FB = full(A), full(B); common = sorted(set(FA) & set(FB))
    FA = {s: FA[s] for s in common}; FB = {s: FB[s] for s in common}
    L = ["### %s: %d seeds with all six rotations in both arms (of %d)" % (part, len(common), len({s for s, _ in A}))]
    dif = boot([statistics.fmean(hc(FA[s][k]) - hc(FB[s][k]) for k in range(6)) / H for s in common])
    allr = list(A.values()) + list(B.values())
    nerr = sum(1 for r in allr if r["status"] == "ok" and any(v for v in (r.get("bot_errors") or {}).values())); nfail = sum(1 for r in allr if not okm(r))
    herr = sum(len((r.get("bot_errors") or {}).get("hero", [])) for r in allr if r["status"] == "ok")
    worst = max((r.get("host_decision") or {}).get("hero", {}).get("max_s", 0) for r in allr if r["status"] == "ok")
    L += ["", "| arm | level BB/100 [95% over seeds] | bust rate |", "|---|---|---|", "| ev3g | %s | %.3f |" % (fmt(level(FA)), bust(FA)), "| base (ev2g) | %s | %.3f |" % (fmt(level(FB)), bust(FB)),
          "| ev3g - base (paired) | %s | |" % fmt(dif), "",
          "Matches %d, failed (not ok or opponent load error) %d, matches with any bot_errors entry at any seat %d (hero entries %d), hero worst host decision %.3f s." % (len(allr), nfail, nerr, herr, worst), ""]
    byb = Counter()
    for r in allr:
        for b, v in (r.get("bot_errors") or {}).items():
            if v: byb[b] += len(v)
    L.append("Errors by bot: %s" % (dict(byb) or "none"))
    c, hh = counters(FA); R = rows(FA)
    c2, hh2 = counters(FB)
    p = lambda k: "%.2f" % (100.0 * c[k] / hh) if hh else "-"
    rf = [x for x in R if x.get("kind") is None and x.get("fired")]
    stf = [x for x in R if x.get("kind") == "steal" and x.get("fired") and x.get("resp")]
    n = f = 0
    for x in stf:
        for b, a in x["resp"]:
            if a is None: break
            n += 1; f += a == "fold"
            if a in ("raise", "all_in"): break
    rb = [x for x in R if x.get("kind") == "rr4" and x.get("fired") and x.get("x_resp") is not None]
    trig = [x for x in R if x.get("kind") == "rr4"]
    L += ["", "Counters per 100 hero hands (ev3g; base fires %.2f / %.2f / %.2f for re-raise / steal / re-raise back):" % tuple(100.0 * c2[k] / hh2 for k in ("ev.fired", "evs.fired", "ev4.fired")),
          "", "| rung | fires /100 | rows | opponents' answer |", "|---|---|---|---|",
          "| re-raise (`ev.fired`) | %s | %d | opener folds %s |" % (p("ev.fired"), len(rf), pc(sum(1 for x in rf if x.get("opener_resp") == "fold") / len(rf)) if rf else "-"),
          "| steal (`evs.fired`) | %s | %d | responders fold %s, all fold %s |" % (p("evs.fired"), len(stf), pc(f / n) if n else "-", pc(sum(1 for x in stf if x.get("all_fold")) / len(stf)) if stf else "-"),
          "| re-raise back (`ev4.fired`) | %s | %d | re-raised opponent folds %s |" % (p("ev4.fired"), len(rb), pc(sum(1 for x in rb if x["x_resp"] == "fold") / len(rb)) if rb else "-"), "",
          "Opponents' re-raises of our opens (`ev4.trig`, ev3g): %s per 100 hero hands (%d rows); ev3g's final action was fold in %s of them; the base logic alone would have folded in %s." % (p("ev4.trig"), len(trig), pc(sum(1 for x in trig if x["our"] == "fold") / len(trig)) if trig else "-", pc(sum(1 for x in trig if x.get("base") == "fold") / len(trig)) if trig else "-"), ""]
    # opponents' own results, hero with/without each bot
    own = {"ev3g": defaultdict(list), "base": defaultdict(list)}; wi = {"ev3g": defaultdict(list), "base": defaultdict(list)}; wo = {"ev3g": defaultdict(list), "base": defaultdict(list)}
    bots = set()
    for nm, F in (("ev3g", FA), ("base", FB)):
        for v in F.values():
            for r in v.values():
                names = [b for b in r["chip_delta"] if b != "hero"]; bots.update(names)
                for b in names: own[nm][b].append(r["chip_delta"][b] / H)
    for nm, F in (("ev3g", FA), ("base", FB)):
        for v in F.values():
            for r in v.values():
                names = {b for b in r["chip_delta"] if b != "hero"}
                for b in bots: (wi if b in names else wo)[nm][b].append(hc(r) / H)
    m = lambda x: "%+.1f (%d)" % (statistics.fmean(x), len(x)) if x else "-"
    L += ["| bot | its own mean BB/100 vs ev3g (matches) | vs base | ev3g mean with the bot (matches) | without | base mean with | without |", "|---|---|---|---|---|---|---|"]
    for b in sorted(bots):
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (b, m(own["ev3g"][b]), m(own["base"][b]), m(wi["ev3g"][b]), m(wo["ev3g"][b]), m(wi["base"][b]), m(wo["base"][b])))
    Path(path).write_text("\n".join(L) + "\n"); print("\n".join(L))
if __name__ == "__main__":
    out_md(sys.argv[1], load(sys.argv[2]), load(sys.argv[3]), sys.argv[4])
