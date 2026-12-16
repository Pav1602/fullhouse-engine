"""Q3: price a 'call large bets / all-ins by equity vs the opponent's frequency-implied range' rule on OUR bots' decisions.
Facts about the data (verified in docs/season2/notes/real-data-seed-reconstruction.md and rechecked by the counts printed
here): hole cards are visible only at showdown. So our cards are known when we called to showdown, never when we folded.
Decision set: our bot (IveyBot, skantbot8), chip-tracked matches, facing a bet/raise with to_call>0 whose total on the street
is >= half the effective stack (min of our and the bettor's chips at street start), heads-up at the decision (live==2).
Rule: call iff equity vs range > price + margin, price = C/(P+C) (C our call, P pot before calling).
Range: top X% of combos by equity vs a random hand on the current board (preflop: 169-class table). X = (k + 5 f)/(n + 5),
k/n = opponent's large-bet events / decisions on this street in this match before this hand, f = field rate on the street
in the other matches. Rule touches only call/fold decisions; our raises/shoves are left alone.
Value: known-card calls the rule removes -> exact realised chips (end stack - stack before acting, sign flipped); also EV-model.
Unknown-card folds (adds) and unknown-card calls -> modelled: 60 sampled hands, bot assumed to call the top c fraction by the
same equity (c = its own call share among call/fold decisions in the same street class).
Run: .venv/bin/python -m tools.real_analysis.bust_q3 ; writes results/real_analysis/bust_q3_decisions.csv"""
import csv, math, os, random, bisect, statistics as stt
from collections import Counter, defaultdict
import eval7
from tools.real_analysis.bust_common import *
from tools.real_analysis import bigpot_common as BC

MARGINS = (0.03, 0.0, 0.06)
PRIOR = 5
NH = 60
CARD = {str(c): c for c in eval7.Deck().cards}
ALL = sorted(CARD)
RK = BC.preflop_rank()            # class -> (eq vs random, cum top pct, rank)
PRE_ORDER = sorted(RK, key=lambda c: RK[c][2])
hands, meta = load()
H = defaultdict(list)
for h in hands: H[h["mid"]].append(h)
for v in H.values(): v.sort(key=lambda x: x["hn"])

# ---------- opponent / field large-bet rates per street
ev_m = defaultdict(Counter)     # (mid, bot, street) -> {n, k}
tot_s = defaultdict(Counter); tot_ms = defaultdict(Counter)
for h in hands:
    for r in h["rows"]:
        if r["stack"] <= 0 or r["eff"] <= 0: continue
        sit = r["to_call"] > 0
        tot_s[(r["street"], sit)]["n"] += 1; tot_s[(r["street"], sit)]["k"] += r["large"]
        tot_ms[(h["mid"], r["street"], sit)]["n"] += 1; tot_ms[(h["mid"], r["street"], sit)]["k"] += r["large"]
hist = defaultdict(list)         # (mid,bot,street) -> [(hn, n, k)] per hand
for h in hands:
    c = defaultdict(Counter)
    for r in h["rows"]:
        if r["stack"] <= 0 or r["eff"] <= 0: continue
        c[(r["bot"], r["street"], r["to_call"] > 0)]["n"] += 1; c[(r["bot"], r["street"], r["to_call"] > 0)]["k"] += r["large"]
    for (b, s, sit), v in c.items():
        hist[(h["mid"], b, s, sit)].append((h["hn"], v["n"], v["k"]))


def opp_rate(mid, bot, street, hn, sit):
    """situation = the bettor's own decision type: opening a bet (nothing to call) or raising (facing a bet)"""
    n = k = 0
    for hh, nn, kk in hist.get((mid, bot, street, sit), []):
        if hh < hn: n += nn; k += kk
    fn = tot_s[(street, sit)]["n"] - tot_ms[(mid, street, sit)]["n"]; fk = tot_s[(street, sit)]["k"] - tot_ms[(mid, street, sit)]["k"]
    f = fk / fn
    return (k + PRIOR * f) / (n + PRIOR), n, k, f

# ---------- equity machinery
def combos_excl(dead):
    cs = [c for c in ALL if c not in dead]
    return [(a, b) for i, a in enumerate(cs) for b in cs[i + 1:]]


