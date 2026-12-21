"""River decision tables (steps 1, 3) and counterfactual rules (step 2) -> results/autopsy/river_decisions.md, river_bets.md, river_rules.md"""
import pickle, sys, collections, statistics, itertools
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from lib import S2, BB, opp_type
from stats import *
D = pickle.load(open(S2 / "results/autopsy/river_rows.pkl", "rb")); rows = D["rows"]
HR = pickle.load(open(S2 / "results/autopsy/rows.pkl", "rb"))["hero"]
clusters = sorted({(r["scen"], r["seed"]) for r in HR}); cidx = {c: i for i, c in enumerate(clusters)}
MADE = ["high card", "pair below top", "top pair", "overpair", "two pair", "trips", "straight", "flush", "full house+"]
facing = [r for r in rows if r["kind"] == "facing"]; opens = [r for r in rows if r["kind"] == "open"]
for r in facing:
    r["lab"] = "fold (L1784)" if r["act"] == "fold" else ("call (L1780)" if r["act"] == "call" else "other:" + r["act"])
    f = r["frac"]
    r["bucket"] = "all-in" if r["agg_allin"] else ("<=0.4" if f <= .4 else "0.4-0.8" if f <= .8 else "0.8-1.3" if f <= 1.3 else ">1.3")
    r["hu"] = "heads-up" if r["np_opp"] == 1 else "multiway"
    r["own"] = "raise of hero's own bet" if r["own_raised"] else "bet"
md = []
nraise = sum(1 for r in facing if r["act"] == "raise")
md.append("River decisions where the hero faced a bet or raise: %d (house %d, ref %d); replay of the recorded state reproduces the action class in %.1f%% of all %d river decisions. Hero raises facing a bet: **%d** (decide_river, L1763-1786, can only call or fold)." % (
    len(facing), sum(r["scen"] in HOUSE for r in facing), sum(r["scen"] == "reference_bots" for r in facing), 100 * statistics.fmean(r["rep_ok"] for r in rows), len(rows), nraise))
md.append("Net = chips won or lost from the decision on, in BB; 'if call' = exact payout had the hero called (all live players match the bet, side pots handled); est = bot's equity estimate (replay), exact = hero's share vs the actual live hands, req = pot-odds requirement. `*` = fewer than 20 decisions.\n")
def cell_tbl(title, keyf, rs=facing, order=None):
    g = collections.defaultdict(list)
    for r in rs: g[keyf(r)].append(r)
    md.append("\n**%s**\n\n| cell | n | mean net BB | mean net if call BB | bot est | exact eq | req | total net BB/100 h |\n|---|---|---|---|---|---|---|---|" % title)
    nn = len(clusters) * NOM
    ks = order or sorted(g, key=lambda k: str(k))
    for k in ks:
        if k not in g: continue
        v = g[k]; n = len(v)
        est = [x["est"] for x in v if isinstance(x.get("est"), (int, float))]
        md.append("| %s%s | %d | %.1f | %.1f | %.2f | %.2f | %.2f | %.2f |" % (k, " *" if n < 20 else "", n, statistics.fmean(x["dec_net"] for x in v) / BB, statistics.fmean(x["cf_call"] for x in v) / BB,
                  statistics.fmean(est) if est else float("nan"), statistics.fmean(x["eq"] for x in v), statistics.fmean(x["req"] for x in v), sum(x["dec_net"] for x in v) / BB / nn * 100))
    return g
