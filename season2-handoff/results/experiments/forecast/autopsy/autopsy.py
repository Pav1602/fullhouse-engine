"""Forecast autopsy of ev3g (and ev2g 'base'). Reads only the stored match records (no new matches).
  nice -n 19 .venv/bin/python results/experiments/forecast/autopsy/autopsy.py   (from season2-handoff)
Writes autopsy/out_q1.md ... out_q5.md. Records hold per-hand net per bot, plus host-side probe rows for the three preflop rungs
(hand_num, our action, opponent answer, saw_flop, hero net). They hold no cards, streets, action logs or per-decision equity.
Stack at hand start = 10000 + cumulative per_hand_net (checked against final_stacks); a bot is dealt in while that is > 0."""
import gzip, json, random, statistics, sys
from collections import defaultdict, Counter
from pathlib import Path
HERE = Path(__file__).resolve().parent
R = HERE.parent
BB = 100.0
ARMS = [("fp2", "ev3g"), ("fp2", "base"), ("fp4", "ev3g"), ("fp4", "base")]
BANDS = [("<=10", 0, 10), ("10-20", 10, 20), ("20-40", 20, 40), ("40-100", 40, 100), ("100-200", 100, 200), (">200", 200, 1e9)]
def band(bb, merge=False):
    for n, lo, hi in BANDS:
        if lo < bb <= hi or (lo == 0 and bb <= hi):
            return ">100" if merge and n in ("100-200", ">200") else n
BAND_N = [b[0] for b in BANDS]

def load(f, a):
    out = []
    for l in gzip.open(R / ("%s_%s" % (f, a)) / "matches.jsonl.gz", "rt"):
        r = json.loads(l); assert r["status"] == "ok"
        ids = r["spec"]["ids"]; H = r["n_hands_played"]
        net = {b: r["per_hand_net"][b][:H] for b in ids}
        st = {}
        for b in ids:
            s, v = 10000, []
            for x in net[b]: v.append(s); s += x
            assert s == r["final_stacks"][b]; st[b] = v
        dealt = [[b for b in ids if st[b][h] > 0] for h in range(H)]
        hh = sum(1 for h in range(H) if st["hero"][h] > 0)
        rows = defaultdict(list)
        for p in r["probe"]: rows[p["hand_num"]].append(p)
        out.append(dict(seed=r["spec"]["seed"], rot=r["spec"]["tag"]["rot"], ids=ids, H=H, net=net, st=st, dealt=dealt, hh=hh, rows=rows, final=r["final_stacks"]))
    return out

def attribute(m, h):
    """hero's net in hand h split over the opponents with the opposite sign; returns ({opp: chips}, unique_counterparty)"""
    hn = m["net"]["hero"][h]
    if hn == 0: return {}, True
    opp = {b: m["net"][b][h] for b in m["dealt"][h] if b != "hero"}
    S = {b: abs(v) for b, v in opp.items() if v * hn < 0}
    T = sum(S.values())
    if T == 0: return {}, True
    return {b: hn * w / T for b, w in S.items()}, len(S) == 1

def seedboot(by_seed, n=400):
    """by_seed: {seed: (chips, hands)}; ratio estimator *100/BB with a seed bootstrap interval"""
    ks = list(by_seed); rnd = random.Random(7)
    def est(sel): 
        c = sum(by_seed[k][0] for k in sel); hh = sum(by_seed[k][1] for k in sel); return 100.0 * c / BB / hh if hh else 0.0
    pt = est(ks); bs = sorted(est([rnd.choice(ks) for _ in ks]) for _ in range(n))
    return pt, bs[int(.025 * n)], bs[int(.975 * n)]
def fmt(t): return "%+.1f [%+.1f,%+.1f]" % t

