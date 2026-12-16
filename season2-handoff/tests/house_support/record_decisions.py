"""Fidelity test, side A. Plays official-engine matches (sandbox/match.run_match, engine/game.py)
with the ADAPTED house bots running in-process, and records for every decision:
  - the adapter's reply, and
  - an independently built fhr3 Observation/LegalActions, made from engine INTERNALS
    (PokerEngine attributes and its dealer seat), not from the state dict the bot sees.
Output: JSONL. Run with .venv/bin/python (3.10).  Usage: record_decisions.py OUT TABLES HANDS SEED
"""
import importlib.util
import json
import random
import sys
from pathlib import Path

S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
from engine import game as G          # noqa: E402
from sandbox import match as M        # noqa: E402

HOUSE = S2 / "pool" / "house"
out_path, n_tables, n_hands, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])

ids = sorted(p.name for p in HOUSE.iterdir() if (p / "bot.py").exists())
mods = {}
for i, bid in enumerate(ids):
    spec = importlib.util.spec_from_file_location("housebot_%d" % i, HOUSE / bid / "bot.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    mods[bid] = m

# Sensitivity check: HOUSE_MUTATE breaks the adapter on purpose; the comparison must then fail.
import os                                                       # noqa: E402
_mut = os.environ.get("HOUSE_MUTATE")
for _m in mods.values():
    if _mut == "hu_roles_swapped":
        _orig_pos = _m._positions
        _m._positions = lambda players, log, _o=_orig_pos: ([1 - x for x in _o(players, log)] if len(players) == 2 else _o(players, log))
    elif _mut == "limp_counted_as_raise":
        _orig_h = _m._preflop_history
        _m._preflop_history = lambda log, pos, _o=_orig_h: tuple(
            r if r.kind.value != "cc" else type(r)(r.seat, r.street, type(r.kind)("br"), r.amount) for r in _o(log, pos))

ENG = {"e": None, "hist": [], "ord": {}}
_orig_build, _orig_start, _orig_apply = G.PokerEngine._build_state, G.PokerEngine.start_hand, G.PokerEngine.apply_action


def _start(self):
    ENG["e"], ENG["hist"], ENG["ord"] = self, [], {}
    return _orig_start(self)


def _apply(self, seat, raw):
    before_bet, before_inv = self.current_bet, self.players[seat].total_invested
    street = {"preflop": 0, "flop": 1, "turn": 2, "river": 3}[self.street]
    res = _orig_apply(self, seat, raw)
    a = self.action_log[-1]
    p = self.players[seat]
    if a["action"] == "fold":
        kind, amt = "f", None
    elif self.current_bet > before_bet:
        kind, amt = "br", p.bet_this_street
    else:
        kind, amt = "cc", p.total_invested - before_inv
    ENG["hist"].append([seat, street, kind, amt])
    return res


G.PokerEngine.start_hand, G.PokerEngine.apply_action = _start, _apply
rows = []


def independent_view(state):
    e = ENG["e"]
    n, seat = e.n, state["seat_to_act"]
    if n == 2:
        sb = e.dealer_seat
        pos = [1 if s == sb else 0 for s in range(n)]
    else:
        pos = [(s - (e.dealer_seat + 1)) % n for s in range(n)]
    st, bets, act = [0] * n, [0] * n, [False] * n
    for pl in e.players:
        st[pos[pl.seat]], bets[pos[pl.seat]], act[pos[pl.seat]] = pl.stack, pl.bet_this_street, not pl.is_folded
    me = e.players[seat]
    owed = max(0, e.current_bet - me.bet_this_street)
    rmax = me.stack + me.bet_this_street
    can_raise = me.stack > owed and any((not q.is_folded) and (not q.is_all_in) and q.seat != seat for q in e.players)
    street = {"preflop": 0, "flop": 1, "turn": 2, "river": 3}[e.street]
    hist = [[pos[s], stg, k, a] for s, stg, k, a in ENG["hist"]] if street == 0 else []
    key = (e.hand_id, seat)
    ordn = ENG["ord"].get(key, 0)
    ENG["ord"][key] = ordn + 1
    return {
        "obs": {"seat": pos[seat], "k": n, "street": street, "hole": [str(c) for c in me.hole_cards],
                "board": [str(c) for c in e.community_cards], "stacks": st, "bets": bets, "pot": e.pot,
                "active": act, "history": hist},
        "legal": {"can_fold": owed > 0, "call_amount": min(owed, me.stack),
                  "raise_min": min(e.current_bet + e.min_raise, rmax) if can_raise else None,
                  "raise_max": rmax if can_raise else None},
        "owed": owed, "ordinal": ordn, "n_alive": n,
    }


class InProc:
    def __init__(self, bot_id, bot_path):
        self.bot_id, self.errors = bot_id, []
        self.mod = mods[bot_id]
        self.cfg = self.mod.CONFIG

    def warmup(self):
        self.mod.decide({"type": "warmup"})

    def act(self, state):
        state = json.loads(json.dumps(state))      # same wire format as the real runner
        view = independent_view(state)
        reply = self.mod.decide(state)
        rows.append({"agent_id": self.bot_id, "seed": self.cfg["seed"], "hand_id": state["hand_id"],
                     "reply": reply, **view})
        return reply

    def stop(self):
        pass


M.BotProcess = InProc
rng = random.Random(seed)
tot = 0
for t in range(n_tables):
    table = rng.sample(ids, 6)
    r = M.run_match("fid%02d" % t, {b: str(HOUSE / b) for b in table}, n_hands=n_hands, seed=seed * 1000 + t)
    tot += r["n_hands"]
with open(out_path, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(json.dumps({"decisions": len(rows), "hands": tot, "tables": n_tables}))