def rank_combos_postflop(board, rng):
    """combos sorted by equity vs random hand on this board (desc)."""
    bc = [CARD[x] for x in board]
    combos = combos_excl(set(board))
    need = 5 - len(board)
    eq = {c: 0.0 for c in combos}
    if need == 0: draws = [()]
    elif need == 1: draws = [(r,) for r in ALL if r not in board]
    else:
        deck = [r for r in ALL if r not in board]; draws = [tuple(rng.sample(deck, 2)) for _ in range(30)]
    for dr in draws:
        full = bc + [CARD[x] for x in dr]
        ds = set(dr)
        vals = {c: eval7.evaluate([CARD[c[0]], CARD[c[1]]] + full) for c in combos if c[0] not in ds and c[1] not in ds}
        sv = sorted(vals.values())
        n = len(sv)
        for c, v in vals.items():
            eq[c] += (bisect.bisect_left(sv, v) + 0.5 * (bisect.bisect_right(sv, v) - bisect.bisect_left(sv, v)) ) / n
    return sorted(combos, key=lambda c: -eq[c]), eq


def class_of(c):
    return BC.hole_class([c[0], c[1]])


def range_for(board, X, rng):
    if not board:
        combos = combos_excl(set())
        by = defaultdict(list)
        for c in combos: by[class_of(c)].append(c)
        out = []; cum = 0
        for cl in PRE_ORDER:
            if cum >= X * 1326: break
            out += by[cl]; cum += len(by[cl])
        return out
    order, _ = rank_combos_postflop(board, rng)
    return order[:max(1, math.ceil(X * len(order)))]


def eq_vs_range(hero, board, R, rng):
    hs = set(hero); bs = set(board)
    Rr = [c for c in R if c[0] not in hs and c[1] not in hs]
    if not Rr: return None
    hc = [CARD[x] for x in hero]; bc = [CARD[x] for x in board]
    need = 5 - len(board); w = 0.0; n = 0
    deck = [x for x in ALL if x not in hs and x not in bs]
    if need == 0:
        for o in Rr:
            hv = eval7.evaluate(hc + bc); ov = eval7.evaluate([CARD[o[0]], CARD[o[1]]] + bc)
            w += 1.0 if hv > ov else 0.5 if hv == ov else 0.0; n += 1
        return w / n
    ns = 40 if need <= 2 and board else 600
    for _ in range(ns):
        o = rng.choice(Rr)
        dk = [x for x in deck if x != o[0] and x != o[1]]
        dr = [CARD[x] for x in rng.sample(dk, need)]
        hv = eval7.evaluate(hc + bc + dr); ov = eval7.evaluate([CARD[o[0]], CARD[o[1]]] + bc + dr)
        w += 1.0 if hv > ov else 0.5 if hv == ov else 0.0; n += 1
    return w / n
# NB: for flop/turn one range-opp is sampled per runout (40 or 600 samples), cheaper than full enumeration; noise ~ +-0.05 per
# decision with known cards, averaged over 60 hero samples for unknown cards.

# ---------- decision set
P = []
nh_ours = Counter(); nh_by_mid = Counter(); excl = Counter()
for h in hands:
    if not meta[h["mid"]]["tracked"]: continue
    for b in h["start"]:
        if is_ours(b):
            nh_by_mid[h["mid"]] += 1
    for r in h["rows"]:
        if not (is_ours(r["bot"]) and r["big_face"] and r["stack"] > 0): continue
        if r["action"] not in ("call", "fold"):
            excl["raise/shove/check (rule does not touch)"] += 1; continue
        if r["live"] != 2:
            excl["multiway"] += 1; continue
        P.append((h, r))
print("our hand-entries (tracked matches):", sum(nh_by_mid.values()), " matches:", len(nh_by_mid))
print("decisions (HU, call/fold):", len(P), Counter((r["action"], "cards_known" if r["bot"] in h["revealed"] else "unknown") for h, r in P), "excluded:", dict(excl))
# bot call share per street class among HU call/fold decisions
cs = defaultdict(Counter)
for h, r in P:
    cs[(r["bot"], r["street"] == 0)][r["action"]] += 1
