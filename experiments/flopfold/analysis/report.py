"""Tables for the flop-fold diagnosis. Usage: report.py ENRICHED.jsonl RUN_ID [VARIANT_RUN_IDS...]  (prints markdown-ish tables)"""
import collections, json, random, statistics as st, sys, math
from pathlib import Path
S = Path(__file__).resolve().parents[3]
CLASSES = ["two_pair_plus", "overpair", "top_pair", "mid_bottom_pair", "draw", "ace_high", "nothing"]
R = [json.loads(l) for l in open(sys.argv[1])]
for r in R:
    r["arch"] = r["table"]
    eff = min(r["owed"], r["stack"])
    r["eff"] = eff
    r["ev_all"] = r["eq_all"] * (r["pot"] + eff) - eff if r.get("eq_all") is not None else None
    r["ev_bet"] = r["eq_bettor"] * (r["pot"] + eff) - eff if r.get("eq_bettor") is not None else None
F = [r for r in R if r["street"] == "flop"]

def bs(vals, n=4000, seed=1):
    vals = list(vals)
    rng = random.Random(seed)
    m = [st.fmean(vals[rng.randrange(len(vals))] for _ in vals) for _ in range(n)]
    m.sort()
    return st.fmean(vals), m[int(.025 * n)], m[int(.975 * n) - 1]

def fmt(t):
    return "%.1f [%.1f, %.1f]" % t

def bucket(f):
    return "<0.45" if f < .45 else "0.45-0.8" if f < .8 else "0.8-1.2" if f < 1.2 else ">1.2"

def bias_table(rows, keyf, title):
    d = collections.defaultdict(list)
    for r in rows:
        if r["eq_bettor"] is None or r["bet_frac"] is None:
            continue
        d[keyf(r)].append(r["eq"] - r["eq_bettor"])
    print("\n%s\n|group|n|mean est-true|se|" % title)
    for k in sorted(d, key=str):
        v = d[k]
        print("|%s|%d|%+.3f|%.3f|" % (k, len(v), st.fmean(v), (st.stdev(v) / len(v) ** .5) if len(v) > 1 else float("nan")))

def run_hands(spec):
    run, arm = spec.split(":")
    """Per (table, seed, rot): hero chip delta, hands alive."""
    out = {}
    for line in open(S / "results/runs" / run / "matches.jsonl"):
        r = json.loads(line)
        t = r["spec"]["tag"]
        if t["arm"] != arm:
            continue
        net = r["per_hand_net"]["hero"]
        stack, alive = 10000, 0
        for x in net:
            if stack <= 0:
                break
            alive += 1
            stack += x
        out[(t["table"], t["seed"], t["rot"])] = (r["chip_delta"]["hero"], alive, net, r["status"], len(r["bot_errors"]["hero"]))
    return out

