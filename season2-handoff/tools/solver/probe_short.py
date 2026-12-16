"""Probe a bundle short-handed and at different depths with synthetic 2026-format preflop requests (no solving).
  nice -n 19 .venv/bin/python tools/solver/probe_short.py BOT.py LABEL OUT.json [--n 2 3 4 5] [--S 20 50 100 200 300] [--modes cold warm]
Seats follow the 2026 engine for n players dealt in (engine/game.py:_sb_seat/_bb_seat; dealer = seat 0; busted players are not dealt in):
n = 2: seat 0 = dealer = small blind, seat 1 = big blind. n >= 3: SB = seat 1, BB = seat 2, first to act = seat 3 (or 0 when n = 3).
Every stack = S big blinds. Each hero seat gets a fresh module (fresh model). 1326 hole-card combos per spot.
  cold: the bundle sees nothing before the probe request.
  warm: before the probes the bundle plays 300 scripted preflop hands at this table (hero seat, S, n) against scripted opponents that act at population-like rates
        (first in: raise to 2.02 BB 20%, else fold; facing a raise: fold 65%, call 30%, re-raise to 6.5 BB 5%; facing a re-raise: fold 80%, call 20%),
        through match_action_log, so the live model has counts for every opponent id.
Spots: (i) first in; (ii) facing exactly one open to 201 chips from seat q (all between folded); (iii) hero opened to 201, seat k re-raised to 650 and everyone else folded."""
import argparse, importlib.util, itertools, json, random, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(S2))
R = "23456789TJQKA"; SU = "shdc"; BB = 100
POS = {6: ["LJ", "HJ", "CO", "BTN", "SB", "BB"], 2: ["BTN", "BB"], 3: ["BTN", "SB", "BB"], 4: ["CO", "BTN", "SB", "BB"], 5: ["HJ", "CO", "BTN", "SB", "BB"]}


def table(n):
    """(order of seats to act preflop, sb seat, bb seat)"""
    if n == 2:
        return [0, 1], 0, 1
    order = list(range(3, n)) + [0, 1, 2]
    return order, 1, 2


def combos():
    seen, res = set(), []
    for i, a in enumerate(R):
        for b in R[:i + 1]:
            for s1, s2 in itertools.product(SU, SU):
                c = [a + s1, b + s2]
                if c[0] == c[1]: continue
                k = frozenset(c)
                if k in seen: continue
                seen.add(k); res.append(c)
    return res