callshare = {k: v["call"] / (v["call"] + v["fold"]) for k, v in cs.items()}
print("bot call share (pre?) :", {(k[0][:8], k[1]): (round(v, 2), cs[k]["call"] + cs[k]["fold"]) for k, v in callshare.items()})

rows = []
for h, r in P:
    mid, hn = h["mid"], h["hn"]
    rng = random.Random("%s-%s-%s" % (mid, hn, r["idx"]))
    street = r["street"]; board = h["board"][: {0: 0, 1: 3, 2: 4, 3: 5}[street]]
    X, n, k, f = opp_rate(mid, r["bettor"], street, hn, r["bettor_row"]["to_call"] > 0)
    R = range_for(board, X, rng)
    C = min(r["to_call"], r["stack"]); Pot = r["pot"]
    price = C / (Pot + C)
    known = r["bot"] in h["revealed"]
    realised = h["end"][r["bot"]] - r["stack"]       # chips relative to folding at this decision
    d = dict(mid=mid, hn=hn, bot=r["bot"][:8], street=street, action=r["action"], known=known, pot=Pot, call=C, price=round(price, 4),
             face_allin=r["face_allin"], X=round(X, 4), opp_n=n, opp_k=k, field=round(f, 4), nR=len(R), realised=realised,
             parity=int(mid.replace("-", ""), 16) % 2, nhands=nh_by_mid[mid])
    if known:
        E = eq_vs_range(h["revealed"][r["bot"]], board, R, rng)
        d["E"] = E
        oc = h["revealed"].get(r["bettor"])
        d["E_act"] = eq_vs_range(h["revealed"][r["bot"]], board, [tuple(oc)], rng) if oc else None
        d["ev"] = None if E is None else E * Pot - (1 - E) * C
    else:
        allc = combos_excl(set(board))
        hero = rng.sample(allc, NH)
        Es = [eq_vs_range(list(x), board, R, rng) for x in hero]
        Es = sorted(e for e in Es if e is not None)
        d["Es"] = Es
        d["E"] = None
    rows.append(d)

def delta(d, margin):
    """returns (delta_chips_expected, delta_chips_realised_or_None, changed_expected)"""
    price = d["price"]; Pot, C = d["pot"], d["call"]
    thr = price + margin
    ev = lambda E: E * Pot - (1 - E) * C
    if d["known"]:
        if d["E"] is None: return 0.0, 0.0, 0.0
        removed = d["action"] == "call" and d["E"] <= thr
        if removed:
            return -ev(d["E"]), -d["realised"], 1.0
        return 0.0, 0.0, 0.0
    Es = d["Es"]
    c = callshare[(d["botfull"], d["street"] == 0)]
    q = Es[min(len(Es) - 1, int((1 - c) * len(Es)))]
    called = [e for e in Es if e >= q]; folded = [e for e in Es if e < q]
    if d["action"] == "fold" and folded:
        add = [e for e in folded if e > thr]
        return sum(ev(e) for e in add) / len(folded), None, len(add) / len(folded)
    if d["action"] == "call" and called:
        rem = [e for e in called if e <= thr]
        return -sum(ev(e) for e in rem) / len(called), None, len(rem) / len(called)
    return 0.0, None, 0.0

# restore full bot ids for callshare lookup
full = {}
for (h, r), d in zip(P, rows): d["botfull"] = r["bot"]

def boot(vals_by_match, B=4000, seed=21):
    ms = list(vals_by_match); rng = random.Random(seed); out = []
    for _ in range(B):
        s = n = 0
        for m in (rng.choice(ms) for _ in ms):
            s += vals_by_match[m][0]; n += vals_by_match[m][1]
        out.append(s / n)
    out.sort()
    return out[int(.025 * B)], out[int(.975 * B)]

