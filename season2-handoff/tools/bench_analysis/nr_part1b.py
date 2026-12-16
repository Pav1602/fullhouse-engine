"""nr_part1b: second pass on the Batch C firing records (same inputs and definitions as nr_part1.py).
 1  accounting: benchmark difference = (paired delta on firing hands) + (rest), with seed-cluster bootstrap intervals;
 2  squeeze: reply fold rates by role (opener = target, others) and bot; product-of-folds versus the realised all-fold share; opener's reply to the squeeze
    versus to the minimum re-raise (diag_rr_develop_strong.json);
 3  value tables for the bet rule: base = check subset of stab / cbet_big / cbet_small by hero equity bin (eval7, 1 random opponent hand, 300 draws, fixed seed):
    n, all-fold share, mean delta given all-fold (V_fold), given any reply other than fold (V_cont), break-even q = -V_cont / (V_fold - V_cont);
 4  gate simulation: replay the attempts in match order; fire iff q*Vf + (1-q)*Vc > 0 with q = product over live opponents of an online shrunk fold rate
    (this match's own earlier attempts only, prior = fold rate of the other seeds, weight 2) and Vf, Vc from the other seeds (leave-one-seed-out); price = sum of delta over fired attempts
    per 72 x 400 hands, interval over seeds. Attempts the gate skips are worth 0 (the base plays as before).
Output: results/experiments/next_rungs/part1b.json, part1b.md (printed)."""
import json, sys, random, statistics
from collections import defaultdict, Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nr_common as C
import nr_part1 as P1
import numpy as np
import eval7
from bench.scorecard import boot

H = 400
OUT = []


def say(s=""):
    OUT.append(s)
    print(s)


def cluster_vals(rows, recs, base_by, nseeds_set):
    """per-seed means (over six rotations) of: total diff, firing-hand delta, rest; /H"""
    by_seed = defaultdict(lambda: [0.0, 0.0, 0])
    for (seed, rot), rec in recs.items():
        by_seed[seed][0] += rec["chip_delta"]["hero"] - base_by[(seed, rot)]["chip_delta"]["hero"]
        by_seed[seed][2] += 1
    for r in rows:
        by_seed[r["seed"]][1] += r["delta"]
    tot = [v[0] / v[2] / H for s, v in sorted(by_seed.items())]
    fire = [v[1] / v[2] / H for s, v in sorted(by_seed.items())]
    rest = [t - f for t, f in zip(tot, fire)]
    return tot, fire, rest


_EQ = {}
def equity(hole, board, seed):
    k = (tuple(hole), tuple(board))
    if k in _EQ:
        return _EQ[k]
    rng = random.Random(hash(k) % (2 ** 31) if False else (sum(ord(c) for c in "".join(hole + board)) * 7919 + seed))
    h = [eval7.Card(c) for c in hole]
    b = [eval7.Card(c) for c in board]
    dead = set(map(str, h + b))
    deck = [eval7.Card(r + s) for r in "23456789TJQKA" for s in "cdhs" if r + s not in dead]
    w = 0.0
    N = 300
    for _ in range(N):
        rng.shuffle(deck)
        opp = deck[:2]
        rest = deck[2:2 + 5 - len(b)]
        full = b + rest
        a, o = eval7.evaluate(h + full), eval7.evaluate(opp + full)
        w += 1.0 if a > o else 0.5 if a == o else 0.0
    _EQ[k] = w / N
    return _EQ[k]


def eqbin(e):
    return "<0.35" if e < 0.35 else "0.35-0.5" if e < 0.5 else "0.5-0.65" if e < 0.65 else ">=0.65"


def gate_sim(rows, role_fn, cells_fn=None, prior_w=2.0):
    """rows with delta/out/seed; returns per-seed simulated delta sums, fired share, fire-all delta"""
    seeds = sorted({r["seed"] for r in rows})
    sim = defaultdict(float); allv = defaultdict(float); fired = 0
    nrot = Counter()
    for r in rows:
        pass
    for s in seeds:
        tr = [r for r in rows if r["seed"] != s]
        te = sorted([r for r in rows if r["seed"] == s], key=lambda r: (r["match"], r["hand_num"]))
        def tables(rs):
            T = defaultdict(lambda: [0.0, 0, 0.0, 0])
            for r in rs:
                c = cells_fn(r) if cells_fn else "all"
                t = T[c]
                if r["out"] == "fold":
                    t[0] += r["delta"]; t[1] += 1
                else:
                    t[2] += r["delta"]; t[3] += 1
            return T
        T = tables(tr)
        allT = tables_all = [0.0, 0, 0.0, 0]
        for t in T.values():
            for i in range(4):
                allT[i] += t[i]
        # prior fold rate per (role, bot-agnostic) from train replies
        rp = defaultdict(lambda: [0, 0])
        for r in tr:
            for b, a in r["resp"]:
                k = role_fn(r, b)
                rp[k][1] += 1; rp[k][0] += a == "fold"
        glob = [sum(v[0] for v in rp.values()), sum(v[1] for v in rp.values())]
        gm = glob[0] / max(1, glob[1])
        mem = defaultdict(lambda: [0, 0])      # (match, role, bot) -> [folds, n] from this match's earlier attempts
        for r in te:
            qprod = 1.0
            for x in r["live_others"]:
                b = x["bot"]; k = role_fn(r, b, x)
                pm = rp[k][0] / rp[k][1] if rp[k][1] >= 20 else gm
                f, n = mem[(r["match"], k, b)]
                qprod *= (f + prior_w * pm) / (n + prior_w)
            c = cells_fn(r) if cells_fn else "all"
            t = T.get(c)
            if t is None or t[1] < 5 or t[3] < 5:
                t = allT
            vf, vc = t[0] / t[1], t[2] / t[3]
            ok = qprod * vf + (1 - qprod) * vc > 0
            allv[s] += r["delta"]
            if ok:
                sim[s] += r["delta"]; fired += 1
            for b, a in r["resp"]:
                m = mem[(r["match"], role_fn(r, b, next((x for x in r["live_others"] if x["bot"] == b), None)), b)]
                m[1] += 1; m[0] += a == "fold"
    nseed = len(seeds)
    return {"fired_share": fired / len(rows), "sim_per100": boot([sim[s] / 6 / H for s in seeds]), "all_per100": boot([allv[s] / 6 / H for s in seeds]),
            "fired": fired, "n": len(rows)}