def q1(M, tag):
    L = ["#### Q1 %s" % tag]
    hero_h = sum(m["hh"] for m in M); sched = 400 * len(M)
    tot = sum(m["net"]["hero"][h] for m in M for h in range(m["H"]))
    L.append("hero: %d matches, %d hero hands, net %+.1f BB/100 own hands, %+.1f BB/100 scheduled hands" % (len(M), hero_h, 100 * tot / BB / hero_h, 100 * tot / BB / sched))
    flow = defaultdict(lambda: defaultdict(float)); together = Counter(); uniq = defaultdict(float); allabs = defaultdict(float)
    cover = Counter(); bybig = defaultdict(lambda: defaultdict(float)); seedflow = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
    for m in M:
        for h in range(m["H"]):
            if m["st"]["hero"][h] <= 0: continue
            rows = m["rows"].get(h, [])
            ph = "flop" if any(p["saw_flop"] for p in rows) else ("pre" if rows else "unflagged")
            at, un = attribute(m, h)
            for b in m["dealt"][h]:
                if b == "hero": continue
                together[b] += 1; seedflow[b][m["seed"]][1] += 1
            for b, v in at.items():
                flow[b][ph] += v; flow[b]["all"] += v; seedflow[b][m["seed"]][0] += v
                allabs[b] += abs(v)
                if un: uniq[b] += abs(v)
                big = abs(m["net"]["hero"][h]) >= 20 * BB
                bybig[b]["big_loss" if (v < 0 and big) else "big_win" if (v > 0 and big) else "small"] += v
            cover[ph] += 1 if m["net"]["hero"][h] != 0 else 0
    L.append("hero hands with nonzero net by pot class (pre = a probe row exists and no row saw a flop; flop = a row saw a flop; unflagged = no probe row, street unknown): %s" % dict(cover))
    L += ["", "| opponent | hero hands together | net BB/100 together [seed 95%] | contribution to BB/100 of scheduled hands | pre | flop | unflagged | big losses (>=20BB) | big wins | other | share of attributed chips with a unique counterparty |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for b in sorted(flow, key=lambda b: flow[b]["all"]):
        n = together[b]; f = lambda k: "%+.1f" % (100 * flow[b][k] / BB / n)
        t = seedboot({s: tuple(v) for s, v in seedflow[b].items()})
        L.append("| %s | %d | %s | %+.1f | %s | %s | %s | %s | %s | %s | %.0f%% |" % (b, n, fmt(t), 100 * flow[b]["all"] / BB / sched, f("pre"), f("flop"), f("unflagged"), "%+.1f" % (100 * bybig[b]["big_loss"] / BB / n), "%+.1f" % (100 * bybig[b]["big_win"] / BB / n), "%+.1f" % (100 * bybig[b]["small"] / BB / n), 100 * uniq[b] / allabs[b] if allabs[b] else 0))
    L.append("(attribution: each hand's hero net is spread over the opponents with the opposite sign in proportion to their size; sums to the hero total only over all opponents, per-opponent BB/100 uses hands together)")
    return L

def is_raise(x): return x in ("raise", "all_in")
def steal_ans(p):
    resp = [(b, a) for b, a in (p.get("resp") or []) if a is not None]
    rs = [b for b, a in resp if is_raise(a)]; cs = [b for b, a in resp if a == "call"]
    if rs: return "raised", rs[0]
    if cs: return "called", cs[0]
    return "all fold", "(none)"
def q2(M, tag, arm):
    L = ["#### Q2 %s" % tag]
    hh = sum(m["hh"] for m in M)
    rungs = {"re-raise": [], "steal": [], "re-raise back": []}; trig = []
    for m in M:
        for h, rows in m["rows"].items():
            for p in rows:
                k = p.get("kind")
                if k is None and p["fired"]:
                    a = p.get("opener_resp"); a = "raised" if is_raise(a) else a if a in ("fold", "call") else "none"
                    rungs["re-raise"].append((a if a != "fold" else "fold", p["opener"], p["net"], h, m))
                elif k == "steal" and p["fired"]:
                    a, o = steal_ans(p); rungs["steal"].append((a, o, p["net"], h, m))
                elif k == "rr4":
                    trig.append(p)
                    if p["fired"]:
                        a = p.get("x_resp"); a = "raised" if is_raise(a) else a or "none"
                        rungs["re-raise back"].append((a, p["x"], p["net"], h, m))
    L += ["", "| rung | fires /100 hero hands | answer | share | n | mean net BB per firing | total BB/100 (hands where it fired, all answers: %s) |" % "see first row", "|---|---|---|---|---|---|---|"]
    for r, rows in rungs.items():
        if not rows: L.append("| %s | n/a (no rows in this arm) | | | | | |" % r); continue
        tot = sum(x[2] for x in rows); first = True
        for a in sorted({x[0] for x in rows}):
            s = [x[2] for x in rows if x[0] == a]
            L.append("| %s | %s | %s | %.0f%% | %d | %+.1f | %s |" % (r if first else "", "%.2f" % (100.0 * len(rows) / hh) if first else "", a, 100.0 * len(s) / len(rows), len(s), statistics.fmean(s) / BB, "%+.2f" % (100.0 * tot / BB / hh) if first else ""))
            first = False
    L += ["", "By opponent (answer = hero net BB per firing, n):", "", "| rung | opponent | fires/100 | n | mean net BB | total BB/100 | fold | call | raise/all-fold... |", "|---|---|---|---|---|---|---|---|---|"]
    for r, rows in rungs.items():
        for o in sorted({x[1] for x in rows}):
            s = [x for x in rows if x[1] == o]
            ans = Counter(x[0] for x in s)
            det = "; ".join("%s %d (%+.1f)" % (a, ans[a], statistics.fmean(x[2] for x in s if x[0] == a) / BB) for a in sorted(ans))
            L.append("| %s | %s | %.2f | %d | %+.1f | %+.2f | %s |  |  |" % (r, o, 100.0 * len(s) / hh, len(s), statistics.fmean(x[2] for x in s) / BB, 100.0 * sum(x[2] for x in s) / BB / hh, det))
    if trig:
        L += ["", "Hero open-raises that were re-raised (rr4 trigger rows; our response, all rows, fired or not): %.2f per 100 hero hands" % (100.0 * len(trig) / hh), "", "| opponent | /100 | hero response | n | mean net BB | total BB/100 |", "|---|---|---|---|---|---|"]
        def resp(p): return p["our"] if isinstance(p["our"], str) else "raise"
        for o in sorted({p["x"] for p in trig}) + ["ALL"]:
            s = [p for p in trig if o == "ALL" or p["x"] == o]
            L.append("| %s | %.2f | all | %d | %+.1f | %+.2f |" % (o, 100.0 * len(s) / hh, len(s), statistics.fmean(p["net"] for p in s) / BB, 100.0 * sum(p["net"] for p in s) / BB / hh))
            for a in ("fold", "call", "raise", "all_in"):
                ss = [p for p in s if resp(p) == a]
                if ss: L.append("| | | %s | %d | %+.1f | %+.2f |" % (a, len(ss), statistics.fmean(p["net"] for p in ss) / BB, 100.0 * sum(p["net"] for p in ss) / BB / hh))
    else:
        L.append("\nrr4 (re-raised opens) rows: none in this arm (ev2g has no re-raise-back rung, no trigger probe).")
    return L

def q3(M, tag):
    L = ["#### Q3 %s" % tag]
    busts = []; fatal_nb = []
    for m in M:
        for h in range(m["H"]):
            s = m["st"]["hero"][h]
            if s <= 0: continue
            n = m["net"]["hero"][h]
            if n <= -0.5 * s:
                (busts if s + n <= 0 else fatal_nb).append((m, h, s, n))
    nm = len(M); nb = sum(1 for m in M if m["final"]["hero"] == 0)
    L.append("matches %d, hero busts %d (%.0f%%); bust hands %d; fatal hands (lost >= half the hand-start stack) that were not busts %d" % (nm, nb, 100.0 * nb / nm, len(busts), len(fatal_nb)))
    def cls(m, h):
        rows = m["rows"].get(h, [])
        fired = [p for p in rows if p["fired"]]
        if not rows: return "no probe row"
        if fired:
            k = sorted({("steal" if p.get("kind") == "steal" else "rr-back" if p.get("kind") == "rr4" else "reraise") for p in fired})
            return "rung fired: " + "+".join(k)
        return "rung row, not fired"
    def table(items, title):
        L.append(""); L.append("**%s** (n=%d)" % (title, len(items)))
        for name, key in (("class (from probe rows)", lambda x: cls(x[0], x[1]) + (", saw flop" if any(p["saw_flop"] for p in x[0]["rows"].get(x[1], [])) else "")),
                          ("hero stack at hand start, BB", lambda x: band(x[2] / BB, True)),
                          ("opponent that took the chips", lambda x: max(attribute(x[0], x[1])[0].items(), key=lambda kv: abs(kv[1]), default=("?", 0))[0]),
                          ("hand number /50", lambda x: "%03d-%03d" % (x[1] // 50 * 50, x[1] // 50 * 50 + 49))):
            c = Counter(key(x) for x in items); L.append("- %s: %s" % (name, "; ".join("%s %d (%.0f%%)" % (k, v, 100.0 * v / len(items)) for k, v in sorted(c.items(), key=lambda kv: -kv[1]))))
        c = Counter(cls(x[0], x[1]) for x in items)
        n_fired_pre = sum(1 for x in items if any(p["fired"] and not p["saw_flop"] for p in x[0]["rows"].get(x[1], [])))
        L.append("- hands with a fired rung row whose hand never saw a flop: %d" % n_fired_pre)
    table(busts, "bust hands"); table(fatal_nb, "non-bust fatal hands")
    L.append("\nBust hand number by 50 hands (for the table above as a histogram) is the last bullet. Street, action type, what the hero faced, own equity and true equity cannot be computed: the stored records hold no cards, boards, action logs or per-decision rows (dbg holds counters only).")
    # for fired rows in bust hands: what the opponents did
    det = Counter()
    for m, h, s, n in busts:
        for p in m["rows"].get(h, []):
            if p["fired"]: det[(p.get("kind") or "reraise", p.get("opener_resp") or p.get("x_resp") or ("all fold" if p.get("all_fold") else "-"))] += 1
    L.append("fired-rung rows inside bust hands (rung, opponent answer): %s" % dict(det))
    return L

def q4(M, tag):
    L = ["#### Q4 %s" % tag]
    n = len(M); sv = [m["final"]["hero"] for m in M if m["final"]["hero"] > 0]
    big = sum(1 for m in M if m["final"]["hero"] == max(m["final"].values()) and m["final"]["hero"] > 0)
    left = Counter(sum(1 for v in m["final"].values() if v > 0) for m in M)
    L.append("matches %d; hero bust rate %.1f%%; mean final stack when surviving %.0f chips (%.0f BB, n=%d); hero ends as the largest stack in %.1f%% of matches (survivors only: %.1f%%); hero mean score %+.1f BB/100 scheduled" % (n, 100.0 * (n - len(sv)) / n, statistics.fmean(sv), statistics.fmean(sv) / BB, len(sv), 100.0 * big / n, 100.0 * big / len(sv), 100.0 * statistics.fmean(m["final"]["hero"] - 10000 for m in M) / BB / 400))
    L.append("players with chips at the end of the match: %s; matches that ended before hand 400: %d" % (dict(sorted(left.items())), sum(1 for m in M if m["H"] < 400)))
    c = defaultdict(lambda: [0, 0])
    for m in M:
        for b in m["ids"]:
            if b != "hero": c[b][0] += 1; c[b][1] += m["final"][b] == 0
    L.append("rival bust rate (matches seated, busted): " + "; ".join("%s %.0f%% (%d)" % (b, 100.0 * v[1] / v[0], v[0]) for b, v in sorted(c.items())))
    L.append("matches in which every rival busted before hand 400 and hero survived: %d" % sum(1 for m in M if m["H"] < 400 and m["final"]["hero"] > 0))
    return L

def q5(M, tag):
    L = ["#### Q5 %s" % tag]; hh = sum(m["hh"] for m in M); sched = 400 * len(M)
    for title, key, order in (("players dealt in", lambda m, h: str(len(m["dealt"][h])), ["6", "5", "4", "3", "2"]), ("hero stack at hand start, BB", lambda m, h: band(m["st"]["hero"][h] / BB), BAND_N)):
        c = defaultdict(lambda: [0, 0.0]); seeds = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
        for m in M:
            for h in range(m["H"]):
                if m["st"]["hero"][h] <= 0: continue
                k = key(m, h); c[k][0] += 1; c[k][1] += m["net"]["hero"][h]; seeds[k][m["seed"]][0] += m["net"]["hero"][h]; seeds[k][m["seed"]][1] += 1
        L += ["", "| %s | share of hero hands | hands | net BB/100 own hands [seed 95%%] | contribution to BB/100 of scheduled hands |" % title, "|---|---|---|---|---|"]
        for k in order:
            if k in c: L.append("| %s | %.1f%% | %d | %s | %+.1f |" % (k, 100.0 * c[k][0] / hh, c[k][0], fmt(seedboot({s: tuple(v) for s, v in seeds[k].items()})), 100.0 * c[k][1] / BB / sched))
    return L

if __name__ == "__main__":
    outs = defaultdict(list)
    for f, a in ARMS:
        M = load(f, a); tag = "%s %s" % (f, a)
        for q, fn in (("q1", q1), ("q3", q3), ("q4", q4), ("q5", q5)):
            outs[q] += fn(M, tag) + [""]
        outs["q2"] += q2(M, tag, a) + [""]
    for q, L in outs.items(): (HERE / ("out_%s.md" % q)).write_text("\n".join(L) + "\n")
    print("ok")