res = {}
for margin in MARGINS:
    dm = defaultdict(lambda: [0.0, 0]); dr = defaultdict(lambda: [0.0, 0])
    for m, n in nh_by_mid.items(): dm[m][1] = n; dr[m][1] = n
    cnt = Counter(); chips = Counter()
    for d in rows:
        e, rl, ch = delta(d, margin)
        dm[d["mid"]][0] += e
        # "exact+model" variant: use realised chips where known, model elsewhere
        dr[d["mid"]][0] += (rl if rl is not None else e)
        side = "add" if d["action"] == "fold" else "remove"
        kind = "known" if d["known"] else "modelled"
        cnt[(side, kind)] += ch; chips[(side, kind)] += (rl if rl is not None else e)
        d["delta_%s" % margin] = e
    tot_n = sum(v[1] for v in dm.values())
    for nm, dd in (("EV-model all", dm), ("realised where known + model", dr)):
        v = sum(x[0] for x in dd.values()) / BB / tot_n * 100
        lo, hi = boot({m: (x[0] / BB, x[1]) for m, x in dd.items()})
        lo, hi = lo * 100, hi * 100
        halves = {}
        for par in (0, 1):
            sub = {m: x for m, x in dd.items() if int(m.replace("-", ""), 16) % 2 == par}
            halves[par] = (sum(x[0] for x in sub.values()) / BB / sum(x[1] for x in sub.values()) * 100, len(sub))
        print("margin %.2f | %-30s | %+.2f BB/100 hands, 95%% CI by match [%+.2f, %+.2f] | parity0 %+.2f (%d m) parity1 %+.2f (%d m)" % (
            margin, nm, v, lo, hi, halves[0][0], halves[0][1], halves[1][0], halves[1][1]))
    print("   changes (expected count): " + "; ".join("%s %s %.1f (chips %+.0f)" % (k[0], k[1], cnt[k], chips[k]) for k in sorted(cnt)))
# exact-only (known-card calls the rule removes, realised chips)
for margin in MARGINS:
    ex = [(d, delta(d, margin)) for d in rows if d["known"]]
    rem = [(d, x) for d, x in ex if x[2] > 0]
    print("margin %.2f exact part: %d known-card calls (of %d) removed; realised chips %+.0f (EV-model %+.0f); of the removed, %d won, %d lost" % (
        margin, len(rem), sum(1 for d in rows if d["known"] and d["action"] == "call"), sum(x[1] for _, x in rem), sum(x[0] for _, x in rem),
        sum(1 for d, _ in rem if d["realised"] > 0), sum(1 for d, _ in rem if d["realised"] <= 0)))
# descriptives
kn = [d for d in rows if d["known"] and d["E"] is not None]
print("\nknown-card calls: n=%d, mean E vs range %.3f, mean price %.3f; E below price+0.03: %d; realised chips of all those calls %+d (%.1f BB/100 hands)" % (
    len(kn), stt.mean(d["E"] for d in kn), stt.mean(d["price"] for d in kn), sum(1 for d in kn if d["E"] <= d["price"] + .03),
    sum(d["realised"] for d in kn), sum(d["realised"] for d in kn) / BB / sum(nh_by_mid.values()) * 100))
print("opponent range width X: median %.3f (p10 %.3f p90 %.3f)" % tuple(sorted(d["X"] for d in rows)[i] for i in (len(rows) // 2, len(rows) // 10, 9 * len(rows) // 10)))
fold = [d for d in rows if d["action"] == "fold"]
print("fold decisions: %d, mean price %.3f; mean over decisions of share of 60 random hands with E > price+0.03: %.3f" % (
    len(fold), stt.mean(d["price"] for d in fold), stt.mean(sum(1 for e in d["Es"] if e > d["price"] + .03) / len(d["Es"]) for d in fold)))
ka = [d for d in kn if d.get("E_act") is not None]
if ka:
    print("calibration on %d known-card calls: mean E vs implied range %.3f; mean E vs the actual opponent hand %.3f (MC)" % (len(ka), stt.mean(d["E"] for d in ka), stt.mean(d["E_act"] for d in ka)))
    print("   share of calls where our hand was actually ahead of price+0.03 (vs actual hand): %.2f ; rule says call: %.2f" % (
        sum(1 for d in ka if d["E_act"] > d["price"] + .03) / len(ka), sum(1 for d in ka if d["E"] > d["price"] + .03) / len(ka)))
keys = ["mid", "hn", "bot", "street", "action", "known", "pot", "call", "price", "face_allin", "X", "opp_n", "opp_k", "field", "nR", "realised", "E", "E_act"] + ["delta_%s" % m for m in MARGINS]
with open(os.path.join(OUT, "bust_q3_decisions.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