cell_tbl("By action", lambda r: r["lab"])
BK = ["<=0.4", "0.4-0.8", "0.8-1.3", ">1.3", "all-in"]
cell_tbl("By bet faced / pot", lambda r: r["bucket"], order=BK)
cell_tbl("Bet or raise of the hero's own bet", lambda r: r["own"])
cell_tbl("By the hero's made hand", lambda r: MADE[r["made"]], order=MADE)
cell_tbl("By the bettor's type", lambda r: r["agg_type"])
cell_tbl("Heads-up or multiway", lambda r: r["hu"])
g1 = cell_tbl("Cross: action x bet size", lambda r: "%s | %s" % (r["lab"], r["bucket"]))
g2 = cell_tbl("Cross: made hand x bet size", lambda r: "%s | %s" % (MADE[r["made"]], r["bucket"]))
g3 = cell_tbl("Cross: made hand x own bet raised", lambda r: "%s | %s" % (MADE[r["made"]], "raised own bet" if r["own_raised"] else "bet"))
# worst cells: calls only (a fold costs nothing), crosses of made hand with bet size, own-raise flag, table size, bettor type
cands = []
calls = [r for r in facing if r["act"] == "call"]
for nm, kf in (("made x bet size", lambda r: "%s | %s" % (MADE[r["made"]], r["bucket"])), ("made x own bet raised", lambda r: "%s | %s" % (MADE[r["made"]], "raised own bet" if r["own_raised"] else "bet")),
               ("made x table", lambda r: "%s | %s" % (MADE[r["made"]], r["hu"])), ("made x bettor type", lambda r: "%s | %s" % (MADE[r["made"]], r["agg_type"])), ("bet size x table", lambda r: "%s | %s" % (r["bucket"], r["hu"]))):
    g = collections.defaultdict(list)
    for r in calls: g[kf(r)].append(r)
    for k, v in g.items():
        if len(v) >= 20: cands.append((sum(x["dec_net"] for x in v) / BB / (len(clusters) * NOM) * 100, "CALL: " + k, len(v), statistics.fmean(x["dec_net"] for x in v) / BB, statistics.fmean(x["eq"] for x in v), statistics.fmean(x["req"] for x in v), statistics.fmean(x["est"] for x in v if isinstance(x.get("est"), (int, float)))))
cands.sort()
md.append("\n**Worst cells among calls** (n >= 20, crosses of made hand with bet size, own-raise flag, table size, bettor type; ranked by total net per 100 hands; BB/100 is the cell's contribution)\n\n| cell | n | BB/100 | mean net BB | bot est | exact eq | req |\n|---|---|---|---|---|---|---|")
for c in cands[:6]: md.append("| %s | %d | %.2f | %.1f | %.2f | %.2f | %.2f |" % (c[1], c[2], c[0], c[3], c[6], c[4], c[5]))
(S2 / "results/autopsy/river_decisions.md").write_text("\n".join(md))
worst = cands[:3]
# ---------------- step 3: hero bets
bm = []
bets = [r for r in opens if r["act"] == "raise"]
for r in bets:
    r["lab"] = {1792: "L1792 strong value", 1798: "L1798 thin value", 1821: "L1821 bluff"}.get(r.get("line"), "other L%s" % r.get("line"))
    bf = r.get("bet_frac") or 0
    r["bucket"] = "<=0.4" if bf <= .4 else "0.4-0.8" if bf <= .8 else "0.8-1.3" if bf <= 1.3 else ">1.3"
    resp = r.get("resp", [])
    nf = [x for x in resp if x[1] != "fold"]
    first = (nf or resp or [(None, None)])[0]
    r["resp_type"] = opp_type(first[0]) if first[0] else "none"
    r["raised"] = any(x[1] == "raise" for x in resp)
    r["called"] = any(x[1] == "call" for x in resp)
bm.append("Hero river bets (first to act or checked to): %d (house %d, ref %d). Net = chips won or lost from the bet on, BB; 'if check' = exact payout had the hero checked and all players checked through." % (len(bets), sum(r["scen"] in HOUSE for r in bets), sum(r["scen"] == "reference_bots" for r in bets)))
def btbl(title, keyf, order=None):
    g = collections.defaultdict(list)
    for r in bets: g[keyf(r)].append(r)
    bm.append("\n**%s**\n\n| cell | n | mean net BB | mean net if check BB | bot est | exact eq | called | raised | mean net when raised BB |\n|---|---|---|---|---|---|---|---|---|" % title)
    for k in (order or sorted(g, key=str)):
        if k not in g: continue
        v = g[k]; est = [x["est"] for x in v if isinstance(x.get("est"), (int, float))]; rz = [x for x in v if x["raised"]]
        bm.append("| %s%s | %d | %.1f | %.1f | %.2f | %.2f | %.0f%% | %.0f%% | %s |" % (k, " *" if len(v) < 20 else "", len(v), statistics.fmean(x["dec_net"] for x in v) / BB, statistics.fmean(x["cf_check"] for x in v) / BB,
                  statistics.fmean(est) if est else float("nan"), statistics.fmean(x["eq"] for x in v), 100 * statistics.fmean(x["called"] for x in v), 100 * statistics.fmean(x["raised"] for x in v),
                  ("%.1f" % (statistics.fmean(x["dec_net"] for x in rz) / BB)) if rz else "-"))
