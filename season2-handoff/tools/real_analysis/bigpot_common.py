"""Shared helpers for the big-pot audit (bigpot_q*.py). Single process, light CPU.
Uses eg_build.build() (106 matches, same exclusions as the endgame notes) and only hands with hands_ok.
Per-hand derived data: contributions, payouts, net chips, contested pot (uncalled excess removed), all-in flags,
showdown set, first all-in street, last aggressor."""
from __future__ import annotations
import os, sys, pickle, itertools, random
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from collections import Counter, defaultdict
import eval7
from tools.real_analysis.eg_build import build
from tools.real_analysis.eg_common import is_ours

AN = os.path.join(ROOT, "data", "real_s1", "analysis")
CACHE = "/tmp/claude-1000/s/607335823378/scratchpad/bigpot_cache.pkl"
BB = 100
RANKS = "23456789TJQKA"
RV = {r: i for i, r in enumerate(RANKS)}


def street_board(h_board, street):
    return h_board[: {0: 0, 1: 3, 2: 4, 3: 5}[street]]


def is_aggr(a):
    return a.action in ("raise", "all_in") and a.raise_to > a.cur_bet_before


def derive(m, h):
    """one dict per hand"""
    contrib = Counter()
    for a in h.acts:
        contrib[a.bot_id] += a.put
    pay = Counter()
    for w in h.winners:
        pay[w["bot_id"]] += w["amount"]
    start = {s["bot_id"]: s["stack"] for s in h.seats}
    net = {b: pay[b] - contrib[b] for b in start}
    cs = sorted(contrib.values(), reverse=True)
    uncalled = (cs[0] - cs[1]) if len(cs) > 1 and cs[0] > cs[1] else 0
    contested = sum(cs) - uncalled
    folded = {a.bot_id for a in h.acts if a.action == "fold"}
    alive = [b for b in start if b not in folded]
    allin_players = []
    first_allin_street = None
    for a in h.acts:
        if a.all_in_after and a.put > 0:
            allin_players.append((a.bot_id, a.street))
            if first_allin_street is None:
                first_allin_street = a.street
    return dict(mid=m["mid"], tracked=m["chip_tracked"], src=m["src"], target=m["target"], hn=h.hand_num, h=h,
                n=len(h.seats), contrib=dict(contrib), pay=dict(pay), net=net, start=start, contested=contested,
                pot=h.pot, alive=alive, allin=allin_players, first_allin_street=first_allin_street,
                sum_ok=(sum(contrib.values()) == h.pot), sd=len(h.revealed) >= 2)


def load():
    if os.path.exists(CACHE):
        return pickle.load(open(CACHE, "rb"))
    M, _, _ = build()
    out = []
    for m in M:
        for h in m["hands"]:
            if not m["hands_ok"].get(h.hand_num):
                continue
            out.append(derive(m, h))
    meta = {m["mid"]: dict(target=m["target"], fin=m["fin"], names=m["names"], tracked=m["chip_tracked"], src=m["src"]) for m in M}
    pickle.dump((out, meta), open(CACHE, "wb"))
    return out, meta


# ---------------------------------------------------------------- equity
def layers_for(d):
    """pot layers among players still alive at the end (showdown candidates). returns [(amount, [eligible bots])]"""
    contrib = d["contrib"]
    alive = [b for b in d["alive"] if b in contrib]
    levels = sorted({contrib[b] for b in alive})
    lay, lo = [], 0
    for hi in levels:
        amt = sum(min(c, hi) - min(c, lo) for c in contrib.values())
        el = [b for b in alive if contrib[b] >= hi]
        if amt > 0 and el:
            lay.append((amt, el))
        lo = hi
    return lay


def C(x):
    return eval7.Card(x)


def runouts(deadcards, board, nsamp, rng):
    need = 5 - len(board)
    if need == 0:
        yield []
        return
    used = {str(c) for c in deadcards} | {str(c) for c in board}
    deck = [c for c in eval7.Deck().cards if str(c) not in used]
    from math import comb
    if comb(len(deck), need) <= nsamp:
        for combo in itertools.combinations(deck, need):
            yield list(combo)
    else:
        for _ in range(nsamp):
            yield rng.sample(deck, need)


def event_equity(d, board_cards, nsamp=20000, seed=7):
    """expected payout per bot and main-pot share given revealed hole cards and the board known at the all-in moment.
    returns (exp_pay {bot: chips}, main_share {bot: prob}) over showdown players (revealed)."""
    h = d["h"]
    holes = {b: [C(x) for x in c] for b, c in h.revealed.items()}
    lay = layers_for(d)
    # keep layers whose eligible are all revealed
    bots = list(holes)
    board = [C(x) for x in board_cards]
    dead = [c for hc in holes.values() for c in hc]
    rng = random.Random(seed)
    exp = Counter(); share = Counter(); n = 0
    for ro in runouts(dead, board, nsamp, rng):
        full = board + ro
        val = {b: eval7.evaluate(holes[b] + full) for b in bots}
        n += 1
        for li, (amt, el) in enumerate(lay):
            el2 = [b for b in el if b in val]
            if not el2:
                continue
            best = max(val[b] for b in el2)
            w = [b for b in el2 if val[b] == best]
            for b in w:
                exp[b] += amt / len(w)
                if li == 0:
                    share[b] += 1 / len(w)
    return {b: exp[b] / n for b in bots}, {b: share[b] / n for b in bots}


# ---------------------------------------------------------------- preflop classes
def hole_class(cards):
    a, b = cards[0], cards[1]
    ra, rb = RV[a[0]], RV[b[0]]
    if ra < rb:
        a, b, ra, rb = b, a, rb, ra
    if ra == rb:
        return a[0] + b[0]
    return a[0] + b[0] + ("s" if a[1] == b[1] else "o")


