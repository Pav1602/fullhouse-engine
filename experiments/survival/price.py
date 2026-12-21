"""Price the survival-value call rule on the logged decisions (decisions.jsonl, matches.jsonl) with F from F.json.  Usage: price.py
W(x) = x + F(h) if x > 0 else 0.  Chips rule: call iff p*P > (1-p)*c.  Survival rule: call iff p*W(S+P) + (1-p)*W(S-c) > W(S).
Versions: (a) true p, group F (arm, table group) interpolated in h (F(400)=0);  (b) bot's own equity (replayed `eq` at the decision site) in place of p
for DECIDING, value reported with true p (and, second, with the bot's own p);  (c) true p, F_hat = max(0, (S0-10000)/(h-1) * (400-h)).
Value = expected W of the survival choice minus expected W of the comparator (what the bot did / the chips rule), summed over decisions, in BB (100 chips)
per 100 hero hands: 'dealt' = per 100 hands the hero was dealt in; 'nominal' = per 100 of 400 x matches (scorecard convention).
Intervals: 95% bootstrap over (table, seed) clusters (all clusters, including those without decisions)."""
import json, sys, collections
import numpy as np
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
OUT = S2 / "results/experiments/survival"
F = json.load(open(OUT / "F.json")); HG = [1, 50, 100, 150, 200, 250, 300, 350]
dec = [json.loads(l) for l in open(OUT / "decisions.jsonl")]
mat = [json.loads(l) for l in open(OUT / "matches.jsonl")]
errs = [d for d in dec if "error" in d]; dec = [d for d in dec if "error" not in d]
def Fh(arm, grp, h):
    xs = HG + [400]; ys = [F["%s|%s|%d|all" % (arm, grp, g)][0] for g in HG] + [0.0]
    return float(np.interp(h, xs, ys))
def W(x, f): return x + f if x > 0 else 0.0
def ew(call, p, S, c, P, f): return (p * W(S + P, f) + (1 - p) * W(S - c, f)) if call else W(S, f)
def chips_call(p, c, P): return p * P > (1 - p) * c
def surv_call(p, S, c, P, f): return ew(True, p, S, c, P, f) > ew(False, p, S, c, P, f)
def thr_s(S, c, P, f):
    lo, hi = W(S - c, f), W(S + P, f); return (W(S, f) - lo) / (hi - lo)
def fdec(ver, arm, grp, d):
    h = d["hand"]
    if ver == "c": return max(0.0, (d["S0"] - 10000) / (h - 1) * (400 - h)) if h > 1 else 0.0
    return Fh(arm, grp, h)
rng = np.random.default_rng(7)
def boot(per_cluster, denom_cluster, B=4000):
    cl = sorted(denom_cluster); v = np.array([per_cluster.get(c, 0.0) for c in cl]); n = np.array([denom_cluster[c] for c in cl])
    m = v.sum() / n.sum(); bs = []
    for _ in range(B):
        j = rng.integers(0, len(cl), len(cl)); bs.append(v[j].sum() / n[j].sum())
    return m, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