def main():
    base_by = {(r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]): r for r in C.base_arm() if r["status"] == "ok"}
    data = {}
    for pr in P1.PROBES:
        rows, ms, recs, chk = P1.enrich(pr, base_by)
        data[pr] = (rows, ms, recs)
    say("## 1 Accounting (BB/100 = chips per hand; intervals over 12 seed clusters)")
    say("| probe | benchmark diff | paired delta, firing hands | rest (non-firing hands, after divergence) | firing hands' whole-hand net |\n|---|---|---|---|---|")
    acc = {}
    for pr in P1.PROBES:
        rows, ms, recs = data[pr]
        tot, fire, rest = cluster_vals(rows, recs, base_by, None)
        f = lambda v: "%+.1f [%+.1f, %+.1f]" % boot(v)
        netv = defaultdict(float)
        for r in rows:
            netv[r["seed"]] += r["net"]
        nets = [netv[s] / 6 / H for s in sorted(netv)]
        acc[pr] = {"total": boot(tot), "fire": boot(fire), "rest": boot(rest)}
        say("| %s | %s | %s | %s | %+.1f |" % (pr, f(tot), f(fire), f(rest), statistics.fmean(nets)))
    say()

    rows, ms, recs = data["squeeze"]
    say("## 2 Squeeze replies by role")
    role = lambda r, b, x=None: ("opener" if C.short(b) == r["target"] and (x is None or x["seat"] == r["target_seat"]) else "other") + ":" + C.short(b)
    rep = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        for b, a in r["resp"]:
            k = role(r, b, next((x for x in r["live_others"] if x["bot"] == b), None))
            rep[k][1] += 1; rep[k][0] += a == "fold"; rep[k][2] += a in ("raise", "all_in")
    say("| role:bot | replies | fold % | raise % |\n|---|---|---|---|")
    for k in sorted(rep):
        say("| %s | %d | %.0f | %.0f |" % (k, rep[k][1], 100 * rep[k][0] / rep[k][1], 100 * rep[k][2] / rep[k][1]))
    rr = json.load(open(C.S2 / "results/experiments/realcode/diag_rr_develop_strong.json"))["ev2"]["per_opponent"]
    nm = {"tw_bots_gunslinger_bot": "gunslinger", "tw_bots_tumbleweed_q1_bot": "q1", "tw_bots_tumbleweeddutch_v21_bot": "dutch", "lx_v16_ship_bot": "v16_ship", "lx_v16_squeeze_C_metacap_bot": "v16_sqC"}
    say("opener's fold rate to the minimum re-raise of a lone open (rung one, ev2, diag_rr_develop_strong.json): " + ", ".join("%s %.0f%%" % (nm[k], 100 * v["resp"]["fold"] / v["n"]) for k, v in rr.items()))
    # product of conditional fold rates versus realised all-fold
    pf = {k: v[0] / v[1] for k, v in rep.items()}
    pred, real, opps = [], [], []
    for r in rows:
        q = 1.0
        for x in r["live_others"]:
            k = role(r, x["bot"], x)
            q *= pf.get(k, 0.8)
        pred.append(q); real.append(r["out"] == "fold"); opps.append(r["opps"])
    pred, real, opps = np.array(pred), np.array(real, float), np.array(opps)
    say("product of pooled role:bot fold rates versus realised all-fold share (in-sample): all %.3f vs %.3f" % (pred.mean(), real.mean()))
    for o in (2, 3, 4):
        m = opps == o
        say("  opponents %d: n %d, predicted %.3f, realised %.3f" % (o, m.sum(), pred[m].mean(), real[m].mean()))
    qs = np.quantile(pred, [0, .25, .5, .75, 1])
    for lo, hi in zip(qs[:-1], qs[1:]):
        m = (pred >= lo) & (pred <= hi)
        say("  predicted in [%.2f, %.2f]: n %d, predicted %.3f, realised %.3f" % (lo, hi, m.sum(), pred[m].mean(), real[m].mean()))
    say()

    say("## 3 Value tables by hero equity (base = check subset for the bet habits; squeeze all)")
    tabs = {}
    for pr in ("stab", "cbet_big", "cbet_small", "squeeze"):
        rows, ms, recs = data[pr]
        sub = [r for r in rows if (pr == "squeeze" or r["base_act"] == "check")]
        for r in sub:
            r["eq"] = equity(r["hole"], r["board"] or [], r["seed"] * 100 + r["rot"])
            r["eqb"] = eqbin(r["eq"])
        say("### %s (n=%d%s)" % (pr, len(sub), ", base = check" if pr != "squeeze" else ""))
        say("| equity bin | n | all-fold % | V_fold (mean delta) | V_cont (mean delta, any other reply) | break-even q |\n|---|---|---|---|---|---|")
        T = {}
        for b in ("<0.35", "0.35-0.5", "0.5-0.65", ">=0.65", "all"):
            rs = [r for r in sub if b == "all" or r["eqb"] == b]
            f = [r["delta"] for r in rs if r["out"] == "fold"]; c = [r["delta"] for r in rs if r["out"] != "fold"]
            if len(f) and len(c):
                vf, vc = statistics.fmean(f), statistics.fmean(c)
                be = -vc / (vf - vc) if vc < 0 < vf else (0.0 if vc >= 0 else float("nan"))
                say("| %s | %d | %.0f | %+.0f | %+.0f | %.2f |" % (b, len(rs), 100 * len(f) / len(rs), vf, vc, be))
                T[b] = {"n": len(rs), "fold": len(f) / len(rs), "vf": vf, "vc": vc, "be": be}
        tabs[pr] = T
        if pr != "squeeze":
            for o in (1, 2):
                rs = [r for r in sub if r["opps"] == o]
                f = [r["delta"] for r in rs if r["out"] == "fold"]; c = [r["delta"] for r in rs if r["out"] != "fold"]
                if len(f) > 5 and len(c) > 5:
                    say("opponents %d: n %d, all-fold %.0f%%, V_fold %+.0f, V_cont %+.0f, mean delta %+.0f, delta per 100 hands %+.2f" % (o, len(rs), 100 * len(f) / len(rs), statistics.fmean(f), statistics.fmean(c), statistics.fmean([r["delta"] for r in rs]), sum(r["delta"] for r in rs) / (72 * H)))
        say()
    say("## 4 Gate simulation (leave-one-seed-out; q learned from the hero's own attempts only, so it is slower than the live model, which sees every action)")
    sims = {}
    cellsq = lambda r: r["opps"] if r["opps"] < 4 else 3
    def role_sq(r, b, x=None):
        return "opener" if (x is not None and x["seat"] == r["target_seat"]) or (x is None and C.short(b) == r["target"]) else "other"
    rows = data["squeeze"][0]
    for name, cf in (("pooled V", None), ("V by opponents in hand", lambda r: min(r["opps"], 3))):
        s = gate_sim(rows, role_sq, cf)
        sims["squeeze " + name] = s
        say("squeeze, %s: fires %d of %d (%.0f%%); simulated delta per 100 hands %+.1f [%+.1f, %+.1f] versus fire-all %+.1f [%+.1f, %+.1f]" % ((name, s["fired"], s["n"], 100 * s["fired_share"]) + tuple(s["sim_per100"]) + tuple(s["all_per100"])))
    role_b = lambda r, b, x=None: "any"
    for pr in ("stab", "cbet_big", "cbet_small"):
        rr_ = [r for r in data[pr][0] if r["base_act"] == "check"]
        for name, cf in (("pooled V", None), ("V by opponents in hand", lambda r: min(r["opps"], 2))):
            s = gate_sim(rr_, role_b, cf)
            sims[pr + " check " + name] = s
            say("%s (base = check), %s: fires %d of %d (%.0f%%); simulated %+.1f [%+.1f, %+.1f] versus fire-all %+.1f [%+.1f, %+.1f]" % ((pr, name, s["fired"], s["n"], 100 * s["fired_share"]) + tuple(s["sim_per100"]) + tuple(s["all_per100"])))
        rr1 = [r for r in rr_ if r["opps"] == 1]
        s = gate_sim(rr1, role_b, None)
        sims[pr + " check HU pooled"] = s
        say("%s (base = check, heads-up only), pooled V: fires %d of %d; simulated %+.1f [%+.1f, %+.1f] versus fire-all %+.1f [%+.1f, %+.1f]" % ((pr, s["fired"], s["n"]) + tuple(s["sim_per100"]) + tuple(s["all_per100"])))
    json.dump({"accounting": acc, "tables": tabs, "sims": sims}, open(C.OUT / "part1b.json", "w"), indent=1, default=str)
    open(C.OUT / "part1b.md", "w").write("\n".join(OUT))


if __name__ == "__main__":
    main()
