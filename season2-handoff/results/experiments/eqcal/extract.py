"""Extract one row per hero post-flop call / bet / raise from full-card match records, with true equity.

  nice -n 19 .venv/bin/python results/experiments/eqcal/extract.py SOURCE OUT.jsonl.gz [workers=2] [glob]
  SOURCE: bust (results/experiments/bust/raw2, ghost + house, hero ev3g_debug, seeds 201-212)
          pp   (results/experiments/postflop_pricing/base, ghost + house + ref, hero ev3g, seeds 301-306)
          fc   (results/experiments/forecast/bust/raw, rival field, hero ev3g_debug, seeds 401-416)
          rec:DIR  (any directory of forecast/bust worker.py records; family from the record's tag)

Row fields: src, fam, mid, seed, hand (hand_id), k (hero decision index in the hand), street, hole, board, pot (before acting), owed,
my_bet, cur_bet, stack (before acting), inv (chips in the hand before acting), S0 (hand-start stack), act (call|raise|bet), add (chips
put in by this action), n_opp (opponents not folded), pre (preflop raises), agg (opponents' post-flop bets/raises so far), band
(face band when owed>0 else size band; 4 = raise of our bet / our raise over a bet), multi, rr, cls, cell_face, cell_bet, own (base's
own equity, when logged), p_live (true equity vs every opponent still in), p_called (true equity vs the opponents who called or raised
our bet/raise; None when nobody did), trig (the eq_cal trigger), net (hero's chips won in the hand), allin_price (price of the all-in a
raise leads to), call_price (price of calling now).
True equity: exact when at most two board cards are to come (all flops included: every turn+river pair is enumerated).
"""
import glob, gzip, itertools, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
import eval7
from s9 import eq_cal as E

RK = "23456789TJQKA"
CARDS = {r + s: eval7.Card(r + s) for r in RK for s in "shdc"}
SRC = {"bust": (S2 / "results/experiments/bust/raw2", "*.json.gz"),
       "pp": (S2 / "results/experiments/postflop_pricing/base", "*.json.gz"),
       "fc": (S2 / "results/experiments/forecast/bust/raw", "*.json.gz")}


def equity(hero, opps, board):
    used = set(hero + board + [c for o in opps for c in o])
    rest = [CARDS[c] for c in CARDS if c not in used]
    h = [CARDS[c] for c in hero]
    os_ = [[CARDS[c] for c in o] for o in opps]
    b = [CARDS[c] for c in board]
    tot = n = 0
    for run in itertools.combinations(rest, 5 - len(b)):
        bb = b + list(run)
        hs = eval7.evaluate(h + bb)
        tie, lose = 1, False
        for o in os_:
            v = eval7.evaluate(o + bb)
            if v > hs:
                lose = True
                break
            if v == hs:
                tie += 1
        tot += 0.0 if lose else 1.0 / tie
        n += 1
    return tot / n


def norm_hand(rec, h, src):
    """-> (hero_id, S0, hole dict, events [(kind, street, bot, action, amount, cards)], decisions {k: own_eq}, net)"""
    hero = rec["hero"]
    ev = []
    if src == "pp":
        for e in h["ev"]:
            t = e["type"]
            if t == "blind":
                ev.append(("b", e["street"], e["bot_id"], e["action"], int(e["amount"]), None))
            elif t == "street_start":
                ev.append(("s", e["street"], None, None, 0, list(e["community_cards"])))
            elif t == "action":
                ev.append(("a", e["street"], e["bot_id"], e["action"], int(e["pot_after"]), None))
        S0 = h["start_all"][hero]
        net = h["final"].get(hero, 0) - S0
        own = {}
    else:
        inv = {v: k for k, v in h["seat"].items()}
        for e in h["ev"]:
            if e[0] == "b":
                ev.append(("b", e[2], inv[e[1]], e[3], int(e[4]), None))
            elif e[0] == "s":
                ev.append(("s", e[1], None, None, 0, list(e[2])))
            elif e[0] == "a":
                ev.append(("a", e[2], inv[e[1]], e[3], int(e[5]), None))
        S0 = h["start"][hero]
        net = h["final"].get(hero, 0) - S0
        own = {}
        for d in h["dec"]:
            xq = d.get("xq") or {}
            if xq.get("func") in ("decide_postflop", "decide_river") and "eq" in xq:
                own[d["k"]] = xq["eq"]
    # action amounts: the engine logs a raise as the street total; chips added = the pot's change (pot_after differences)
    out, pot = [], 0
    for e in ev:
        if e[0] == "b":
            pot += e[4]
            out.append(e)
        elif e[0] == "a":
            out.append(e[:4] + (e[4] - pot, None))
            pot = e[4]
        else:
            out.append(e)
    return hero, S0, h["hole"], out, own, net


