"""C0 for rung three, structural start (b): the share of ALL hands (1326 combos, equal weight) with which the BASE bot continues (call or raise, not fold) when it has re-raised
(a 3-bet) and is re-raised back. Measured from the base bot's own decisions (bots/variants/base_flags_off/bot.py, every engine flag off), one crafted state per hand class:
cutoff (seat 5) opens to 250, X = button (seat 0) 3-bets to 800, the cutoff re-raises back (size min: to 1350; size x22: to 1760), blinds and early seats folded, 100 BB stacks.
Also printed for information: X in the big blind facing the same, and the stack-share variants. From season2-handoff/:  .venv/bin/python results/experiments/ev3/measure_c0.py
Writes results/experiments/ev3/c0.json."""
import importlib.util, json, copy, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
spec = importlib.util.spec_from_file_location("basebot", str(S2 / "bots/variants/base_flags_off/bot.py"))
bot = importlib.util.module_from_spec(spec); spec.loader.exec_module(bot)
bot.decide({"type": "warmup"})
RK = "AKQJT98765432"


def classes():
    for i, a in enumerate(RK):
        for j, b in enumerate(RK):
            if j < i: continue
            if i == j:
                yield a + a, ("%ss" % a, "%sh" % a), 6
            else:
                yield a + b + "s", (a + "s", b + "s"), 4
                yield a + b + "o", (a + "s", b + "h"), 12


def state(cards, x_seat, to, hand_id):
    # seats: 0 button, 1 SB, 2 BB, 3 UTG, 4 HJ, 5 CO. CO opens 250, X 3-bets 800, CO re-raises to `to`; X acts.
    log = [{"seat": 1, "action": "small_blind", "amount": 50}, {"seat": 2, "action": "big_blind", "amount": 100},
           {"seat": 3, "action": "fold", "amount": 0}, {"seat": 4, "action": "fold", "amount": 0},
           {"seat": 5, "action": "raise", "amount": 250}]
    if x_seat == 0:
        log += [{"seat": 0, "action": "raise", "amount": 800}, {"seat": 1, "action": "fold", "amount": 0}, {"seat": 2, "action": "fold", "amount": 0}]
        folded = {3, 4, 1, 2}
    else:                      # X = big blind 3-bets, button and small blind fold
        log += [{"seat": 0, "action": "fold", "amount": 0}, {"seat": 1, "action": "fold", "amount": 0}, {"seat": 2, "action": "raise", "amount": 800}]
        folded = {3, 4, 0, 1}
    log.append({"seat": 5, "action": "raise", "amount": to})
    bets = {5: to, x_seat: 800}
    if x_seat == 0:
        bets.update({1: 50, 2: 100})                 # folded blinds' chips stay in the pot but are not on the table as live bets
    pot = to + 800 + 150
    players = []
    for s in range(6):
        b = bets.get(s, 0)
        players.append({"seat": s, "bot_id": "p%d" % s, "stack": 10000 - b, "state": "active", "is_folded": s in folded, "is_all_in": False,
                        "bet_this_street": b if s in (5, x_seat) else 0, "hole_cards": None})
    return {"type": "action_request", "hand_id": hand_id, "street": "preflop", "seat_to_act": x_seat, "pot": pot, "community_cards": [],
            "current_bet": to, "min_raise_to": to + (to - 800), "amount_owed": to - 800, "can_check": False, "your_cards": list(cards),
            "your_stack": 10000 - 800, "your_bet_this_street": 800, "big_blind": 100, "players": players, "action_log": log}


def share(x_seat, to):
    tot = cont = 0
    for name, cards, n in classes():
        r = bot.decide(copy.deepcopy(state(cards, x_seat, to, "c0_h0010")))
        tot += n
        cont += n * (r.get("action") != "fold")
    return cont / tot


out = {}
for lab, seat in (("button", 0), ("big_blind", 2)):
    for size, to in (("min", 1350), ("x22", 1760)):
        out["%s_%s" % (lab, size)] = round(share(seat, to), 4)
print(json.dumps(out, indent=1))
(Path(__file__).parent / "c0.json").write_text(json.dumps(out, indent=1))