def class_combos(cl):
    return 6 if len(cl) == 2 else (4 if cl[2] == "s" else 12)


def all_classes():
    out = []
    for i in range(12, -1, -1):
        for j in range(i, -1, -1):
            if i == j:
                out.append(RANKS[i] * 2)
            else:
                out.append(RANKS[i] + RANKS[j] + "s")
                out.append(RANKS[i] + RANKS[j] + "o")
    return out


def class_cards(cl):
    """canonical two cards for a class"""
    if len(cl) == 2:
        return [cl[0] + "s", cl[1] + "h"]
    return [cl[0] + "s", cl[1] + ("s" if cl[2] == "s" else "h")]


def preflop_rank(nsamp=40000, seed=11):
    """class -> (equity vs random hand, percentile top-share, ordered). cached csv."""
    path = os.path.join(AN, "bigpot_preflop_rank.csv")
    if os.path.exists(path):
        import csv
        rows = list(csv.DictReader(open(path)))
        return {r["cls"]: (float(r["eq_random"]), float(r["top_pct"]), int(r["rank"])) for r in rows}
    rng = random.Random(seed)
    res = {}
    for cl in all_classes():
        hero = [C(x) for x in class_cards(cl)]
        used = {str(c) for c in hero}
        deck = [c for c in eval7.Deck().cards if str(c) not in used]
        w = 0.0
        for _ in range(nsamp):
            s = rng.sample(deck, 7)
            hv = eval7.evaluate(hero + s[2:]); ov = eval7.evaluate(s[:2] + s[2:])
            w += 1.0 if hv > ov else (0.5 if hv == ov else 0.0)
        res[cl] = w / nsamp
    order = sorted(res, key=lambda c: -res[c])
    cum = 0; out = {}
    import csv
    with open(path, "w", newline="") as fh:
        wr = csv.writer(fh); wr.writerow(["rank", "cls", "eq_random", "combos", "top_pct"])
        for i, cl in enumerate(order, 1):
            k = class_combos(cl)
            top = (cum + k / 2) / 1326   # mid-point percentile of the class
            cum += k
            wr.writerow([i, cl, round(res[cl], 4), k, round(100 * (cum / 1326), 2)])
            out[cl] = (res[cl], 100 * cum / 1326, i)
    return out


# ---------------------------------------------------------------- postflop hand class
def made_class(hole, board):
    """label of what the hole cards make on this board (rank-count logic, hole involvement required)"""
    hr = [RV[c[0]] for c in hole]
    br = [RV[c[0]] for c in board]
    cards = [eval7.Card(c) for c in list(hole) + list(board)]
    allr = Counter(hr + br)
    htype = eval7.handtype(eval7.evaluate(cards))
    bcnt = Counter(br)
    if htype in ("Straight Flush", "Quads", "Full House", "Flush"):
        if htype == "Flush":
            suits = Counter(c[1] for c in list(hole) + list(board))
            s = [k for k, v in suits.items() if v >= 5][0]
            if not any(c[1] == s for c in hole):
                return "nothing"
        elif htype in ("Full House", "Quads"):
            # board-only hand makes it? (board trips/quads/full house) -> hole must add something
            if max(bcnt.values()) >= 3 and not (hr[0] in bcnt or hr[1] in bcnt or hr[0] == hr[1]):
                return "nothing"
        return "flush_plus"
    if htype == "Straight":
        return "straight"
    if htype == "Trips":
        t = [r for r, v in allr.items() if v >= 3][0]
        inh = sum(1 for r in hr if r == t)
        return "set" if inh == 2 else ("trips" if inh == 1 else "nothing")
    if htype == "Two Pair":
        prs = sorted([r for r, v in allr.items() if v >= 2], reverse=True)[:2]
        inh = [r for r in prs if r in hr]
        if len(inh) == 2:
            return "two_pair"
        if len(inh) == 1:
            return pair_label(inh[0], hr, br, paired_board=True)
        return "nothing"
    if htype == "Pair":
        p = [r for r, v in allr.items() if v >= 2][0]
        if p in hr:
            return pair_label(p, hr, br)
        return "nothing"
    return "nothing"


def pair_label(p, hr, br, paired_board=False):
    pocket = hr[0] == hr[1]
    sb = sorted(set(br), reverse=True)
    if pocket:
        if p > sb[0]:
            lab = "overpair"
        elif p < sb[-1]:
            lab = "underpair"
        else:
            lab = "pair_mid"
    else:
        rk = sb.index(p) if p in sb else 99
        lab = "top_pair" if rk == 0 else ("pair_second" if rk == 1 else "pair_low")
    return lab


def draws(hole, board):
    """draw label at flop/turn: 'FD', 'SD' (open-ended or gutshot), 'FD+SD', '' ; hole involvement required."""
    if len(board) >= 5:
        return ""
    cards = list(hole) + list(board)
    suits = Counter(c[1] for c in cards)
    fd = any(v == 4 and any(c[1] == s for c in hole) for s, v in suits.items())
    ranks = {RV[c[0]] for c in cards}
    hr = {RV[c[0]] for c in hole}
    if 12 in ranks:
        ranks = ranks | {-1}
        if 12 in hr:
            hr = hr | {-1}
    sd = False
    for lo in range(-1, 9):
        win = set(range(lo, lo + 5))
        have = win & ranks
        if len(have) == 4 and (have & hr):
            sd = True
    # already a straight: not a draw
    for lo in range(-1, 9):
        if set(range(lo, lo + 5)) <= ranks:
            sd = False
    return "FD+SD" if fd and sd else ("FD" if fd else ("SD" if sd else ""))


def nice_pct(x, n):
    return f"{100 * x / n:.1f}%" if n else "-"