btbl("By line", lambda r: r["lab"])
btbl("By bet size / pot", lambda r: r["bucket"], order=BK[:4])
btbl("By made hand", lambda r: MADE[r["made"]], order=MADE)
btbl("By responding opponent type", lambda r: r["resp_type"])
rz = [r for r in bets if r["raised"]]
bm.append("\nRaised after the hero's bet: %d of %d (%.1f%%); mean net from the bet when raised %.1f BB (call %d, fold %d of them), when not raised %.1f BB." % (
    len(rz), len(bets), 100 * len(rz) / len(bets), statistics.fmean(r["dec_net"] for r in rz) / BB if rz else 0,
    sum(1 for r in rz if any(f["act"] == "call" and f["mid"] == r["mid"] and f["hand"] == r["hand"] for f in facing)),
    sum(1 for r in rz if any(f["act"] == "fold" and f["mid"] == r["mid"] and f["hand"] == r["hand"] for f in facing)),
    statistics.fmean(r["dec_net"] for r in bets if not r["raised"]) / BB))
(S2 / "results/autopsy/river_bets.md").write_text("\n".join(bm))
# ---------------- step 2: rules
byhand = collections.defaultdict(list)
for r in rows: byhand[(r["mid"], r["hand"])].append(r)
def apply(rule, seeds=None):
    """per hand delta (chips) of the first decision where rule(r) returns a delta"""
    out = []
    for k, rs in byhand.items():
        for r in rs:
            if seeds and not (seeds[0] <= r["seed"] <= seeds[1]): break
            d = rule(r)
            if d is not None:
                out.append((r["scen"], r["seed"], d)); break
    return out
def R1(r):   # raise facing a bet -> call
    return (r["cf_call"] - r["dec_net"]) if r["kind"] == "facing" and r["act"] == "raise" and r["made"] < 6 else None
def R1b(r):  # own river bet with less than a straight -> check through
    return (r["cf_check"] - r["dec_net"]) if r["kind"] == "open" and r["act"] == "raise" and r["made"] < 6 else None
def R2(r):
    return (-r["dec_net"]) if r["kind"] == "facing" and r["act"] == "call" and r["frac"] >= .8 and r["made"] <= 3 else None
def R3(r):
    return (-r["dec_net"]) if r["kind"] == "facing" and r["act"] == "call" and r["own_raised"] and r["made"] < 4 else None
def first(*fs):
    return lambda r: next((d for d in (f(r) for f in fs) if d is not None), None)
RULES = {"R1 never raise a river bet with < straight (call)": R1, "R1b never bet river with < straight (check through)": R1b, "R2 fold to bet >= 0.8 pot with one pair or worse": R2,
         "R3 fold to raise of own bet with < two pair": R3, "R4 = R1+R2+R3": first(R1, R2, R3), "R4b = R4 + R1b": first(R1b, R1, R2, R3)}
def bootv(deltas, scens, seeds=None, B=2000, seed=5):
    cl = [c for c in clusters if c[0] in scens and (not seeds or seeds[0] <= c[1] <= seeds[1])]
    v = np.zeros(len(cl)); ix = {c: i for i, c in enumerate(cl)}
    n = 0
    for sc, sd, d in deltas:
        if (sc, sd) in ix: v[ix[(sc, sd)]] += d; n += 1
    est = v.sum() / BB / (NOM * len(cl)) * 100
    rng = np.random.default_rng(seed); idx = rng.integers(0, len(cl), (B, len(cl)))
    m = v[idx].sum(1) / len(cl) / BB / NOM * 100
    lo, hi = np.percentile(m, [2.5, 97.5])
    return est, lo, hi, n
