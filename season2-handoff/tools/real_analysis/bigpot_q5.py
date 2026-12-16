"""Q5: who shoves and who calls: per bot all-in frequency (preflop / postflop per 100 hands dealt in), calling an all-in when facing one,
learnability and between-bot spread (beta-binomial). Run: .venv/bin/python -m tools.real_analysis.bigpot_q5"""
import csv, os, statistics as st
from collections import Counter, defaultdict
import numpy as np
from scipy.optimize import minimize
from scipy.special import betaln
from tools.real_analysis.bigpot_common import *

D, META = load()
names = {}
for m in META.values():
    names.update({b: n for b, n in m["names"].items() if n})

hands = Counter(); pre_ai = Counter(); post_ai = Counter(); pre_shove = Counter(); post_shove = Counter()
faced = {0: Counter(), 1: Counter()}; cont = {0: Counter(), 1: Counter()}; matches = defaultdict(set)
tab_hands = Counter(); tab_events = Counter()   # table-level observer view
for d in D:
    h = d["h"]
    for b in d["start"]:
        hands[b] += 1; matches[b].add(d["mid"])
    seen = set()
    faced_state = {}   # street -> total set by an all-in aggressor still current
    pre_set, post_set, pre_sh, post_sh = set(), set(), set(), set()
    for a in h.acts:
        if a.action in ("small_blind", "big_blind"):
            continue
        if a.stack_before <= 0:
            continue
        s = a.street
        # decision facing an all-in?
        ft = faced_state.get(s)
        if ft is not None and a.cur_bet_before == ft and a.to_call > 0:
            k = 0 if s == 0 else 1
            faced[k][a.bot_id] += 1
            if a.action != "fold":
                cont[k][a.bot_id] += 1
        if a.all_in_after and a.put > 0:
            (pre_set if s == 0 else post_set).add(a.bot_id)
            if is_aggr(a):
                (pre_sh if s == 0 else post_sh).add(a.bot_id)
        if is_aggr(a):
            faced_state[s] = a.raise_to if a.all_in_after else None
    for b in pre_set: pre_ai[b] += 1
    for b in post_set: post_ai[b] += 1
    for b in pre_sh: pre_shove[b] += 1
    for b in post_sh: post_shove[b] += 1
    tab_hands[0] += 1
    tab_events["pre_aggr_allin"] += bool(pre_sh); tab_events["post_aggr_allin"] += bool(post_sh)
tot_h = sum(hands.values())
print("bot-hands", tot_h, "bots", len(hands), "hands", len(D))
print("all-in hands per 100 table-hands: preflop shove %.2f, postflop shove %.2f" % (100 * tab_events["pre_aggr_allin"] / len(D), 100 * tab_events["post_aggr_allin"] / len(D)))
print("field per 100 bot-hands: preflop all-in %.2f (aggressive %.2f), postflop all-in %.2f (aggressive %.2f)" % (
    100 * sum(pre_ai.values()) / tot_h, 100 * sum(pre_shove.values()) / tot_h, 100 * sum(post_ai.values()) / tot_h, 100 * sum(post_shove.values()) / tot_h))
for k, nm in ((0, "preflop"), (1, "postflop")):
    F = sum(faced[k].values()); Cn = sum(cont[k].values())
    print("facing an all-in %s: %d decisions (%.2f per 100 bot-hands), continue %.1f%%" % (nm, F, 100 * F / tot_h, 100 * Cn / F))


def bb_fit(x, n):
    """beta-binomial ML: returns (mean, true sd of rate)"""
    x = np.asarray(x, float); n = np.asarray(n, float)
    def nll(p):
        a, b = np.exp(p)
        return -np.sum(betaln(x + a, n - x + b) - betaln(a, b))
    best = None
    for st0 in ([0, 0], [1, 1], [-1, 2], [2, 0]):
        r = minimize(nll, st0, method="Nelder-Mead", options=dict(xatol=1e-4, fatol=1e-6, maxiter=2000))
        if best is None or r.fun < best.fun:
            best = r
    a, b = np.exp(best.x)
    m = a / (a + b)
    sd = (a * b / ((a + b) ** 2 * (a + b + 1))) ** 0.5
    return m, sd, a, b


rows = []
for b in hands:
    if hands[b] < 150:
        continue
    r = dict(bot=b[:8], name=names.get(b, ""), ours=is_ours(b), hands=hands[b], matches=len(matches[b]),
             pre_allin_per100=round(100 * pre_ai[b] / hands[b], 2), pre_shove_per100=round(100 * pre_shove[b] / hands[b], 2),
             post_allin_per100=round(100 * post_ai[b] / hands[b], 2), post_shove_per100=round(100 * post_shove[b] / hands[b], 2),
             faced_pre=faced[0][b], cont_pre=cont[0][b], faced_post=faced[1][b], cont_post=cont[1][b],
             faced_all=faced[0][b] + faced[1][b], cont_all=cont[0][b] + cont[1][b], full_id=b)
    r["cont_rate_all"] = round(r["cont_all"] / r["faced_all"], 3) if r["faced_all"] else ""
    rows.append(r)
