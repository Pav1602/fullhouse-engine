"""Scripted driver for the failure-state study (docs/season2/notes/failure-folds.md).

Loads each vendored engine (2026 = engine/game.py, 2027 = engine_2027/engine/game.py) under its own module name,
plays hands with in-process bots through the same loop and match_action_log convention as that engine's
sandbox/match.py (_play_hand), and records, for every request our bot receives: the state tags (lone active player,
all-in actor, short all-in earlier on the street, can_raise false, call-only, free check, ...), the reply, whether the
reply was legal, the time taken, and exceptions.  Nothing here edits an engine or a bot; bots are imported, not run
as subprocesses (the bundles are single files and never touch files or the network).

Used by tools/real_analysis/fail_engine.py (task 3), fail_own.py (task 4) and tests/test_failure_states.py.
"""
from __future__ import annotations

import importlib.util
import json
import os
import random
import sys
import time
from collections import Counter

S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GAME_PATH = {2026: os.path.join(S2, "engine", "game.py"), 2027: os.path.join(S2, "engine_2027", "engine", "game.py")}
LEGAL = ("fold", "check", "call", "raise", "all_in")
_GAMES = {}


def load_game(year):
    if year not in _GAMES:
        name = "fail_game_%d" % year
        spec = importlib.util.spec_from_file_location(name, GAME_PATH[year])
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        _GAMES[year] = mod
    return _GAMES[year]


