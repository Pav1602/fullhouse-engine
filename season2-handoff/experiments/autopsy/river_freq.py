"""Step 4: opponents' river frequencies, hero equity by opponent type, and the frequency-range test -> results/autopsy/river_freq.md"""
import pickle, sys, collections, statistics, math
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from lib import *
from stats import *
import eval7
D = pickle.load(open(S2 / "results/autopsy/river_rows.pkl", "rb")); rows = D["rows"]; freq = D["freq"]
HR = pickle.load(open(S2 / "results/autopsy/rows.pkl", "rb"))["hero"]
clusters = sorted({(r["scen"], r["seed"]) for r in HR})
facing = [r for r in rows if r["kind"] == "facing"]; bets = [r for r in rows if r["kind"] == "open" and r["act"] == "raise"]
fc = collections.Counter(freq)
types = sorted({t for t, _, _ in freq})
BF = {}; RF = {}
for t in types:
    ob, oc = fc[(t, "open", "bet")], fc[(t, "open", "check")]
    fr, fcall, ff = fc[(t, "facing", "raise")], fc[(t, "facing", "call")], fc[(t, "facing", "fold")]
    BF[t] = ob / max(ob + oc, 1); RF[t] = fr / max(fr + fcall + ff, 1)
def pair_eq(hero, opp, board):
    h = eval7.evaluate([eval7.Card(c) for c in hero + board]); o = eval7.evaluate([eval7.Card(c) for c in opp + board])
    return 1.0 if h > o else (0.5 if h == o else 0.0)
# hero equity when called by / facing each type
called = collections.defaultdict(list); facedq = collections.defaultdict(list)
for r in bets:
    hole = dict(zip(r["opp_ids"], r["opp_holes"]))
    for b, a in r.get("resp", []):
        if a == "call" and b in hole: called[opp_type(b)].append(pair_eq(r["hole"], hole[b], r["board"]))
for r in facing:
    if r["agg_hole"]: facedq[r["agg_type"]].append(pair_eq(r["hole"], r["agg_hole"], r["board"]))
md = ["River behaviour by opponent type (900 matches, house and reference bots; hero decisions excluded). 'open' = the opponent could bet (checked to or first to act); 'facing' = a bet or raise was in front of it.\n",
      "| type | open decisions | bet freq | facing decisions | raise freq | hero eq when called by it (n) | hero eq when facing its bet (n) |", "|---|---|---|---|---|---|---|"]
for t in types:
    no = fc[(t, "open", "bet")] + fc[(t, "open", "check")]; nf = fc[(t, "facing", "raise")] + fc[(t, "facing", "call")] + fc[(t, "facing", "fold")]
    c = called.get(t, []); f = facedq.get(t, [])
    md.append("| %s | %d | %.1f%% | %d | %.1f%% | %s | %s |" % (t, no, 100 * BF[t], nf, 100 * RF[t], ("%.2f (%d)" % (statistics.fmean(c), len(c))) if c else "-", ("%.2f (%d)" % (statistics.fmean(f), len(f))) if f else "-"))
# range equity
RKS = "23456789TJQKA"
def range_eq(hole, board, X):
    used = set(hole + board)
    rest = [eval7.Card(r + s) for r in RKS for s in "shdc" if (r + s) not in used]
    bc = [eval7.Card(c) for c in board]; hs = eval7.evaluate([eval7.Card(c) for c in hole] + bc)
    sc = []
    for i in range(len(rest)):
        for j in range(i + 1, len(rest)):
            sc.append(eval7.evaluate([rest[i], rest[j]] + bc))
    sc.sort(reverse=True)
    k = max(1, int(math.ceil(X * len(sc))))
    top = sc[:k]
    return sum(1.0 if hs > s else (0.5 if hs == s else 0.0) for s in top) / k
for r in facing:
    X = RF[r["agg_type"]] if r["own_raised"] else BF[r["agg_type"]]
    r["X"] = X; r["req_eq"] = r["req"]
    r["range_eq"] = range_eq(r["hole"], r["board"], X)