with open(os.path.join(AN, "bigpot_q5_bots.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
field = [r for r in rows if not r["ours"]]
print("\nbots with >=150 hands:", len(rows), "(field excl ours:", len(field), ")")
print("distribution of per-100 rates across bots (median, p10, p90, max):")
for key in ("pre_allin_per100", "pre_shove_per100", "post_allin_per100", "post_shove_per100"):
    v = sorted(r[key] for r in field)
    print("  %-18s median %.2f p10 %.2f p90 %.2f max %.2f  mean %.2f" % (key, v[len(v) // 2], v[len(v) // 10], v[9 * len(v) // 10], v[-1], st.mean(v)))
print("\nbeta-binomial spread (bots >=150 hands; rate per hand dealt in). true sd after removing sampling noise vs raw sd")
for key, cnt in (("pre_allin", pre_ai), ("pre_shove", pre_shove), ("post_allin", post_ai), ("post_shove", post_shove)):
    ids = [r["full_id"] for r in field]
    x = [cnt[b] for b in ids]; n = [hands[b] for b in ids]
    m, sd, a, b_ = bb_fit(x, n)
    raw = st.pstdev([xi / ni for xi, ni in zip(x, n)])
    # share of bots with true rate > 2x mean etc via beta quantiles
    from scipy.stats import beta
    q = beta.ppf([0.1, 0.5, 0.9], a, b_)
    print("  %-11s n=%d mean %.4f per hand (%.2f per 100); true sd %.4f (%.2f per 100); raw sd %.4f; true p10/p50/p90 per 100: %.2f / %.2f / %.2f" % (key, len(ids), m, 100 * m, sd, 100 * sd, raw, 100 * q[0], 100 * q[1], 100 * q[2]))
print("\nfacing an all-in: continue (call or raise) rate, bots with >=5 faced decisions")
for lab, kf, kc in (("preflop", "faced_pre", "cont_pre"), ("postflop", "faced_post", "cont_post"), ("all", "faced_all", "cont_all")):
    for minf in (5, 10):
        S = [r for r in field if r[kf] >= minf]
        if len(S) < 5:
            continue
        m, sd, a, b_ = bb_fit([r[kc] for r in S], [r[kf] for r in S])
        from scipy.stats import beta
        q = beta.ppf([0.1, 0.5, 0.9], a, b_)
        print("  %-9s min %2d faced: bots %3d; mean continue %.3f; true sd %.3f; raw sd %.3f; true p10/p50/p90 %.2f/%.2f/%.2f; median faced per bot %d" % (
            lab, minf, len(S), m, sd, st.pstdev([r[kc] / r[kf] for r in S]), q[0], q[1], q[2], st.median(r[kf] for r in S)))
# learnability
print("\nlearnability (field bots with >=150 hands)")
fh = [r["hands"] for r in field]
for lab, key, cnt in (("faced an all-in, preflop+postflop", "faced_all", None), ("preflop all-in actions", "pre_allin_per100", None), ("postflop all-in actions", "post_allin_per100", None)):
    if key == "faced_all":
        rate = sorted(100 * r["faced_all"] / r["hands"] for r in field)
    else:
        rate = sorted(r[key] for r in field)
    med = rate[len(rate) // 2]
    print("  %-34s per bot-100-hands: median %.2f, mean %.2f, p25 %.2f, p75 %.2f -> hands to see 5 events at the median %.0f; at p25 %.0f; share of bots with <=1 event per 400 hands %.0f%%" % (
        lab, med, st.mean(rate), rate[len(rate) // 4], rate[3 * len(rate) // 4], 500 / med if med else float("inf"), 500 / rate[len(rate) // 4] if rate[len(rate) // 4] else float("inf"), 100 * sum(x <= 0.25 for x in rate) / len(rate)))
# table-level: observer sees every bot; events per 100 table hands
print("\ntable-level observer: all-in actions seen per 100 hands at a table (all bots) preflop %.1f postflop %.1f" % (100 * sum(pre_ai.values()) / len(D), 100 * sum(post_ai.values()) / len(D)))
print("faced-all-in decisions per 100 table hands: %.1f" % (100 * (sum(faced[0].values()) + sum(faced[1].values())) / len(D)))
for r in rows:
    if r["ours"]:
        print("ours", {k: r[k] for k in r if k != "full_id"})
# a few outliers
print("\nhighest preflop all-in per 100 (field):", [(r["name"] or r["bot"], r["pre_allin_per100"], r["hands"]) for r in sorted(field, key=lambda r: -r["pre_allin_per100"])[:6]])
print("highest postflop all-in per 100:", [(r["name"] or r["bot"], r["post_allin_per100"], r["hands"]) for r in sorted(field, key=lambda r: -r["post_allin_per100"])[:6]])
print("lowest continue vs all-in (>=10 faced):", [(r["name"] or r["bot"], r["cont_rate_all"], r["faced_all"]) for r in sorted([r for r in field if r["faced_all"] >= 10], key=lambda r: r["cont_rate_all"])[:6]])
print("highest continue vs all-in (>=10 faced):", [(r["name"] or r["bot"], r["cont_rate_all"], r["faced_all"]) for r in sorted([r for r in field if r["faced_all"] >= 10], key=lambda r: -r["cont_rate_all"])[:6]])