def load_bot(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# --------------------------------------------------------------------------------------------- one engine
class Table:
    """One match: persistent stacks, dealer counter, match_action_log, exactly as sandbox/match.py run_match."""

    def __init__(self, year, bot_ids, stacks, seed, hand_offset=0, blinds=None):
        self.year = year
        self.G = load_game(year)
        self.bot_ids = list(bot_ids)
        self.stacks = dict(stacks)
        self.seed = seed
        self.log = []
        self.dealer = 0
        self.hand_num = hand_offset
        self.blinds = blinds

    def alive(self):
        return [b for b in self.bot_ids if self.stacks[b] > 0]

    def new_engine(self):
        alive = self.alive()
        kw = {}
        if self.year == 2027 and self.blinds:
            kw = dict(small_blind=self.blinds[0], big_blind=self.blinds[1])
        eng = self.G.PokerEngine(hand_id="fail_h%05d" % self.hand_num, bot_ids=alive, dealer_seat=self.dealer % len(alive),
                                 starting_stacks={b: self.stacks[b] for b in alive}, seed=self.seed * 1000003 + self.hand_num, **kw)
        return eng, alive

    def finish(self, result):
        for b, s in result["final_stacks"].items():
            self.stacks[b] = s
        self.dealer += 1
        self.hand_num += 1

    def log_entry(self, eng, seat, bot_id, raw):
        if self.year == 2026:      # raw reply (sandbox/match.py:_play_hand, 2026)
            e = {"hand_num": self.hand_num, "seat": seat, "bot_id": bot_id, "action": raw.get("action"), "amount": raw.get("amount")}
        else:                      # applied action (2027)
            a = eng.action_log[-1]
            e = {"hand_num": self.hand_num, "seat": seat, "bot_id": bot_id, "action": a["action"], "amount": a["amount"]}
        self.log.append(e)

    def request_view(self, state):
        s = json.loads(json.dumps(state))               # what the runner delivers: JSON round trip
        s["match_action_log"] = self.log[-200:]
        return s


# --------------------------------------------------------------------------------------------- state tags
def tags_of(state, eng, ctx):
    t = set()
    seat = state["seat_to_act"]
    pl = state["players"]
    me = pl[seat]
    others = [p for p in pl if p["seat"] != seat and not p["is_folded"]]
    chips = [p for p in others if not p["is_all_in"] and p["stack"] > 0]
    allin = [p for p in others if p["is_all_in"]]
    owed = state["amount_owed"]
    t.add("street:" + state["street"])
    t.add("free_check" if owed == 0 else "facing_bet")
    t.add("hu" if len(others) == 1 else ("3way" if len(others) == 2 else "4plus"))
    if allin:
        t.add("other_all_in")
    if allin and not chips:
        t.add("lone_active")                       # nobody else can bet any more
        if owed == 0:
            t.add("lone_active_free")
    if state["your_stack"] == 0 or me["is_all_in"]:
        t.add("actor_already_all_in")
    if 0 < state["your_stack"] <= owed:
        t.add("call_only")                         # cannot cover the bet
    if state.get("can_raise") is False:
        t.add("can_raise_false")
        if ctx.get("short_allin_street"):
            t.add("can_raise_false_after_short_allin")
    if ctx.get("short_allin_street"):
        t.add("after_short_all_in_this_street")
    if state["street"] == "preflop" and owed == 0 and any(e["action"] in ("raise", "all_in") and e["seat"] != seat for e in state["action_log"]):
        t.add("preflop_free_check_after_aggression")      # bots that count log aggressors may take a facing-a-raise branch here
    pot = state["pot"]
    spr = state["your_stack"] / pot if pot else 99
    t.add("spr<2" if spr < 2 else ("spr2-10" if spr < 10 else "spr>=10"))
    if pot and owed / pot >= 1.0:
        t.add("bet>=pot")
    n = len(pl)
    dealer = eng.dealer_seat
    rel = (seat - dealer) % n
    if n == 2:
        t.add("pos:SB(btn)" if rel == 0 else "pos:BB")
    else:
        t.add({0: "pos:BTN", 1: "pos:SB", 2: "pos:BB"}.get(rel, "pos:early/mid"))
    if state["your_stack"] < 100:
        t.add("stack<1bb")
    if ctx.get("hand_num", 0) >= 200:
        t.add("hand>=200")
    return t


# --------------------------------------------------------------------------------------------- judging a reply
def judge(state, reply, year):
    """Return (hard, converted): lists of reason strings.  hard = the engine folds it, the bot crashed, or it is a
    fold with nothing owed; converted = the engine silently turns it into a different legal action."""
    hard, conv = [], []
    if not isinstance(reply, dict) or reply.get("action") not in LEGAL:
        return ["bad_action:%r" % (reply.get("action") if isinstance(reply, dict) else type(reply).__name__)], conv
    try:
        json.dumps(reply)                       # runner.py emit(): json.dumps(action); a TypeError there becomes an error fold
    except (TypeError, ValueError) as e:
        hard.append("reply_not_json_serializable:" + type(e).__name__)
    a = reply["action"]
    owed = state["amount_owed"]
    amt = reply.get("amount")
    if a == "fold" and state["can_check"]:
        hard.append("fold_with_free_check")
    if a == "check" and owed > 0:
        conv.append("check_facing_bet")
    if a == "call" and owed == 0:
        conv.append("call_with_nothing_owed")
    if a == "raise":
        if isinstance(amt, float):
            conv.append("raise_amount_float")
        elif not isinstance(amt, int) or isinstance(amt, bool):
            hard.append("raise_amount_not_int")
        if isinstance(amt, (int, float)) and not isinstance(amt, bool):
            if amt < state["min_raise_to"] and amt < state["your_stack"] + state["your_bet_this_street"]:
                conv.append("raise_below_min")
            if amt > state["your_stack"] + state["your_bet_this_street"]:
                conv.append("raise_above_stack")
        if state.get("can_raise") is False:
            conv.append("raise_when_can_raise_false")
        if state["your_stack"] <= owed:
            conv.append("raise_when_cannot_cover_call")
    if a == "all_in" and state.get("can_raise") is False and state["your_stack"] > owed:
        conv.append("all_in_when_can_raise_false")
    return hard, conv


# --------------------------------------------------------------------------------------------- opponents
def opp_action(kind, state, rng):
    owed = state["amount_owed"]
    free = state["can_check"]
    can_raise = state.get("can_raise", True)
    if kind == "shove":
        return {"action": "all_in"}
    if kind == "postshove":
        return {"action": "all_in"} if state["street"] != "preflop" else ({"action": "check"} if free else {"action": "call"})
    if kind == "station":
        return {"action": "check"} if free else {"action": "call"}
    if kind == "fold":
        return {"action": "check"} if free else {"action": "fold"}
    if kind == "min":
        if can_raise and rng.random() < 0.5 and state["your_stack"] > owed:
            return {"action": "raise", "amount": state["min_raise_to"]}
        return {"action": "check"} if free else {"action": "call"}
    r = rng.random()                                                     # "rand"
    if free:
        if r < 0.55:
            return {"action": "check"}
        if r < 0.9:
            return {"action": "raise", "amount": state["min_raise_to"] + int(rng.random() * state["pot"] * 1.5)}
        return {"action": "all_in"}
    if r < 0.3:
        return {"action": "fold"}
    if r < 0.7:
        return {"action": "call"}
    if r < 0.9:
        return {"action": "raise", "amount": state["min_raise_to"] + int(rng.random() * state["pot"] * 1.5)}
    return {"action": "all_in"}


OPP_KINDS = ("shove", "postshove", "station", "fold", "min", "rand", "rand")
STACK_CHOICES = (30, 80, 150, 400, 1500, 6000, 10000, 10000, 20000)
HERO_STACKS = (600, 3000, 5000, 10000, 10000, 20000)


class Result:
    def __init__(self):
        self.requests = 0
        self.tagcount = Counter()
        self.hard = Counter()
        self.conv = Counter()
        self.exceptions = []
        self.slow = []
        self.max_s = 0.0
        self.hands = 0
        self.engine_asks_actor_all_in = 0
        self.examples = {}

    def add_example(self, tag, state):
        if tag not in self.examples:
            self.examples[tag] = {k: state[k] for k in ("street", "amount_owed", "can_check", "your_stack", "pot", "min_raise_to")}
            self.examples[tag]["can_raise"] = state.get("can_raise")


def plan_random(rng, name):
    n = rng.choice((2, 3, 3, 4, 5, 6, 6, 6))
    ids = ["opp%d" % i for i in range(n - 1)]
    ids.insert(rng.randrange(n), name)
    stacks = {b: rng.choice(STACK_CHOICES) for b in ids}
    stacks[name] = rng.choice(HERO_STACKS)
    kinds = {b: rng.choice(OPP_KINDS) for b in ids if b != name}
    return dict(ids=ids, stacks=stacks, kinds=kinds, dealer=rng.randrange(n), hands=30)


def _mk(rng, name, n, hero_stack, opp_stack_fn, kinds_fn, dealer_fn, hands=8):
    ids = ["opp%d" % i for i in range(n - 1)]
    hp = rng.randrange(n)
    ids.insert(hp, name)
    stacks = {b: (hero_stack if b == name else opp_stack_fn(rng)) for b in ids}
    kinds = {b: kinds_fn(rng) for b in ids if b != name}
    return dict(ids=ids, stacks=stacks, kinds=kinds, dealer=dealer_fn(rng, n, hp), hands=hands)


def plan_hu_short_sb_hero(rng, name):            # hero is the dealer = SB heads-up with fewer chips than the small blind
    return _mk(rng, name, 2, rng.randint(5, 49), lambda r: 10000, lambda r: "station", lambda r, n, hp: hp, 3)


def plan_hu_short_sb_opp(rng, name):             # opponent is the all-in SB, hero is BB
    return _mk(rng, name, 2, 10000, lambda r: r.randint(5, 49), lambda r: "station", lambda r, n, hp: (hp + 1) % 2, 3)


def plan_hu_short_bb(rng, name):                 # hero BB posts a partial blind
    return _mk(rng, name, 2, rng.randint(51, 99), lambda r: 10000, lambda r: r.choice(("station", "min", "rand")), lambda r, n, hp: (hp + 1) % 2, 3)


def plan_multi_blind_allin(rng, name):           # blinds that leave a player all-in, 3 to 6 players
    n = rng.randint(3, 6)
    pl = _mk(rng, name, n, 10000, lambda r: 10000, lambda r: r.choice(("station", "min", "rand", "fold")), lambda r, n_, hp: r.randrange(n_), 4)
    d = pl["dealer"]
    for off in (1, 2):
        b = pl["ids"][(d + off) % n]
        pl["stacks"][b] = rng.randint(5, 99) if b != name else rng.randint(5, 99)
    return pl


def plan_lone(rng, name):                        # opponents short and shoving after the flop: hero keeps chips behind
    n = rng.randint(3, 5)
    return _mk(rng, name, n, 10000, lambda r: r.randint(300, 2500), lambda r: r.choice(("postshove", "postshove", "shove", "station")), lambda r, n_, hp: r.randrange(n_), 6)


def plan_short_noreopen(rng, name):              # a raiser, then a short shove, then hero
    n = rng.randint(4, 6)
    pl = _mk(rng, name, n, 10000, lambda r: 10000, lambda r: r.choice(("min", "min", "station", "shove")), lambda r, n_, hp: r.randrange(n_), 6)
    k = [b for b in pl["ids"] if b != name]
    pl["stacks"][k[0]] = rng.choice((150, 220, 260, 330))
    pl["kinds"][k[0]] = "shove"
    return pl


def plan_sidepots(rng, name):
    n = rng.randint(3, 6)
    return _mk(rng, name, n, rng.choice((900, 4000, 10000)), lambda r: r.choice((200, 700, 1500, 4000, 9000)), lambda r: r.choice(("shove", "shove", "station", "rand")), lambda r, n_, hp: r.randrange(n_), 6)


PLANS = (plan_random, plan_hu_short_sb_hero, plan_hu_short_sb_opp, plan_hu_short_bb, plan_multi_blind_allin, plan_lone,
         plan_short_noreopen, plan_sidepots)


def run_hero(year, bot_mod, n_requests, seed, name="hero", slow_s=0.5, plans=PLANS, max_hands=200000):
    """Play sessions (plans cycle) until the hero bot has had n_requests requests; every request is judged and timed."""
    res = Result()
    rng = random.Random(seed)
    bot_mod.decide({"type": "warmup"})
    sess = 0
    while res.requests < n_requests and res.hands < max_hands:
        sess += 1
        plan = plans[sess % len(plans)](rng, name)
        ids, kinds = plan["ids"], plan["kinds"]
        tb = Table(year, ids, plan["stacks"], seed=seed * 7919 + sess, hand_offset=rng.choice((0, 0, 150, 400, 750)))
        tb.dealer = plan["dealer"]
        for _ in range(plan["hands"]):
            alive = tb.alive()
            if len(alive) < 2 or name not in alive:
                break
            eng, alive = tb.new_engine()
            state = eng.start_hand()
            ctx = {"hand_num": tb.hand_num}
            street, steps = eng.street, 0
            while state.get("type") == "action_request":
                seat = state["seat_to_act"]
                bid = alive[seat]
                if eng.street != street:
                    street = eng.street
                    ctx["short_allin_street"] = False
                view = tb.request_view(state)
                if bid == name:
                    tg = tags_of(view, eng, ctx)
                    t0 = time.perf_counter()
                    try:
                        reply = bot_mod.decide(view)
                        exc = None
                    except Exception as e:                      # a real bot process would answer with a fold
                        reply, exc = {"action": "fold"}, repr(e)
                    dt = time.perf_counter() - t0
                    res.requests += 1
                    res.max_s = max(res.max_s, dt)
                    for g in tg:
                        res.tagcount[g] += 1
                        res.add_example(g, view)
                    if exc:
                        res.exceptions.append((tb.hand_num, exc))
                    if dt > slow_s:
                        res.slow.append((tb.hand_num, round(dt, 3), sorted(tg)))
                    hard, conv = judge(view, reply, year)
                    for h in hard:
                        res.hard[h] += 1
                        res.examples.setdefault("HARD:" + h, dict(view_tags=sorted(tg), street=view["street"], owed=view["amount_owed"]))
                    for c in conv:
                        res.conv[c] += 1
                else:
                    reply = opp_action(kinds[bid], view, rng)
                    if view["your_stack"] == 0:
                        res.engine_asks_actor_all_in += 1
                prev_bet, prev_size = eng.current_bet, eng._last_aggression_size
                state = eng.apply_action(seat, reply)
                tb.log_entry(eng, seat, bid, reply)
                if eng.current_bet > prev_bet and (eng.current_bet - prev_bet) < prev_size:
                    ctx["short_allin_street"] = True
                steps += 1
                if steps > 1000:
                    raise RuntimeError("hand too long")
            tb.finish(state)
            res.hands += 1
    return res
