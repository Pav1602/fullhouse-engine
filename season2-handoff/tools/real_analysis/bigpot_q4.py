"""Q4: postflop called bets/shoves that reached showdown: hand classes by role, street, size.
Unit: per (hand, street) the last aggressive action by a showdown player that was called by >=1 showdown player.
size = that player's street total (raise_to) / pot at the start of the street. 'shove' = all-in.
Run: .venv/bin/python -m tools.real_analysis.bigpot_q4"""
import csv, os
from collections import Counter, defaultdict
from tools.real_analysis.bigpot_common import *

D, META = load()
ORDER = ["nothing", "nothing+draw", "underpair", "pair_low", "pair_mid", "pair_second", "top_pair", "overpair", "two_pair", "trips", "set", "straight", "flush_plus"]
GROUP = {"nothing": "air", "nothing+draw": "air+draw", "underpair": "weak pair", "pair_low": "weak pair", "pair_mid": "weak pair", "pair_second": "mid pair", "top_pair": "top pair+", "overpair": "top pair+",
         "two_pair": "two pair+", "trips": "two pair+", "set": "two pair+", "straight": "two pair+", "flush_plus": "two pair+"}


def cls_at(hole, board):
    c = made_class(hole, board)
    if c == "nothing" and draws(hole, board):
        return "nothing+draw"
    return c


def size_bin(r, shove):
    if shove:
        return "shove"
    return "<0.4" if r < 0.4 else ("0.4-0.75" if r < 0.75 else ("0.75-1.25" if r < 1.25 else ">1.25"))


def events():
    ev = []
    for d in D:
        h = d["h"]
        if not d["sd"]:
            continue
        for s in (1, 2, 3):
            A = [a for a in h.acts if a.street == s]
            if not A:
                continue
            p0 = A[0].pot_before
            agg = [a for a in A if is_aggr(a) and a.bot_id in h.revealed]
            if not agg or p0 <= 0:
                continue
            a = agg[-1]
            callers = [x.bot_id for x in A if x.idx > a.idx and x.action in ("call", "all_in") and x.put > 0 and x.bot_id in h.revealed and x.bot_id != a.bot_id]
            if not callers:
                continue
            board = street_board(h.board, s)
            ratio = a.raise_to / p0
            shove = (a.action == "all_in" or a.all_in_after)
            sb = size_bin(ratio, shove)
            # winner flags: did aggressor win the showdown? use hand ranks
            full = [eval7.Card(x) for x in h.board]
            val = {b: eval7.evaluate([eval7.Card(x) for x in h.revealed[b]] + full) for b in h.revealed}
            def beat(b1, b2): return (val[b1] > val[b2]) + 0.5 * (val[b1] == val[b2])
            cl_a = cls_at(h.revealed[a.bot_id], board)
            ev.append(dict(mid=d["mid"], hn=d["hn"], street=s, role="aggressor", bot=a.bot_id, ratio=round(ratio, 2), bin=sb, shove=shove, cls=cl_a, grp=GROUP[cl_a],
                           draw=draws(h.revealed[a.bot_id], board), ours=is_ours(a.bot_id), nsd=len(h.revealed), n=d["n"],
                           won=sum(beat(a.bot_id, c) for c in callers) / len(callers), stack_bb=round(a.stack_before / BB), put=a.put, p0=p0))
            for c in set(callers):
                cl = cls_at(h.revealed[c], board)
                ev.append(dict(mid=d["mid"], hn=d["hn"], street=s, role="caller", bot=c, ratio=round(ratio, 2), bin=sb, shove=shove, cls=cl, grp=GROUP[cl],
                               draw=draws(h.revealed[c], board), ours=is_ours(c), nsd=len(h.revealed), n=d["n"], won=beat(c, a.bot_id), stack_bb=0, put=0, p0=p0))
    return ev


