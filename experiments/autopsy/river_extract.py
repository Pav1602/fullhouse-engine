"""River decision extraction over the 900 raw matches (no new matches). For every hero river decision: rebuild the engine state
from the recorded events, replay it through s9/legacy_base.py (OLD_SEEDING, shim seeding), compute exact equity vs the actual live
hands, and the exact counterfactual payout of 'call' (facing a bet) or 'check through' (hero bet). Also opponents' river frequencies.
Usage: river_extract.py [procs=2]  -> results/autopsy/river_rows.pkl"""
import json, pickle, sys, collections
from multiprocessing import Pool
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from lib import *
import eval7

def made_class(hole, board):
    """0 high card (incl. pair on board only) 1 pair below top pair 2 top pair 3 overpair 4 two pair 5 trips 6 straight 7 flush 8 full house or better"""
    hc = [eval7.Card(c) for c in hole]; bc = [eval7.Card(c) for c in board]
    sc = eval7.evaluate(hc + bc)
    if sc == eval7.evaluate(bc + hc[:0]) if False else False:
        return 0
    cat = CAT.index(str(eval7.handtype(sc)))
    # does the hole add anything over the board? compare with best 5 of board alone
    sb = eval7.evaluate(bc)
    if sc == sb:
        return 0
    if cat == 0: return 0
    if cat == 1:
        ranks = [c[0] for c in hole + board]
        pr = [r for r in set(ranks) if ranks.count(r) == 2][0]
        if pr not in [h[0] for h in hole]:
            return 0
        top = max(RK.index(c[0]) for c in board)
        if hole[0][0] == hole[1][0]:
            return 3 if RK.index(pr) > top else 1
        return 2 if RK.index(pr) == top else 1
    return {2: 4, 3: 5, 4: 6, 5: 7}.get(cat, 8)
MADE = ["high card", "pair below top", "top pair", "overpair", "two pair", "trips", "straight", "flush", "full house+"]

def payout(contrib, live, scores, hero):
    """hero's chips back from a showdown with side pots. contrib: total chips per seat, live: set of seats in showdown, scores: seat->score"""
    lv = sorted({contrib[i] for i in live})
    prev = 0; got = 0.0
    for k, l in enumerate(lv):
        pot = sum(min(c, l) for c in contrib) - sum(min(c, prev) for c in contrib)
        if k == len(lv) - 1:
            pot += sum(max(c - l, 0) for i, c in enumerate(contrib) if i not in live)   # dead money above the top live level
        elig = [i for i in live if contrib[i] >= l]
        if elig and pot > 0:
            best = max(scores[i] for i in elig)
            w = [i for i in elig if scores[i] == best]
            if hero in w: got += pot / len(w)
        prev = l
    return got