def hand_rows(rec, h, src, fam):
    if rec["hero"] not in (h.get("start") or h.get("start_all") or {}):
        return []                      # the hero is out of the match
    hero, S0, hole, ev, own, net = norm_hand(rec, h, src)
    if not hole or hero not in hole:
        return []
    rows = []
    folded, allin = set(), set()
    stacks = {b: rec_start for b, rec_start in (h.get("start") or h.get("start_all")).items()}
    contrib, hand_inv = {}, {}
    street, board, pot = "preflop", [], 0
    acts = []                          # normalized history: street, bot_id, action, put_in, to_call
    k = -1
    pend = []                          # our aggressive rows waiting for responders: (row, index of the event after ours)
    for i, e in enumerate(ev):
        kind, st, bot, act, amt, cards = e
        if kind == "s":
            street, board, contrib = st, cards, {}
            for r in pend:
                r[0]["_closed"] = True
            pend = []
            continue
        if kind == "b":
            contrib[bot] = contrib.get(bot, 0) + amt
            hand_inv[bot] = hand_inv.get(bot, 0) + amt
            stacks[bot] = stacks.get(bot, 0) - amt
            pot += amt
            continue
        cur = max(contrib.values() or [0])
        to_call = max(0, cur - contrib.get(bot, 0))
        # responders to our pending aggressive rows on this street
        if bot != hero:
            for r in pend:
                if act in ("call", "raise", "all_in") and amt > 0:
                    r[0]["_resp"].append(bot)
        if bot == hero:
            k += 1
            for r in pend:
                r[0]["_closed"] = True
            pend = []
            if street != "preflop" and act in ("call", "raise", "all_in") and amt > 0:
                owed = min(to_call, stacks[hero])
                my_bet = contrib.get(hero, 0)
                live = [b for b in hole if b != hero and b not in folded and b in stacks]
                aggressive = E.eqc_aggressive(act, amt, to_call)
                kind_ = "call" if not aggressive else ("raise" if to_call > 0 else "bet")
                pre, agg = E.eqc_history(acts, hero)
                if to_call > 0:
                    band_face = 4 if my_bet > 0 else E.eqc_band(to_call / max(1, pot - to_call))
                else:
                    band_face = None
                band_bet = (4 if to_call > 0 else E.eqc_band(amt / max(1, pot))) if aggressive else None
                multi = len(live) > 1
                rr = pre >= 2
                cf = E.eqc_cell(street, hole[hero], board, band_face, agg, multi, rr) if band_face is not None else None
                cb = E.eqc_cell(street, hole[hero], board, band_bet, agg, multi, rr) if band_bet is not None else None
                inv0 = hand_inv.get(hero, 0)
                bet_over_half = to_call > 0 and to_call / max(1, pot - to_call) > 0.5
                trig = (inv0 + amt > E.EQC_QUARTER * S0) or (kind_ == "call" and street == "river" and len(live) == 1 and bet_over_half)
                row = {"src": src, "fam": fam, "mid": rec["match_id"], "seed": rec["seed"], "hand": h["hid"] if "hid" in h else "%s_h%04d" % (rec["match_id"], h["n"]),
                       "k": k, "street": street, "hole": hole[hero], "board": list(board), "pot": pot, "owed": owed, "my_bet": my_bet, "cur_bet": cur,
                       "stack": stacks[hero], "inv": inv0, "S0": S0, "act": kind_, "add": amt, "n_opp": len(live), "pre": pre, "agg": agg,
                       "band_face": band_face, "band_bet": band_bet, "multi": multi, "rr": rr, "cls": E.eqc_class(hole[hero], board),
                       "cell_face": cf, "cell_bet": cb, "own": own.get(k), "trig": bool(trig), "net": net,
                       "call_price": (owed / (pot - (to_call - owed) + owed)) if owed > 0 else None, "_resp": [], "_live": live, "_allin": [b for b in live if b in allin]}
                if aggressive:
                    # price of the all-in it leads to: we put in our whole effective stack, the biggest live stack matches it
                    mine = stacks[hero] + my_bet
                    opp_max = max([stacks.get(b, 0) + contrib.get(b, 0) for b in live] or [0])
                    E_ = min(mine, opp_max)
                    hero_add = max(0, E_ - my_bet)
                    opp_add = max(0, E_ - cur)
                    row["allin_price"] = hero_add / max(1, pot + hero_add + opp_add)
                    pend.append((row, i))
                rows.append(row)
        # apply the action
        if act == "fold":
            folded.add(bot)
        else:
            contrib[bot] = contrib.get(bot, 0) + amt
            hand_inv[bot] = hand_inv.get(bot, 0) + amt
            stacks[bot] = stacks.get(bot, 0) - amt
            pot += amt
            if act == "all_in" or stacks[bot] <= 0:
                allin.add(bot)
        acts.append({"street": street, "bot_id": bot, "action": act, "put_in": amt, "to_call": to_call})
    for r in rows:
        r["p_live"] = round(equity(r["hole"], [hole[b] for b in r["_live"]], r["board"]), 5) if r["_live"] else None
        if r["act"] != "call":
            vs = sorted(set(r["_resp"]) | set(r["_allin"]))
            r["called_by"] = len(set(r["_resp"]))
            r["p_called"] = round(equity(r["hole"], [hole[b] for b in vs], r["board"]), 5) if r["_resp"] else None
        for x in ("_resp", "_live", "_allin", "_closed"):
            r.pop(x, None)
    return rows


