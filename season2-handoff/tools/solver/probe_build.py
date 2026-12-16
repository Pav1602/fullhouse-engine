"""What does our build (bundle A: ev2g flags) do at stack depth S? Synthetic six-player preflop requests, every hole-card combo of every class
(1326 per spot), the bundle replying in a fresh process with a cold opponent model.  Seats 0..3 = UTG, HJ, CO, BTN; 4 = SB; 5 = BB.
  .venv/bin/python tools/solver/probe_build.py BOT.py S OUT.json
Measures: opening share by position (raise or all-in; limp counted apart), and for hero in seat p facing ONE open raise from seat q (all between folded):
fold / call / 3-bet (raise, not all-in) / all-in shares."""
import importlib.util, itertools, json, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(S2))
R = "23456789TJQKA"; SU = "shdc"; NAMES = ["UTG", "HJ", "CO", "BTN", "SB", "BB"]
BB = 100

def mk(me, cards, acts, totals, hid):
    log = [{"seat": 4, "action": "small_blind", "amount": 50}, {"seat": 5, "action": "big_blind", "amount": BB}]
    bet = {s: 0 for s in range(6)}; bet[4], bet[5] = 50, BB; folded = set(); cur = BB
    for seat, a, to in acts:
        if a == "fold": folded.add(seat); amt = 0
        else: amt = to - bet[seat]; bet[seat] = to; cur = max(cur, to)
        log.append({"seat": seat, "action": a, "amount": amt})
    pl = [{"seat": s, "bot_id": "b%d" % s, "stack": totals[s] - bet[s], "state": "folded" if s in folded else "active", "is_folded": s in folded,
           "is_all_in": False, "bet_this_street": bet[s]} for s in range(6)]
    return {"type": "action_request", "hand_id": hid, "street": "preflop", "seat_to_act": me, "pot": sum(bet.values()), "community_cards": [], "current_bet": cur,
            "min_raise_to": 2 * cur, "amount_owed": cur - bet[me], "can_check": cur == bet[me], "can_raise": True, "your_cards": cards,
            "your_stack": totals[me] - bet[me], "your_bet_this_street": bet[me], "players": pl, "action_log": log, "match_action_log": []}

def combos():
    out = []
    for i, a in enumerate(R):
        for b in R[:i + 1]:
            for s1, s2 in itertools.product(SU, SU):
                if a == b and s1 >= s2: continue
                if a != b and (s1 > s2 and False): continue
                out.append([a + s1, b + s2])
    seen, res = set(), []
    for c in out:
        k = frozenset(c)
        if c[0] == c[1] or k in seen: continue
        seen.add(k); res.append(c)
    return res

def classify(rep, state):
    a = rep.get("action"); stack_total = state["your_stack"] + state["your_bet_this_street"]
    if a == "fold": return "fold"
    if a in ("check", "call"): return a
    if a == "all_in" or (a == "raise" and int(rep.get("amount", 0)) >= stack_total): return "allin"
    return "raise"

def main(bot, S, out):
    spec = importlib.util.spec_from_file_location("probe_bot", bot); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.decide({"type": "warmup"}) == {"ok": True}
    totals = [int(S * BB)] * 6; cs = combos(); assert len(cs) == 1326, len(cs)
    k = 0; res = {"S": S, "open": {}, "facing": {}}
    def tally(me, acts):
        nonlocal k
        t = {}
        for c in cs:
            k += 1; st = mk(me, c, acts, totals, "probe_h%06d" % k)
            key = classify(m.decide(st), st)
            t[key] = t.get(key, 0) + 1
        return {a: round(v / 1326.0, 4) for a, v in sorted(t.items())}
    for p in range(5):
        res["open"][NAMES[p]] = tally(p, [(q, "fold", 0) for q in range(p)])
    OPEN_TO = 201
    for q in range(4):
        for p in range(q + 1, 6):
            acts = [(s, "fold", 0) for s in range(q)] + [(q, "raise", OPEN_TO)] + [(s, "fold", 0) for s in range(q + 1, p)]
            res["facing"]["%s>%s" % (NAMES[q], NAMES[p])] = tally(p, acts)
    Path(out).write_text(json.dumps(res, indent=1)); print("wrote", out)

if __name__ == "__main__": main(sys.argv[1], float(sys.argv[2]), sys.argv[3])
