"""In-process heads-up diagnosis of the base's flop decisions facing a bet. Scratch (not a deliverable)."""
import sys, importlib.util, collections, json, random
sys.path.insert(0, "/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff")
from engine.game import PokerEngine
import s9.legacy_base as L
import s9.main as MAIN
rec = []
def hook(state, branch, lv):
    if state["street"] == "flop" and state["amount_owed"] > 0 and "required_eq" in lv:
        rec.append(dict(branch=branch, eq=lv["eq"], req=lv["required_eq"], pot_odds=lv["pot_odds"], var=lv["variance_term"], owed=state["amount_owed"], pot=state["pot"], stack=state["your_stack"]))
L._log_decision = hook
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path + "/bot.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
opp = load("pool/house/nlhe6-neutral-e0", "opp0")
branches = collections.Counter()
for seed in range(1, 6):
    stacks = {"base": 30000, "opp": 30000}
    for h in range(150):
        if min(stacks.values()) <= 0: break
        e = PokerEngine("d%d_h%d" % (seed, h), ["base", "opp"], dealer_seat=h % 2, starting_stacks=dict(stacks), seed=seed * 1000 + h)
        st = e.start_hand()
        while st.get("type") == "action_request":
            seat = st["seat_to_act"]
            who = ["base", "opp"][seat]
            r = MAIN.decide(st) if who == "base" else opp.decide(st)
            st = e.apply_action(seat, r)
        stacks = st["final_stacks"]
n = len(rec)
print("flop decisions facing a bet:", n)
c = collections.Counter(r["branch"] if not isinstance(r["branch"], str) else r["branch"] for r in rec)
print(c)
import statistics as S
fold = [r for r in rec if r["branch"] == "decide_postflop_1930"]
print("fold: n", len(fold), "mean eq", S.mean(r["eq"] for r in fold), "mean req", S.mean(r["req"] for r in fold), "mean pot_odds", S.mean(r["pot_odds"] for r in fold), "mean var", S.mean(r["var"] for r in fold))
print("share where eq >= pot_odds (i.e. fold despite pot odds):", sum(r["eq"] >= r["pot_odds"] for r in fold) / len(fold))
print("share where eq >= pot_odds+0.10:", sum(r["eq"] >= r["pot_odds"] + 0.1014 for r in fold) / len(fold))
print("share where var>0 among all", sum(r["var"] > 0 for r in rec) / n)