res = {}
def run(arm, grp):
    M = [m for m in mat if m["arm"] == arm and m["grp"] == grp]
    dealt = collections.Counter(); nom = collections.Counter()
    for m in M: dealt[(m["table"], m["seed"])] += m["hands_dealt"]; nom[(m["table"], m["seed"])] += 400
    D = [d for d in dec if d["arm"] == arm and d["grp"] == grp]
    term = [d for d in D if d["terminal"] and "p" in d]
    R = {"matches": len(M), "hands_dealt": sum(dealt.values()), "qualifying": len(D), "terminal": len(term), "nonterminal": len(D) - len(term),
         "qual_calls": sum(d["kind"] == "call" for d in D), "qual_folds": sum(d["kind"] == "fold" for d in D),
         "term_calls": sum(d["kind"] == "call" for d in term), "term_folds": sum(d["kind"] == "fold" for d in term),
         "qual_per100_dealt": 100 * len(D) / max(1, sum(dealt.values())), "term_per100_dealt": 100 * len(term) / max(1, sum(dealt.values()))}
    R["nonterminal_by_street"] = dict(collections.Counter(d["street"] for d in D if not (d["terminal"] and "p" in d)))
    for ver in ("a", "b", "c"):
        vs_act = collections.defaultdict(float); vs_chips = collections.defaultdict(float); vs_act_phat = collections.defaultdict(float)
        rem = []; add = []; chg_chips = []; real_removed = collections.defaultdict(float); n_used = 0
        rem_so = []; real_so = collections.defaultdict(float); vs_ctl = collections.defaultdict(float)
        usable = [d for d in term if ver != "b" or (((d.get("bot_est") or {}).get("eq") is not None) and d.get("replay_same"))]
        dl = np.mean([thr_s(d["S"], d["c"], d["P_eff"], fdec(ver, arm, grp, d)) - d["c"] / (d["P_eff"] + d["c"]) for d in usable]) if usable else 0.0
        for d in term:
            cl = (d["table"], d["seed"]); h = d["hand"]; S, c, P = d["S"], d["c"], d["P_eff"]; p = d["p"]
            if ver == "a": f = Fh(arm, grp, h); pd = p
            elif ver == "c": f = max(0.0, (d["S0"] - 10000) / (h - 1) * (400 - h)) if h > 1 else 0.0; pd = p
            else:
                be = d.get("bot_est") or {}
                if "eq" not in be or not d.get("replay_same"): continue
                f = Fh(arm, grp, h); pd = be["eq"]
            n_used += 1
            act_call = d["kind"] == "call"
            sc = surv_call(pd, S, c, P, f); cc = chips_call(pd, c, P)
            # value valued at the true p (decision made at pd)
            gain_act = ew(sc, p, S, c, P, f) - ew(act_call, p, S, c, P, f)
            gain_chips = ew(sc, p, S, c, P, f) - ew(cc, p, S, c, P, f)
            vs_act[cl] += gain_act; vs_chips[cl] += gain_chips
            if ver == "b":
                vs_act_phat[cl] += ew(sc, pd, S, c, P, f) - ew(act_call, pd, S, c, P, f)
            ctl = pd > c / (P + c) + dl
            vs_ctl[cl] += ew(sc, p, S, c, P, f) - ew(ctl, p, S, c, P, f)
            if act_call and not sc and cc: rem_so.append(p); real_so[cl] += d["cf_share"] * (P + c) - c
            if act_call and not sc: rem.append(p); real_removed[cl] += d["cf_share"] * (P + c) - c
            if (not act_call) and sc: add.append(p)
            if sc != cc: chg_chips.append((p, sc))
        v = {"n_priced": n_used, "calls_removed": len(rem), "calls_added": len(add), "p_in_removed": float(np.mean(rem)) if rem else None,
             "p_in_added": float(np.mean(add)) if add else None, "chips_vs_surv_differ": len(chg_chips),
             "calls_removed_survival_only": len(rem_so), "p_in_removed_survival_only": float(np.mean(rem_so)) if rem_so else None,
             "mean_premium_t_s_minus_t_c": float(dl), "realised_BB_of_survival_only_removed_calls_total": sum(real_so.values()) / 100,
             "realised_chips_of_removed_calls_BB_per100dealt": 100 * sum(real_removed.values()) / 100 / max(1, sum(dealt.values())) * 1.0}
        for nm, per, dn in (("vs_actual", vs_act, "dealt"), ("vs_chips_rule", vs_chips, "dealt"), ("vs_shifted_chips_control", vs_ctl, "dealt")):
            v[nm + "_BB100_dealt"] = boot({k: x / 100 for k, x in per.items()}, dealt)
            v[nm + "_BB100_nominal"] = boot({k: x / 100 for k, x in per.items()}, nom)
        if ver == "b": v["vs_actual_valued_at_botp_BB100_dealt"] = boot({k: x / 100 for k, x in vs_act_phat.items()}, dealt)
        R[ver] = v
        # scale: boot gives (sum BB)/(hands) -> x100
        for kk in list(v):
            if kk.endswith(("_BB100_dealt", "_BB100_nominal")):
                v[kk] = [100 * x for x in v[kk]]
    return R
for arm in ("base", "ev2"):
    for grp in ("house", "ref"):
        res["%s|%s" % (arm, grp)] = run(arm, grp)
# required equity table
req = {}
for arm in ("base", "ev2"):
    for grp in ("house", "ref"):
        for h in (50, 150, 250, 350):
            f = F["%s|%s|%d|all" % (arm, grp, h)][0]; req["%s|%s|%d" % (arm, grp, h)] = (10000 + f) / (20000 + f)
res["required_equity_full_stack_call"] = req; res["errors"] = len(errs)
json.dump(res, open(OUT / "pricing.json", "w"), indent=1)
print(json.dumps(res, indent=1))