rm = ["Value = change in hero BB per 100 nominal hands if the rule had been applied to every river decision it touches (first firing decision per hand; the rest of the hand and all later hands unchanged; fold = 0 from that point; call/check counterfactuals exact from the cards under 'all live players match the bet / check through'). 95% CI bootstrap over seeds. n = hands touched.\n",
      "| rule | house | n | ref | n |", "|---|---|---|---|---|"]
out = {}
for name, f in RULES.items():
    dl = apply(f)
    h = bootv(dl, HOUSE); rf = bootv(dl, ["reference_bots"])
    out[name] = (h, rf)
    rm.append("| %s | %s | %d | %s | %d |" % (name, fmt(h[0], h[1], h[2], 2), h[3], fmt(rf[0], rf[1], rf[2], 2), rf[3]))
# R5: search on seeds 1-12
feats = []
MADEMAX = range(0, 8)
cands = []
for t in (0.0, 0.4, 0.8, 1.3, 99):
    for hmax in MADEMAX:
        for own in ("any", "yes", "no"):
            for mw in ("any", "hu", "multi"):
                cands.append(("fold when facing bet", t, hmax, own, mw))
for hmax in MADEMAX:
    for mw in ("any", "hu", "multi"):
        for lab in ("any", "L1792", "L1798"):
            cands.append(("check instead of betting", hmax, mw, lab))
def mk(c):
    if c[0].startswith("fold"):
        _, t, hmax, own, mw = c
        def f(r):
            if r["kind"] != "facing" or r["act"] != "call": return None
            if r["made"] > hmax: return None
            if t == 99:
                if not r["agg_allin"]: return None
            elif r["frac"] < t: return None
            if own == "yes" and not r["own_raised"]: return None
            if own == "no" and r["own_raised"]: return None
            if mw == "hu" and r["np_opp"] != 1: return None
            if mw == "multi" and r["np_opp"] == 1: return None
            return -r["dec_net"]
        return f
    _, hmax, mw, lab = c
    def f(r):
        if r["kind"] != "open" or r["act"] != "raise" or r["made"] > hmax: return None
        if mw == "hu" and r["np_opp"] != 1: return None
        if mw == "multi" and r["np_opp"] == 1: return None
        if lab != "any" and ("L" + str(r.get("line"))) != lab: return None
        return r["cf_check"] - r["dec_net"]
    return f
best = None
for c in cands:
    dl = apply(mk(c), (1, 12))
    if len(dl) < 40: continue
    s = sum(d for _, _, d in dl)
    if best is None or s > best[0]: best = (s, c, len(dl))
c = best[1]
desc = ("fold a river call facing a bet of >= %s x pot%s with made hand <= %s, own bet raised: %s, table: %s" % ("all-in" if c[1] == 99 else c[1], "", MADE[c[2]], c[3], c[4])) if c[0].startswith("fold") else ("check instead of betting the river with made hand <= %s, table %s, line %s" % (MADE[c[1]], c[2], c[3]))
f5 = mk(c)
rm.append("\n**R5**: best single cut chosen on seeds 1-12 (pooled house+ref, >= 40 hands touched; %d candidate cuts searched, so the train number is optimistic): *%s*.\n" % (len(cands), desc))
rm.append("| R5 | house | n | ref | n |\n|---|---|---|---|---|")
for nm, sd in (("chosen-on seeds 1-12 (train)", (1, 12)), ("evaluated on seeds 13-25 (test)", (13, 25))):
    dl = apply(f5, sd)
    h = bootv(dl, HOUSE, sd); rf = bootv(dl, ["reference_bots"], sd)
    out["R5 " + nm] = (h, rf)
    rm.append("| %s | %s | %d | %s | %d |" % (nm, fmt(h[0], h[1], h[2], 2), h[3], fmt(rf[0], rf[1], rf[2], 2), rf[3]))
(S2 / "results/autopsy/river_rules.md").write_text("\n".join(rm))
pickle.dump({"out": out, "worst": worst, "R5": desc}, open(S2 / "results/autopsy/river_rules.pkl", "wb"))
print("\n".join(md[-9:]))
