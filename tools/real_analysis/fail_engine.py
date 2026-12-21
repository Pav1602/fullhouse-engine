"""Task 3: scripted probes of the two engines (2026 = engine/game.py, 2027 = engine_2027/engine/game.py).
Question: when every other player still in the hand is all-in, is a player who still has chips asked to act on later streets,
and what does that request offer?  Also: is an all-in player ever asked to act?  Output: results/real_analysis/fail_engine.json.
Run: .venv/bin/python -I tools/real_analysis/fail_engine.py"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools.real_analysis.fail_drive import Table, load_game

NAMES = ("a", "b", "c", "d", "e", "f")


def probe(year, stacks, dealer, script, seed=3, blinds=None, max_steps=60):
    """stacks: list per seat; script[(seat, street)] = list of actions (dict) used in order; default check/call."""
    ids = NAMES[:len(stacks)]
    tb = Table(year, ids, dict(zip(ids, stacks)), seed=seed)
    tb.dealer = dealer
    eng, alive = tb.new_engine()
    state = eng.start_hand()
    reqs = []
    q = {k: list(v) for k, v in script.items()}
    steps = 0
    while state.get("type") == "action_request" and steps < max_steps:
        seat = state["seat_to_act"]
        lst = q.get((seat, state["street"]))
        if lst:
            act = lst.pop(0)
        else:
            act = {"action": "check"} if state["can_check"] else {"action": "call"}
        pl = state["players"]
        reqs.append(dict(seat=seat, street=state["street"], pot=state["pot"], owed=state["amount_owed"], can_check=state["can_check"],
                         can_raise=state.get("can_raise", "n/a (2026 has no field)"), min_raise_to=state["min_raise_to"], stack=state["your_stack"],
                         others=[(p["seat"], p["state"], p["stack"]) for p in pl if p["seat"] != seat], reply=act["action"]))
        state = eng.apply_action(seat, act)
        steps += 1
    final = state if state.get("type") != "action_request" else None
    return dict(requests=reqs, ended_street=eng.street, board=len(eng.community_cards), hand_over=final is not None,
                final_stacks=(final or {}).get("final_stacks"))


S = lambda **k: {"action": k.pop("a"), **k}
SCENARIOS = {
    # a=BTN(1000) b=SB c=BB (deep).  Flop: b,c check, a shoves, b calls, c folds -> b has chips, a is all-in.
    "L1 lone player after a flop shove and call (3 players)": dict(
        stacks=[1000, 10000, 10000], dealer=0,
        script={(0, "preflop"): [S(a="call")], (1, "preflop"): [S(a="call")], (1, "flop"): [S(a="check"), S(a="call")],
                (2, "flop"): [S(a="check"), S(a="fold")], (0, "flop"): [S(a="all_in")]}),
    # a shoves preflop, b folds, c (BB, deep) calls -> c lone from the flop on
    "L2 lone player after a preflop shove is called": dict(
        stacks=[1000, 10000, 10000], dealer=0,
        script={(0, "preflop"): [S(a="all_in")], (1, "preflop"): [S(a="fold")], (2, "preflop"): [S(a="call")]}),
    # heads-up, dealer = SB has 30 chips: posts a blind all-in
    "L3 heads-up, SB (dealer) has 30 chips and is all-in from the blind": dict(stacks=[30, 10000], dealer=0, script={}),
    # heads-up, BB has 60 chips: partial big blind
    "L4 heads-up, BB posts a partial blind (60 chips)": dict(stacks=[10000, 60], dealer=0, script={}),
    # 3 players, SB has 20 chips (all-in blind), others deep
    "L5 3 players, SB all-in from the blind": dict(stacks=[10000, 20, 10000], dealer=0, script={}),
    # 4 players: UTG(d) raises to 300, BTN(a) calls, SB folds, BB(c, 450) shoves for less than a full raise; then d, a
    "L6 short all-in (not a full raise) after a raise and a call": dict(
        stacks=[10000, 10000, 450, 10000], dealer=0,
        script={(3, "preflop"): [S(a="raise", amount=300)], (0, "preflop"): [S(a="call")], (1, "preflop"): [S(a="fold")], (2, "preflop"): [S(a="all_in")]}),
    # 3 players: a raises to 300, b (SB) shoves 5000 over it, c folds -> a faces an all-in with nobody else able to act
    "L7 raiser faces a shove with every other player all-in or folded": dict(
        stacks=[10000, 5000, 10000], dealer=0,
        script={(0, "preflop"): [S(a="raise", amount=300)], (1, "preflop"): [S(a="all_in")], (2, "preflop"): [S(a="fold")]}),
    # 3 players: b cannot cover a 1000 bet
    "L8 a player who cannot cover the bet (call only)": dict(
        stacks=[10000, 800, 10000], dealer=0,
        script={(0, "preflop"): [S(a="raise", amount=1000)], (1, "preflop"): [S(a="call")], (2, "preflop"): [S(a="fold")]}),
    # 4 players: two shorts shove on the flop, a deep caller is left; river too
    "L9 two all-ins then one player with chips (4 players)": dict(
        stacks=[1500, 10000, 1200, 10000], dealer=0,
        script={(3, "preflop"): [S(a="call")], (0, "preflop"): [S(a="call")], (1, "preflop"): [S(a="call")], (2, "preflop"): [S(a="check")],
                (1, "flop"): [S(a="check")], (2, "flop"): [S(a="all_in")], (3, "flop"): [S(a="call")], (0, "flop"): [S(a="all_in")], (1, "flop"): [S(a="fold")]}),
}


def main():
    out = {}
    for name, sc in SCENARIOS.items():
        out[name] = {}
        for year in (2026, 2027):
            sc2 = dict(sc)
            sc2["script"] = {k: v for k, v in sc["script"].items() if len(k) == 2}
            out[name][year] = probe(year, sc2["stacks"], sc2["dealer"], sc2["script"])
    path = os.path.join(ROOT, "results", "real_analysis", "fail_engine.json")
    json.dump(out, open(path, "w"), indent=1, default=str)
    for name, d in out.items():
        print("\n" + name)
        for year in (2026, 2027):
            r = d[year]
            print("  %d: %d requests, hand_over=%s, reached street %s" % (year, len(r["requests"]), r["hand_over"], r["ended_street"]))
            for q in r["requests"]:
                print("      seat %d %-7s pot %5d owed %5d can_check %-5s can_raise %-5s stack %5d -> %s%s" % (
                    q["seat"], q["street"], q["pot"], q["owed"], q["can_check"], str(q["can_raise"])[:5], q["stack"], q["reply"],
                    "   <-- ALL-IN PLAYER ASKED" if q["stack"] == 0 else ""))


if __name__ == "__main__":
    main()