def process(path):
    import replay as RP
    m = json.load(open(path))
    hero = m["hero"]; tag = m["tag"]; scen = tag["scenario"]
    rows = []; freq = []
    for h in m["hands"]:
        ids = h["alive"]; n = len(ids)
        if n < 2: continue
        d = deal(m["seed"], h["n"], n)
        hole = {b: d["hole"][i] for i, b in enumerate(ids)}; board5 = d["board"]
        hs = ids.index(hero) if hero in ids else None
        start = h["start"]; stack0 = [start[b] for b in ids]
        bet = [0] * n; inv = [0] * n; folded = [False] * n; allin = [False] * n
        cur = 0; minr = 100; lastagg = 100; alog = []
        agg = None; agg_allin = False; street = "preflop"
        net = {b: h["final"][b] - start[b] for b in ids}
        pend = []     # hero bet decisions awaiting responses
        for ev in h["ev"]:
            if ev[0] == "b":
                _, s, st, kind, amt = ev
                bet[s] += amt; inv[s] += amt; cur = max(cur, bet[s]); alog.append({"seat": s, "action": kind, "amount": amt})
                if amt >= stack0[s]: allin[s] = True
                continue
            if ev[0] == "s":
                street = ev[1]
                if street != "preflop":
                    bet = [0] * n; cur = 0; minr = 100; lastagg = 100; agg = None; agg_allin = False
                continue
            _, s, st, kind, amt, pot_after, stack_after = ev
            owed = cur - bet[s]
            if st == "river":
                # opponent river frequencies
                if s != hs:
                    if owed > 0:
                        chips_tot = amt if kind == "call" else (amt - bet[s] if kind in ("raise", "all_in") else 0)
                        isr = kind == "raise" or (kind == "all_in" and amt > cur)
                        freq.append((opp_type(ids[s]), "facing", "raise" if isr else ("call" if kind in ("call", "all_in") else "fold")))
                    else:
                        isb = kind in ("raise", "all_in")
                        freq.append((opp_type(ids[s]), "open", "bet" if isb else "check"))
                    for p_ in pend:
                        if p_["live_opp"].get(s) is not None and not p_.get("resp_done", set()) >= {s}:
                            p_.setdefault("resp", []).append((ids[s], "raise" if (kind == "raise" or (kind == "all_in" and amt > cur)) else ("call" if kind in ("call", "all_in") else kind)))
                            p_.setdefault("resp_done", set()).add(s)
                if s == hs:
                    live = [i for i in range(n) if not folded[i]]
                    opps = [i for i in live if i != hs]
                    sc = {i: eval7.evaluate([eval7.Card(c) for c in hole[ids[i]] + board5]) for i in live}
                    hero_sc = sc[hs]
                    best_o = max(sc[i] for i in opps) if opps else -1
                    ties = sum(1 for i in opps if sc[i] == hero_sc)
                    eq = 0.0 if best_o > hero_sc else 1.0 / (1 + ties)
                    pot_now = sum(inv)
                    state = {"type": "action_request", "hand_id": m["match_id"] + "_h" + str(h["n"]).zfill(4), "street": "river", "seat_to_act": s,
                             "pot": pot_now, "community_cards": board5, "current_bet": cur, "min_raise_to": cur + minr, "amount_owed": max(0, owed),
                             "can_check": owed <= 0, "your_cards": hole[hero], "your_stack": stack0[s] - inv[s], "your_bet_this_street": bet[s],
                             "players": [{"seat": i, "bot_id": ids[i], "stack": stack0[i] - inv[i],
                                          "state": "folded" if folded[i] else ("all_in" if allin[i] else "active"), "is_folded": folded[i],
                                          "is_all_in": allin[i], "bet_this_street": bet[i], "hole_cards": None} for i in range(n)],
                             "action_log": list(alog)}
                    r, info = RP.replay_state(m["seed"], hero, state)
                    ra = r.get("action")
                    cls_a = {"fold": "fold", "check": "check", "call": "call", "raise": "raise", "all_in": "raise"}
                    cls_e = {"fold": "fold", "check": "check" if owed <= 0 else "call", "call": "call", "raise": "raise", "all_in": "raise" if amt > cur or owed <= 0 else "call"}
                    cls_r = cls_a.get(ra, ra)
                    if cls_r == "call" and owed <= 0: cls_r = "check"
                    row = {"scen": scen, "seed": tag["seed"], "mid": m["match_id"], "hand": h["n"], "np_opp": len(opps), "made": made_class(hole[hero], board5),
                           "hole": hole[hero], "board": board5, "pot_now": pot_now, "cur": cur, "owed": max(0, owed), "my_bet": bet[s], "act": cls_e[kind],
                           "rep": cls_r, "rep_ok": cls_r == cls_e[kind], "line": info.get("line"), "est": info.get("eq"), "eq": eq,
                           "inv_before": inv[s], "final_net": net[hero], "dec_net": net[hero] + inv[s], "stack": stack0[s] - inv[s],
                           "opp_ids": [ids[i] for i in opps], "opp_holes": [hole[ids[i]] for i in opps], "opp_types": [opp_type(ids[i]) for i in opps]}
                    contrib = list(inv)
                    if owed > 0:
                        bets_sum = sum(bet)
                        row["kind"] = "facing"
                        row["frac"] = cur / max(pot_now - bets_sum, 1)
                        row["own_raised"] = bet[s] > 0
                        row["agg_type"] = opp_type(ids[agg]) if agg is not None else None
                        row["agg_id"] = ids[agg] if agg is not None else None
                        row["agg_hole"] = hole[ids[agg]] if agg is not None else None
                        row["agg_allin"] = agg_allin
                        eo = min(owed, stack0[s] - inv[s])
                        row["req"] = eo / (pot_now + eo)
                        # counterfactual call: every live player matches the current bet (capped by stack)
                        cf = list(inv)
                        for i in live:
                            cf[i] += min(cur - bet[i], stack0[i] - inv[i])
                        row["cf_call"] = payout(cf, set(live), sc, hs) - (cf[hs] - inv[hs])
                    else:
                        row["kind"] = "open"
                        row["cf_check"] = payout(list(inv), set(live), sc, hs)    # check through: pot as is
                        row["frac"] = None
                        row["pot_before"] = pot_now
                        if row["act"] == "raise":
                            row["bet_frac"] = None
                            pend.append(row); row["live_opp"] = {i: 1 for i in opps}
                    rows.append(row)
            # apply event
            chips = 0
            if kind == "call": chips = amt
            elif kind == "raise": chips = amt - bet[s]
            elif kind == "all_in": chips = amt - bet[s]
            if kind == "call":
                alog.append({"seat": s, "action": "call", "amount": owed})
            elif kind == "fold":
                alog.append({"seat": s, "action": "fold", "amount": 0}); folded[s] = True
            elif kind == "check":
                alog.append({"seat": s, "action": "check", "amount": 0})
            else:
                alog.append({"seat": s, "action": kind, "amount": amt})
            if kind == "call": bet[s] += chips
            elif kind in ("raise", "all_in"):
                tot = amt
                if tot > cur:
                    size = tot - cur
                    if size >= lastagg: lastagg = size; minr = size
                    cur = tot; agg = s; agg_allin = (stack_after == 0)
                bet[s] = tot
            inv[s] += chips
            if stack_after == 0 and kind != "fold": allin[s] = True
            if st == "river" and s == hs and pend:
                # hero's own bet: fill bet fraction
                last = [p_ for p_ in pend if p_ is rows[-1]]
                for p_ in last:
                    p_["bet_chips"] = chips; p_["bet_frac"] = chips / max(p_["pot_before"], 1)
        # raised/called responses to hero bets are in pend[*]["resp"]
    return rows, freq

if __name__ == "__main__":
    P = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    files = sorted(RAW.glob("*.json"))
    if "--limit" in sys.argv: files = files[:int(sys.argv[sys.argv.index("--limit") + 1])]
    rows, freq = [], []
    with Pool(min(P, 2)) as pool:
        for i, (r, f) in enumerate(pool.imap(process, files, chunksize=4)):
            rows += r; freq += f
            if i % 100 == 0: print(i, len(rows), file=sys.stderr, flush=True)
    for r in rows: r.pop("live_opp", None)
    pickle.dump({"rows": rows, "freq": freq}, open(S2 / "results/autopsy/river_rows.pkl", "wb"))
    ok = sum(r["rep_ok"] for r in rows)
    print(len(rows), "river decisions; replay action class matches", ok)