if __name__ == "__main__":
    ev = events()
    print("events", len(ev), Counter(e["role"] for e in ev), "bet-called units", sum(e["role"] == "aggressor" for e in ev))
    with open(os.path.join(AN, "bigpot_q4_events.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ev[0])); w.writeheader(); w.writerows(ev)
    GR = ["air", "air+draw", "weak pair", "mid pair", "top pair+", "two pair+"]
    tabs = []
    def tab(rows, label):
        n = len(rows)
        c = Counter(e["grp"] for e in rows)
        cc = Counter(e["cls"] for e in rows)
        win = sum(e["won"] for e in rows) / n if n else 0
        line = [label, n] + [round(100 * c[g] / n) if n else "" for g in GR] + [round(100 * win)]
        tabs.append(line + [dict(cc)])
        return line
    print("label n | " + " | ".join(GR) + " | win%   (percent of role-events by class group)")
    for role in ("aggressor", "caller"):
        for s in (1, 2, 3):
            for sbin in ("<0.75", "large", "shove", "all"):
                if sbin == "<0.75":
                    f = lambda e: e["bin"] in ("<0.4", "0.4-0.75")
                elif sbin == "large":
                    f = lambda e: e["bin"] in ("0.75-1.25", ">1.25")
                elif sbin == "shove":
                    f = lambda e: e["bin"] == "shove"
                else:
                    f = lambda e: True
                rows = [e for e in ev if e["role"] == role and e["street"] == s and f(e)]
                if rows:
                    print(tab(rows, f"{role}|{['','flop','turn','river'][s]}|{sbin}")[:-0 or None])
    with open(os.path.join(AN, "bigpot_q4_classes.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["label", "n"] + GR + ["win_pct", "detail"]); w.writerows(tabs)
    # finer: by exact bin
    print("\nby bin (all streets) caller group shares")
    for sbin in ("<0.4", "0.4-0.75", "0.75-1.25", ">1.25", "shove"):
        rows = [e for e in ev if e["role"] == "caller" and e["bin"] == sbin]
        if rows:
            print(tab(rows, f"caller|{sbin}")[:-1])
    for sbin in ("<0.4", "0.4-0.75", "0.75-1.25", ">1.25", "shove"):
        rows = [e for e in ev if e["role"] == "aggressor" and e["bin"] == sbin]
        if rows:
            print(tab(rows, f"aggr|{sbin}")[:-1])
    # bluff rate on river large bet/shove when called
    print("\nriver large bets/shoves called (aggressor hand): air share = bluff")
    for lab, f in (("large non-shove", lambda e: e["bin"] in ("0.75-1.25", ">1.25")), ("shove", lambda e: e["bin"] == "shove"), ("any >=0.75 or shove", lambda e: e["bin"] in ("0.75-1.25", ">1.25", "shove")), ("small <0.75", lambda e: e["bin"] in ("<0.4", "0.4-0.75"))):
        rows = [e for e in ev if e["role"] == "aggressor" and e["street"] == 3 and f(e)]
        n = len(rows)
        if n:
            air = sum(e["cls"] == "nothing" for e in rows); weak = sum(e["grp"] in ("air", "weak pair") for e in rows)
            lost = sum(e["won"] == 0 for e in rows)
            # Wilson 95%
            p = air / n; z = 1.96; ci = ((p + z * z / (2 * n) - z * ((p * (1 - p) + z * z / (4 * n)) / n) ** .5) / (1 + z * z / n), (p + z * z / (2 * n) + z * ((p * (1 - p) + z * z / (4 * n)) / n) ** .5) / (1 + z * z / n))
            print("  %-22s n=%3d air(bluff) %d = %.0f%% (Wilson %.0f-%.0f)  air or weak pair %d = %.0f%%  bettor lost showdown %.0f%%" % (lab, n, air, 100 * p, 100 * ci[0], 100 * ci[1], weak, 100 * weak / n, 100 * lost / n))
    # light calling summary: callers of large bets/shoves holding air or weak pair, by street
    print("\ncallers of >=0.75 pot or shove: weak holdings")
    for s in (1, 2, 3):
        rows = [e for e in ev if e["role"] == "caller" and e["street"] == s and e["bin"] in ("0.75-1.25", ">1.25", "shove")]
        n = len(rows)
        if n:
            print("  street", s, "n", n, "air %.0f%% air+draw %.0f%% weak pair %.0f%% mid pair %.0f%% top pair+ %.0f%% two pair+ %.0f%%  caller won %.0f%%" % tuple(
                [100 * sum(e["grp"] == g for e in rows) / n for g in GR] + [100 * sum(e["won"] for e in rows) / n]))
    # shove by bot of postflop: ours
    mine = [e for e in ev if e["ours"]]
    print("\nours:", len(mine), Counter((e["role"], e["bin"]) for e in mine))