# class D hands (fatal, called too light, river call)
fat = pickle.load(open(S2 / "results/autopsy/fatal_rows.pkl", "rb"))["fat"]
Dk = {(r["mid"], r["hand"]) for r in fat if r["cls"].startswith("D")}
fk = {}
for r in facing:
    if r["act"] == "call": fk[(r["mid"], r["hand"])] = r
dd = [fk[k] for k in Dk if k in fk]
md.append("\n**Frequency-range test.** The opponent's range is its top X% of 2-card hands on this exact board (X = its river bet frequency when the hero faces a first bet, its raise frequency when the hero faces a raise of its own bet); hero equity vs that range is compared with the pot odds.\n")
md.append("| set | n | mean X | bot's estimate | equity vs top-X% range | exact eq vs actual hand | pot-odds req | range eq < req (would fold) | exact eq < req |\n|---|---|---|---|---|---|---|---|---|")
def line(nm, v):
    est = [x["est"] for x in v if isinstance(x.get("est"), (int, float))]
    md.append("| %s | %d | %.2f | %.2f | %.2f | %.2f | %.2f | %.0f%% | %.0f%% |" % (nm, len(v), statistics.fmean(x["X"] for x in v), statistics.fmean(est), statistics.fmean(x["range_eq"] for x in v), statistics.fmean(x["eq"] for x in v),
              statistics.fmean(x["req"] for x in v), 100 * statistics.fmean(x["range_eq"] < x["req"] for x in v), 100 * statistics.fmean(x["eq"] < x["req"] for x in v)))
line("river calls in the fatal 'called too light' hands", dd)
line("all hero river calls", [r for r in facing if r["act"] == "call"])
line("all hero river folds", [r for r in facing if r["act"] == "fold"])
# policy value
def pol(f):
    out = []
    for r in facing:
        fold = f(r)
        if fold and r["act"] == "call": out.append((r["scen"], r["seed"], -r["dec_net"]))
        elif (not fold) and r["act"] == "fold": out.append((r["scen"], r["seed"], r["cf_call"]))
    return out
def bootv(deltas, scens, B=2000):
    cl = [c for c in clusters if c[0] in scens]; ix = {c: i for i, c in enumerate(cl)}
    v = np.zeros(len(cl)); n = 0
    for sc, sd, d in deltas:
        if (sc, sd) in ix: v[ix[(sc, sd)]] += d; n += 1
    est = v.sum() / BB / (NOM * len(cl)) * 100
    idx = np.random.default_rng(3).integers(0, len(cl), (B, len(cl))); m = v[idx].sum(1) / len(cl) / BB / NOM * 100
    lo, hi = np.percentile(m, [2.5, 97.5]); return est, lo, hi, n
md.append("\n**Policy value** (river decisions facing a bet; change in hero BB per 100 nominal hands vs what the bot did; later hands unchanged; n = decisions changed)\n\n| policy | house | n | ref | n |\n|---|---|---|---|---|")
for nm, f in (("call iff equity vs top-X% range >= pot odds", lambda r: r["range_eq"] < r["req"]),
              ("same, range = top 2X%", None), ("oracle: call iff exact equity vs the actual hand >= pot odds (upper bound, not usable)", lambda r: r["eq"] < r["req"])):
    if f is None:
        for r in facing:
            r["range_eq2"] = range_eq(r["hole"], r["board"], min(1.0, 2 * r["X"]))
        f = lambda r: r["range_eq2"] < r["req"]
    dl = pol(f); h = bootv(dl, HOUSE); rf = bootv(dl, ["reference_bots"])
    md.append("| %s | %s | %d | %s | %d |" % (nm, fmt(h[0], h[1], h[2], 2), h[3], fmt(rf[0], rf[1], rf[2], 2), rf[3]))
(S2 / "results/autopsy/river_freq.md").write_text("\n".join(md)); print("\n".join(md))