if __name__ == "__main__":
    base_run = sys.argv[2]
    BH = run_hands(base_run)
    tabs = ["neutral", "tight", "loose", "aggressive", "ref"]
    print("## data: flop facing-bet decisions %d, turn %d, river %d; matches %d; hero errors %d" % (
        len(F), sum(1 for r in R if r["street"] == "turn"), sum(1 for r in R if r["street"] == "river"), len(BH), sum(v[4] for v in BH.values())))
    print("branches (flop):", dict(collections.Counter(r["branch"] for r in F)))
    print("min variance_term over flop decisions: %.2e (branches 1915/1928 need variance_term <= 0)" % min(r["variance_term"] for r in F))
    # rates
    print("\n## fold rate per 100 hands alive (flop facing bet)\n|table|decisions|folds|hands|fold/100|call/100|raise/100|")
    for t in tabs + ["ALL"]:
        rows = [r for r in F if t == "ALL" or r["table"] == t]
        hands = sum(v[1] for k, v in BH.items() if t == "ALL" or k[0] == t)
        c = collections.Counter(r["decision"] for r in rows)
        print("|%s|%d|%d|%d|%.1f|%.1f|%.1f|" % (t, len(rows), c["fold"], hands, 100 * c["fold"] / hands, 100 * c["call"] / hands, 100 * c["raise"] / hands))
    bias_table(F, lambda r: "ALL", "### flop bias, all facing-bet decisions (est - true equity vs bettor's real hand)")
    bias_table([r for r in F if r["decision"] == "fold"], lambda r: "folds", "### flop bias, folded decisions only")
    bias_table(F, lambda r: bucket(r["bet_frac"]), "### by bet size (fraction of pot before bet)")
    bias_table(F, lambda r: r["table"], "### by opponent type")
    bias_table(F, lambda r: r["hero_class"], "### by our hand class")
    bias_table(F, lambda r: r["info"].get("strength"), "### by range tier used")
    bias_table(F, lambda r: r["info"].get("base_src"), "### by base range source")
    # calibration
    print("\n### calibration: bot estimate bucket -> mean true equity vs bettor (flop, all)\n|est|n|mean est|mean true|")
    for lo, hi in [(0, .05), (.05, .15), (.15, .25), (.25, .35), (.35, .45), (.45, .6), (.6, 1.01)]:
        v = [(r["eq"], r["eq_bettor"]) for r in F if r["eq_bettor"] is not None and lo <= r["eq"] < hi]
        if v:
            print("|%.2f-%.2f|%d|%.3f|%.3f|" % (lo, hi, len(v), st.fmean(a for a, b in v), st.fmean(b for a, b in v)))
    # estimates at un-narrowed / random
    ok = [r for r in F if r["eq_bettor"] is not None and r["eq_base"] is not None]
    print("\nmean over %d flop decisions: bot est %.3f | vs un-narrowed base range %.3f | vs random hand %.3f | true vs bettor hand %.3f | true vs all live %.3f" % (
        len(ok), st.fmean(r["eq"] for r in ok), st.fmean(r["eq_base"] for r in ok), st.fmean(r["eq_rand"] for r in ok), st.fmean(r["eq_bettor"] for r in ok), st.fmean(r["eq_all"] for r in ok)))
    # range comparison
    print("\n### range classes: assumed (bot v_range) | un-narrowed base | actual bettor hand (flop, %)\n|type|set|class|" + "|".join(CLASSES) + "|")
    for t in tabs + ["ALL"]:
        rows = [r for r in F if (t == "ALL" or r["table"] == t) and r.get("bettor_class") and r.get("assumed_dist")]
        if not rows:
            continue
        a = {c: 100 * st.fmean(r["assumed_dist"][c] for r in rows) for c in CLASSES}
        b = {c: 100 * st.fmean(r["base_dist"][c] for r in rows if r.get("base_dist")) for c in CLASSES}
        n = collections.Counter(r["bettor_class"] for r in rows)
        ac = {c: 100 * n[c] / len(rows) for c in CLASSES}
        for nm, dd in (("assumed", a), ("base(un-narrowed)", b), ("actual", ac)):
            print("|%s|%s|%d|" % (t, nm, len(rows)) + "|".join("%.0f" % dd[c] for c in CLASSES) + "|")
    # pricing (a)
    print("\n### pricing (a): EV of calling every flop fold, true equity vs all live hands, ignoring later streets")
    print("|type|folds|mean EV/fold (chips)|BB/100 [95% CI, match bootstrap]|BB/100 only +EV folds (oracle bound)|")
    for t in tabs + ["ALL"]:
        keys = [k for k in BH if t == "ALL" or k[0] == t]
        per = collections.defaultdict(float); perpos = collections.defaultdict(float)
        nf = 0; evs = []
        for r in F:
            if r["decision"] != "fold" or r["ev_all"] is None or (t != "ALL" and r["table"] != t):
                continue
            k = (r["table"], r["seed"], r["rot"]); per[k] += r["ev_all"]; perpos[k] += max(0, r["ev_all"]); nf += 1; evs.append(r["ev_all"])
        vals = [per[k] / 400.0 for k in keys]       # chips per NOMINAL hand = BB/100 (runner convention)
        vp = [perpos[k] / 400.0 for k in keys]
        print("|%s|%d|%.0f|%s|%.2f|" % (t, nf, st.fmean(evs) if evs else 0, fmt(bs(vals)), st.fmean(vp)))
    # cause: counterfactual rules
    print("\n### cause: re-run the decision rule offline (flop, facing bet, %d decisions)" % len(F))
    def cont(r, est, req):
        return est >= req
    def rule(r, est=None, req=None):
        est = r["eq"] if est is None else est
        req = r["required_eq"] if req is None else req
        return est >= req or est >= 0.7687326130974848
    chk = sum(1 for r in F if rule(r) != (r["decision"] != "fold"))
    print("rule reproduces logged decision except %d of %d" % (chk, len(F)))
    cfs = [("logged rule", lambda r: rule(r)),
           ("A: estimate vs un-narrowed base range", lambda r: rule(r, est=r["eq_base"]) if r["eq_base"] is not None else rule(r)),
           ("B: required = pot odds only (no 0.10 buffer, no cold-start .013, no variance)", lambda r: rule(r, req=r["pot_odds"])),
           ("A+B", lambda r: rule(r, est=r["eq_base"] if r["eq_base"] is not None else r["eq"], req=r["pot_odds"])),
           ("C: oracle estimate (true eq vs bettor hand), logged thresholds", lambda r: rule(r, est=r["eq_bettor"]) if r["eq_bettor"] is not None else rule(r)),
           ("D: oracle estimate + pot odds only", lambda r: rule(r, est=r["eq_bettor"], req=r["pot_odds"]) if r["eq_bettor"] is not None else rule(r)),
           ("E: vs random hand, logged thresholds", lambda r: rule(r, est=r["eq_rand"])),
           ("F: estimate vs un-narrowed + half the buffer", lambda r: rule(r, est=r["eq_base"] if r["eq_base"] is not None else r["eq"], req=r["pot_odds"] + 0.057))]
    hands = sum(v[1] for v in BH.values())
    print("|rule|fold/100 hands|extra calls vs logged|EV of those extra calls, chips each|BB/100 (extra calls only)|share of extra calls with EV>0|")
    for name, f in cfs:
        folds = [r for r in F if not f(r)]
        extra = [r for r in F if r["decision"] == "fold" and f(r) and r["ev_all"] is not None]
        e = [r["ev_all"] for r in extra]
        print("|%s|%.1f|%d|%.0f|%.2f|%.0f%%|" % (name, 100 * len(folds) / hands, len(extra), st.fmean(e) if e else 0, sum(e) / (400.0 * len(BH)), 100 * sum(1 for x in e if x > 0) / len(e) if e else 0))
    fo = [r for r in F if r["decision"] == "fold"]
    m = [r["required_eq"] - r["eq"] for r in fo]
    print("\nfolds: estimate below POT ODDS (%d, %.0f%%), estimate between pot odds and required (%d, %.0f%%); mean est %.3f, pot odds %.3f, required %.3f; estimate <0.05: %.0f%%" % (
        sum(1 for r in fo if r["eq"] < r["pot_odds"]), 100 * sum(1 for r in fo if r["eq"] < r["pot_odds"]) / len(fo),
        sum(1 for r in fo if r["eq"] >= r["pot_odds"]), 100 * sum(1 for r in fo if r["eq"] >= r["pot_odds"]) / len(fo),
        st.fmean(r["eq"] for r in fo), st.fmean(r["pot_odds"] for r in fo), st.fmean(r["required_eq"] for r in fo), 100 * sum(1 for r in fo if r["eq"] < .05) / len(fo)))
    # other streets
    print("\n### turn and river (facing a bet)\n|street|table|decisions|fold%|folds/100 hands|bias est-true (vs bettor)|mean EV blanket call, chips|")
    for s in ("flop", "turn", "river"):
        rows = [r for r in R if r["street"] == s]
        hands = sum(v[1] for v in BH.values())
        fo = [r for r in rows if r["decision"] == "fold"]
        b = [r["eq"] - r["eq_bettor"] for r in rows if r["eq_bettor"] is not None]
        evs = [r["ev_all"] for r in fo if r["ev_all"] is not None]
        print("|%s|ALL|%d|%.0f|%.1f|%+.3f (n=%d)|%.0f|" % (s, len(rows), 100 * len(fo) / len(rows), 100 * len(fo) / hands, st.fmean(b), len(b), st.fmean(evs)))
    for s in ("turn", "river"):
        bias_table([r for r in R if r["street"] == s], lambda r: r["hero_class"], "### %s bias by hand class" % s)
    # replays
    for vr in sys.argv[3:]:
        VH = run_hands(vr)
        print("\n### replay %s minus base: hero chips per hand (= BB/100), same seeds/seats/decks" % vr)
        print("|type|matches|diff BB/100 [95% CI match bootstrap]|diff BB/100 [95% CI (table,seed) clusters]|matches diverging|first divergence hand (median)|")
        for t in tabs + ["ALL"]:
            keys = [k for k in BH if (t == "ALL" or k[0] == t) and k in VH]
            d = [(VH[k][0] - BH[k][0]) / 400.0 for k in keys]
            cl = collections.defaultdict(list)
            for k, x in zip(keys, d):
                cl[(k[0], k[1])].append(x)
            cd = [st.fmean(v) for v in cl.values()]
            dv = [k for k in keys if VH[k][2] != BH[k][2]]
            fd = [next(i for i, (a, b) in enumerate(zip(VH[k][2], BH[k][2])) if a != b) for k in dv]
            print("|%s|%d|%s|%s|%d|%s|" % (t, len(keys), fmt(bs(d)), fmt(bs(cd)), len(dv), st.median(fd) if fd else "-"))