def build(n, S, hero, seq, cards, hid, mal, stk=None):
    """seq = [(seat, action, to)] after the blinds (to = total bet this street after the action). Returns the request for `hero` to act next."""
    order, sb, bb = table(n)
    stk = stk or [int(S * BB)] * n; tot = stk[hero]
    bet = {s: 0 for s in range(n)}; bet[sb], bet[bb] = BB // 2, BB; folded = set(); cur = BB
    log = [{"seat": sb, "action": "small_blind", "amount": BB // 2}, {"seat": bb, "action": "big_blind", "amount": BB}]
    for seat, a, to in seq:
        if a == "fold": folded.add(seat); amt = 0
        else: amt = to - bet[seat]; bet[seat] = to; cur = max(cur, to)
        log.append({"seat": seat, "action": a, "amount": amt})
    pl = []
    for s in range(n):
        allin = bet[s] >= stk[s]
        pl.append({"seat": s, "bot_id": "hero" if s == hero else "s%d" % s, "stack": stk[s] - bet[s], "state": "folded" if s in folded else ("all_in" if allin else "active"),
                   "is_folded": s in folded, "is_all_in": allin, "bet_this_street": bet[s], "hole_cards": None})
    return {"type": "action_request", "hand_id": hid, "street": "preflop", "seat_to_act": hero, "pot": sum(bet.values()), "community_cards": [], "current_bet": cur,
            "min_raise_to": 2 * cur, "amount_owed": cur - bet[hero], "can_check": cur == bet[hero], "your_cards": cards, "your_stack": tot - bet[hero],
            "your_bet_this_street": bet[hero], "players": pl, "action_log": log, "match_action_log": list(mal[-200:])}


def phys(st, n, d, hero_phys):
    """Relabel a logical-seat request (dealer = logical seat 0) so that the dealer sits at physical seat d; bot ids follow physical seats."""
    if d == 0: return st
    P = lambda x: (x + d) % n
    pl = sorted([dict(p, seat=P(p["seat"]), bot_id="hero" if P(p["seat"]) == hero_phys else "s%d" % P(p["seat"])) for p in st["players"]], key=lambda p: p["seat"])
    st = dict(st, players=pl, seat_to_act=P(st["seat_to_act"]), action_log=[dict(e, seat=P(e["seat"])) for e in st["action_log"]])
    return st


def classify(rep, st):
    a = rep.get("action"); total = st["your_stack"] + st["your_bet_this_street"]
    if a == "fold": return "fold"
    if a in ("check", "call"): return a
    if a == "all_in" or (a == "raise" and int(rep.get("amount", 0)) >= total): return "allin"
    return "raise"


def warm(m, n, S, hero, rng, n_hands=300):
    """Scripted hands through the bundle's own decide(); returns the match_action_log."""
    order, sb, bb = table(n); mal = []; deck = [r + s for r in R for s in SU]; hero_phys = hero; hero0 = hero; STK = {p: int(S * BB) for p in range(n)}
    for h in range(n_hands):
        d = h % n; hero = (hero0 - d) % n                      # dealer rotates every hand as in sandbox/match.py; hero's logical seat follows
        hid = "warm_h%04d" % h; cards = rng.sample(deck, 2)
        stk = [STK[(x + d) % n] for x in range(n)]
        ID = lambda x: "hero" if (x + d) % n == hero_phys else "s%d" % ((x + d) % n)
        seq = []; nraise = 0; to = BB; acted = set(); folded = set(); bet = {s: 0 for s in range(n)}; bet[sb], bet[bb] = BB // 2, BB
        queue = list(order); safety = 0; last_raiser = None
        while queue and safety < 40:
            safety += 1; s = queue.pop(0)
            if s in folded: continue
            if s == hero:
                st = build(n, S, hero, seq, cards, hid, mal, stk); rep = m.decide(phys(st, n, d, hero_phys)); act = classify(rep, st)
                if act == "fold" and bet[s] >= to: act = "check"
                if act == "allin": a, newto = "raise", stk[s]
                elif act == "raise": a, newto = "raise", min(int(rep.get("amount", 2 * to)), stk[s])
                elif act == "call": a, newto = "call", to
                elif act == "check": a, newto = "check", to
                else: a, newto = "fold", 0
            else:
                u = rng.random()
                if nraise == 0:
                    if s == bb: a, newto = "check", to
                    elif u < 0.2: a, newto = "raise", 201
                    else: a, newto = "fold", 0
                elif nraise == 1:
                    if u < 0.65: a, newto = ("fold", 0) if bet[s] < to else ("check", to)
                    elif u < 0.95: a, newto = "call", to
                    else: a, newto = "raise", 650
                else:
                    a, newto = (("fold", 0) if u < 0.8 else ("call", to)) if bet[s] < to else ("check", to)
            if a == "raise" and newto > to:
                nraise += 1; to = newto; queue = [x for x in order if x != s and x not in folded]; queue = [x for x in (order[order.index(s) + 1:] + order[:order.index(s)]) if x not in folded]
            elif a == "raise": a, newto = "call", to
            if a == "fold": folded.add(s); amt = 0
            else: amt = newto - bet[s]; bet[s] = newto
            if a == "check": amt = 0
            seq.append((s, a if a != "check" else "call", newto if a != "fold" else 0)) if a != "check" else None
            mal.append({"hand_num": h, "seat": (s + d) % n, "bot_id": ID(s), "action": a if a != "check" else "check", "amount": (newto if a == "raise" else 0)})
            if len([x for x in order if x not in folded]) == 1: break
        rem = [x for x in order if x not in folded]
        if len(rem) >= 2 and all(bet[x] < stk[x] for x in rem):                  # postflop: everyone checks down (hero's reply is logged as a check)
            first = [x for x in ([1, 2] if n == 2 else [1, 2, 0] + list(range(3, n))) if x in rem]
            board = {"flop": ["2c", "7d", "Js"], "turn": ["2c", "7d", "Js", "Qh"], "river": ["2c", "7d", "Js", "Qh", "4s"]}
            for street in ("flop", "turn", "river"):
                for s_ in first:
                    if s_ == hero:
                        st = build(n, S, hero, seq, cards, hid, mal, stk); st = dict(st)
                        pl = [dict(p, bet_this_street=0, stack=stk[p["seat"]] - bet[p["seat"]]) for p in st["players"]]
                        st.update(street=street, community_cards=board[street], players=pl, current_bet=0, amount_owed=0, can_check=True, your_bet_this_street=0,
                                  your_stack=stk[hero] - bet[hero], pot=sum(bet.values()), min_raise_to=BB, action_log=[])
                        m.decide(phys(st, n, d, hero_phys))
                    mal.append({"hand_num": h, "seat": (s_ + d) % n, "bot_id": ID(s_), "action": "check", "amount": 0})
        rem = [x for x in order if x not in folded]; win = rem[0] if len(rem) == 1 else rng.choice(rem)       # settle: one random winner takes the pot
        pot = sum(bet.values())
        for x in range(n): STK[(x + d) % n] -= bet[x]
        STK[(win + d) % n] += pot
        if min(STK.values()) < 0.6 * S * BB or max(STK.values()) > 1.8 * S * BB: STK = {p: int(S * BB) for p in range(n)}
    return mal


def load(bot, name):
    spec = importlib.util.spec_from_file_location(name, str(bot)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.decide({"type": "warmup"}) == {"ok": True}
    return m


def run(bot, n, S, mode, cs):
    order, sb, bb = table(n); names = {s: POS[n][i] for i, s in enumerate(order)}
    res = {"open": {}, "facing": {}, "reraised": {}}; info = {}
    def tally(m, hero, seq, mal, tag):
        t = {}
        for c in cs:
            st = build(n, S, hero, seq, c, "probe_h%06d" % next(tally.ctr), mal)
            key = classify(m.decide(st), st); t[key] = t.get(key, 0) + 1
        return {a: round(v / 1326.0, 4) for a, v in sorted(t.items())}
    tally.ctr = itertools.count(1000)
    for hero in range(n):
        if hero == bb and n >= 2 and False: pass
        m = load(bot, "pm_%d_%d_%s_%d_%s" % (n, int(S), mode, hero, Path(bot).parent.name))
        rng = random.Random(1000 + 7 * n + hero + int(S)); mal = warm(m, n, S, hero, rng) if mode == "warm" else []
        if mode == "warm":
            L = getattr(m, "LIVE", None); mm = getattr(L, "model", None)
            info["%d" % hero] = {"hands_tracked": getattr(getattr(L, "tr", None), "stats", {}).get("hands", None) if L else None,
                                 "opp_obs": sum(float(sum(st["N"])) for st in mm.state.values()) if mm is not None else None}
        i = order.index(hero)
        if hero != bb:                                                                              # (i) first in
            res["open"][names[hero]] = tally(m, hero, [(q, "fold", 0) for q in order[:i]], mal, "open")
        for qi in range(len(order) - 1):                                                            # (ii) facing one open from order[qi]
            if i > qi:
                seq = [(q, "fold", 0) for q in order[:qi]] + [(order[qi], "raise", 201)] + [(q, "fold", 0) for q in order[qi + 1:i]]
                res["facing"]["%s>%s" % (names[order[qi]], names[hero])] = tally(m, hero, seq, mal, "facing")
        if hero != bb:                                                                              # (iii) hero opened, seat k re-raised
            for k in range(i + 1, len(order)):
                seq = [(q, "fold", 0) for q in order[:i]] + [(hero, "raise", 201)] + [(q, "fold", 0) for q in order[i + 1:k]] + [(order[k], "raise", 650)] + [(q, "fold", 0) for q in order[k + 1:]]
                res["reraised"]["%s>%s" % (names[hero], names[order[k]])] = tally(m, hero, seq, mal, "reraised")
    res["warm_info"] = info
    return res


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("bot"); ap.add_argument("label"); ap.add_argument("out")
    ap.add_argument("--n", type=int, nargs="*", default=[2, 3, 4, 5]); ap.add_argument("--S", type=float, nargs="*", default=[20, 50, 100, 200, 300])
    ap.add_argument("--modes", nargs="*", default=["cold", "warm"]); a = ap.parse_args()
    cs = combos(); assert len(cs) == 1326
    out = json.load(open(a.out)) if Path(a.out).exists() else {}
    for n in a.n:
        for S in a.S:
            for mode in a.modes:
                k = "%s|n%d|S%d|%s" % (a.label, n, int(S), mode)
                if k in out: continue
                out[k] = run(a.bot, n, S, mode, cs); Path(a.out).write_text(json.dumps(out)); print("done", k, flush=True)

if __name__ == "__main__":
    main()