def fam_of(rec, src):
    if src == "fc":
        return "rival"
    t = rec.get("tag", {})
    if t.get("family") == "forecast":
        return "rival"
    if src == "pp" and "reference" in t.get("table", ""):
        return "ref"
    return t.get("family")


def one(args):
    path, src = args
    rec = json.load(gzip.open(path, "rt"))
    if rec.get("mode") not in ({}, "base", None):
        return path, None
    errs = rec.get("bot_errors") or rec.get("errors") or {}
    nerr = sum(len(v) for v in errs.values())
    fam = fam_of(rec, "fc" if src == "fc" else ("pp" if src == "pp" else "rec"))
    out = []
    for h in rec["hands"]:
        out.extend(hand_rows(rec, h, "pp" if src == "pp" else "rec", fam))
    for r in out:
        r["src"] = src
        r["nerr"] = nerr
    return path, out


def main():
    src, outp = sys.argv[1], Path(sys.argv[2])
    w = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    if src.startswith("rec:"):
        d, pat, s = Path(src[4:]), "*.json.gz", "rec"
    else:
        d, pat = SRC[src]
        s = src
    files = sorted(glob.glob(str(d / (sys.argv[4] if len(sys.argv) > 4 else pat))))
    n = 0
    tmp = str(outp) + ".part"
    with gzip.open(tmp, "wt") as f, ProcessPoolExecutor(w) as ex:
        for path, rows in ex.map(one, [(p, s) for p in files], chunksize=2):
            if rows is None:
                continue
            for r in rows:
                f.write(json.dumps(r) + "\n")
                n += 1
    Path(tmp).replace(outp)
    print(src, len(files), "files", n, "rows")


if __name__ == "__main__":
    main()
