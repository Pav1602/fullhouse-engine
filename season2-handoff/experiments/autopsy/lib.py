"""Shared parsing for the autopsy. Raw match files: results/autopsy/raw/*.json (written by worker.py)."""
import json, sys, itertools
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
import eval7
from bench.decks import deal

BB = 100
RAW = S2 / "results/autopsy/raw"
NBOARD = {"preflop": 0, "flop": 3, "turn": 4, "river": 5}
CAT = ["High Card", "Pair", "Two Pair", "Trips", "Straight", "Flush", "Full House", "Quads", "Straight Flush"]
RK = "23456789TJQKA"


def opp_type(bid):
    b = bid.split("_")[0] if bid.startswith("nlhe6") else bid
    if b.startswith("nlhe6-"):
        return b.split("-")[1]
    return "ref:" + b


def preflop_class(hole):
    a, b = sorted(hole, key=lambda c: -RK.index(c[0]))
    r1, r2, suited = a[0], b[0], a[1] == b[1]
    hi, lo = RK.index(r1), RK.index(r2)
    s = r1 + r2 + ("" if r1 == r2 else ("s" if suited else "o"))
    if r1 == r2:
        g = "pair high (TT+)" if hi >= RK.index("T") else ("pair mid (66-99)" if hi >= RK.index("6") else "pair low (22-55)")
    elif hi == 12 and suited:
        g = "Axs"
    elif hi == 12:
        g = "Axo"
    elif lo >= RK.index("T"):
        g = "broadway"
    elif suited and hi - lo <= 2 and hi >= RK.index("5"):
        g = "suited connector/gapper"
    elif suited:
        g = "other suited"
    else:
        g = "other offsuit"
    return s, g


def cat_of(hole, board):
    cs = [eval7.Card(c) for c in hole + board]
    return CAT.index(str(eval7.handtype(eval7.evaluate(cs))))


def made_label(hole, board):
    """postflop made-hand label; 'board only' when hole cards add nothing over the board category"""
    if not board:
        return "preflop"
    c = cat_of(hole, board)
    cb = cat_of(board[:2] + board[2:], []) if False else None
    cs_b = eval7.handtype(eval7.evaluate([eval7.Card(x) for x in board])) if len(board) >= 5 else None
    base = None
    if len(board) >= 5:
        base = CAT.index(str(cs_b))
    elif len(board) >= 3:
        # category of the board alone (pad-free): count ranks
        from collections import Counter
        rc = sorted(Counter(x[0] for x in board).values(), reverse=True)
        base = 3 if rc[0] == 3 else (1 if rc[0] == 2 else 0)
        if rc[0] == 4:
            base = 7
    lab = CAT[c]
    if c == 1:
        # pair: does it use a hole card?
        bo = sorted(board, key=lambda x: -RK.index(x[0]))
        hr = [h[0] for h in hole]
        pr = [r for r in set(x[0] for x in board + hole) if sum(1 for x in board + hole if x[0] == r) == 2]
        pr = pr[0] if pr else None
        if pr in hr:
            if hole[0][0] == hole[1][0]:
                top = max(RK.index(x[0]) for x in board)
                lab = "Pair: overpair" if RK.index(pr) > top else "Pair: underpair"
            else:
                top = max(RK.index(x[0]) for x in board)
                lab = "Pair: top pair" if RK.index(pr) == top else "Pair: mid/bottom pair"
        else:
            lab = "High Card (pair on board)"
    elif base is not None and c == base and c in (0, 3):
        lab = CAT[c] + (" (board)" if c == 3 else "")
    return lab


def is_made_value(hole, board):
    """postflop: hero holds a pair using a hole card, or better by hole cards; preflop: pair / Ax / both >= T / suited K9+"""
    if not board:
        s, g = preflop_class(hole)
        return g in ("pair high (TT+)", "pair mid (66-99)", "pair low (22-55)", "Axs", "Axo", "broadway")
    lab = made_label(hole, board)
    return not (lab.startswith("High Card") or lab == "preflop")


def parse_hand(m, h):
    """Full parse of one hand record from a raw match dict. Returns dict."""
    ids = h["alive"]
    n = len(ids)
    d = deal(m["seed"], h["n"], n)
    hole = {b: d["hole"][i] for i, b in enumerate(ids)}
    board5 = d["board"]
    seat_of = {b: i for i, b in enumerate(ids)}
    cur = 0
    bet = [0] * n
    inv = [0] * n
    folded = [False] * n
    acts = []
    allin = False
    last_agg = None
    street = "preflop"
    nevent = 0
    for e in h["ev"]:
        if e[0] == "b":
            _, s, st, kind, amt = e
            bet[s] += amt; inv[s] += amt; cur = max(cur, bet[s])
            if amt >= h["start"][ids[s]]:
                allin = True
        elif e[0] == "s":
            street = e[1]
            if street != "preflop":
                bet = [0] * n; cur = 0
        else:
            _, s, st, kind, amt, pot_after, stack_after = e
            street = st
            owed = cur - bet[s]
            chips = 0; role = kind
            if kind == "call":
                chips = amt; bet[s] += chips; role = "call"
            elif kind == "raise":
                chips = amt - bet[s]; role = "bet" if cur == 0 else "raise"; bet[s] = amt; cur = amt; last_agg = s
            elif kind == "all_in":
                tot = amt; chips = tot - bet[s]
                if tot > cur:
                    role = "bet" if cur == 0 else "raise"; cur = tot; last_agg = s
                else:
                    role = "call"
                bet[s] = tot
            elif kind == "fold":
                folded[s] = True
            inv[s] += chips
            if stack_after == 0 and kind != "fold":
                allin = True
            acts.append({"i": nevent, "seat": s, "street": st, "kind": kind, "role": role, "chips": chips,
                         "pot_after": pot_after, "stack_after": stack_after, "owed": owed, "cur": cur})
            nevent += 1
    final = h["final"]
    net = {b: final[b] - h["start"][b] for b in ids}
    return {"ids": ids, "n": n, "hole": hole, "board5": board5, "acts": acts, "inv": inv, "allin": allin,
            "last_agg": last_agg, "net": net, "end_street": acts[-1]["street"] if acts else "preflop",
            "showdown": h["showdown"], "pot": h["pot"], "start": h["start"], "final": final, "seat_of": seat_of,
            "folded_final": folded}


def exact_equity(hero, opps, board):
    """hero share of the pot vs the given opponent hands, exact enumeration of the runouts (ties split)."""
    hc = [eval7.Card(c) for c in hero]
    oc = [[eval7.Card(c) for c in o] for o in opps]
    bc = [eval7.Card(c) for c in board]
    used = set(map(str, hc + bc + [c for o in oc for c in o]))
    rest = [eval7.Card(r + s) for r in RK for s in "shdc" if (r + s) not in used]
    need = 5 - len(bc)
    tot = 0.0; cnt = 0
    for run in itertools.combinations(rest, need):
        b = bc + list(run)
        hs = eval7.evaluate(hc + b)
        best = 0; tie = 1; lose = False
        for o in oc:
            os_ = eval7.evaluate(o + b)
            if os_ > hs:
                lose = True; break
            if os_ == hs:
                tie += 1
        cnt += 1
        if not lose:
            tot += 1.0 / tie
    return tot / cnt
