"""Short-handed starts for the bench: two or three seats, unequal starting stacks.

The official engine cannot be told per-seat starting stacks by the official match loop:
`sandbox/match.py:run_match` builds `stacks = {bid: STARTING_STACK ...}` (match.py:~190) for every bot, and
`PokerEngine.__init__` takes `starting_stacks` per hand (engine/game.py:~94) but the loop passes the carried stacks.
Smallest wrapper that needs no edit of a vendored file: a subclass of `PokerEngine` that, for hand 0 only
(hand_id ends in `_h0000`), replaces the `starting_stacks` argument by the scenario's stacks. Hands 1 onward receive
the stacks the loop carried over from the engine's own `final_stacks`, so everything else (blinds, button, legal
actions, side pots, busts, payouts) is the unmodified engine and the unmodified match loop. Installed by patching the
name `PokerEngine` inside the worker's `sandbox.match` (same mechanism as bench/stable_engine.py).
`run_match` still reports `chip_delta` against 10,000; the runner recomputes it against the scenario stacks.

Scenario kind "short" (pool/scenarios/short_v0.json):
  {"name": "develop_short_hu_neutral_300_300", "split": "develop", "kind": "short",
   "opp": {"archetype": "neutral", "levels": ["e0", "e1"]}      # or {"reference": true}
   "hero_bb": 300, "opp_bb": [300], "hands": 200}
Hero rotates through every seat (n rotations); the opponents fill the other seats in listed order.
"""
import hashlib
import json
import random
from pathlib import Path

from . import S2_ROOT
from .scenarios import candidates, load_registry, _rng, split_of

BB = 100
REFERENCE = ["bots/aggressor", "bots/mathematician", "bots/ref_bot_2", "bots/shark", "bots/template"]


def make_start_stacks_engine_class(base, stacks_by_id):
    stacks_by_id = dict(stacks_by_id)

    class StartStacksEngine(base):
        def __init__(self, hand_id, bot_ids, dealer_seat=0, starting_stacks=None, seed=None):
            if str(hand_id).endswith("_h0000"):
                starting_stacks = {b: stacks_by_id.get(b, (starting_stacks or {}).get(b, 10_000)) for b in bot_ids}
            super().__init__(hand_id=hand_id, bot_ids=bot_ids, dealer_seat=dealer_seat,
                             starting_stacks=starting_stacks, seed=seed)

    StartStacksEngine.__name__ = "StartStacksEngine"
    return StartStacksEngine


def install(match_module, stacks_by_id):
    """Replace match_module.PokerEngine by the start-stack subclass. Returns the original."""
    orig = match_module.PokerEngine
    match_module.PokerEngine = make_start_stacks_engine_class(orig, stacks_by_id)
    return orig


# ---------------------------------------------------------------------------------- scenarios
def opponents(scn, seed, reg=None):
    """Opponent bot directories (relative to S2) for one (scenario, seed): a pure function of both."""
    k = len(scn["opp_bb"])
    opp = scn["opp"]
    if opp.get("reference"):
        rng = _rng(scn["name"], seed)
        order = REFERENCE[:]
        rng.shuffle(order)
        return order[:k]
    reg = reg or load_registry()
    rng = _rng(scn["name"], seed)
    levels = opp["levels"]
    out = []
    for j in range(k):
        lvl = levels[(seed + j) % len(levels)]          # alternate the two skill levels over seeds
        pool = [c for c in candidates(reg, [opp["archetype"]], [lvl]) if c["path"] not in out]
        c = rng.choice(pool)
        assert split_of(c["archetype"], c["perturbation_level"]) == scn["split"], (scn["name"], c["id"])
        out.append(c["path"])
    return out


def load_short(path):
    d = json.loads(Path(path).read_text())
    return d["scenarios"]


def build_specs(a, b, scenarios, seeds, hands=None, shim=True, arms="AB"):
    """Paired specs: for each scenario, seed and hero seat, arm A (bot a) and arm B (bot b) with the same engine seed
    and match_id. Returns MatchSpec list."""
    from .runner import MatchSpec, dedupe_ids
    reg = load_registry()
    specs = []
    for scn in scenarios:
        n = 1 + len(scn["opp_bb"])
        h = hands or scn.get("hands", 200)
        for seed in seeds:
            opps = [str(S2_ROOT / p) for p in opponents(scn, seed, reg)]
            opp_ids = dedupe_ids([Path(p).name for p in opps])
            for rot in range(n):
                for arm, hero in (("A", a), ("B", b)):
                    if arm not in arms:
                        continue
                    hid = Path(hero).resolve().name
                    if hid in opp_ids:
                        hid += "_hero"
                    bots = opps[:rot] + [str(hero)] + opps[rot:]
                    ids = opp_ids[:rot] + [hid] + opp_ids[rot:]
                    st = [int(x * BB) for x in scn["opp_bb"]]
                    stacks = st[:rot] + [int(scn["hero_bb"] * BB)] + st[rot:]
                    specs.append(MatchSpec(
                        bots=bots, ids=ids, seed=seed, hands=h, shim=shim, start_stacks=stacks,
                        match_id="short_%s_s%d_r%d" % (scn["name"], seed, rot),
                        tag={"arm": arm, "scenario": scn["name"], "n": n, "rot": rot, "hero": hid, "seed": seed,
                             "hero_bb": scn["hero_bb"], "opp_bb": scn["opp_bb"]}))
    return specs


# ---------------------------------------------------------------------------------- heads-up behaviour counters
_AGG = ("raise", "all_in")


def hand_stats(res):
    """Per-bot behaviour counters over the heads-up hands (exactly two players dealt) of one match record.
    Read from the engine's own `events`; `bet` = raise/all_in with nothing yet bet on the street.
      btn_n, btn_raise, btn_limp, btn_fold      : as the button (= small blind heads-up, first to act): first preflop action
      bb_vs_raise_n, bb_fold, bb_call, bb_reraise: as the big blind: first reply to the button's first preflop raise
      pfr_flop_n, pfr_flop_bet                  : flops seen by the last preflop raiser, with a free option (nothing bet yet when
                                                  he first acts on the flop): bet / not bet
      face_flop_n, face_flop_fold/_call/_raise  : every flop action that answers an opponent's bet or raise
    """
    out = {}

    def S(b):
        return out.setdefault(b, {k: 0 for k in (
            "hands", "btn_n", "btn_raise", "btn_limp", "btn_fold", "bb_vs_raise_n", "bb_fold", "bb_call", "bb_reraise",
            "pfr_flop_n", "pfr_flop_bet", "face_flop_n", "face_flop_fold", "face_flop_call", "face_flop_raise")})
    for h in res["hands"]:
        ev = h["events"]
        blinds = [e for e in ev if e["type"] == "blind"]
        if len(blinds) != 2:
            continue
        sb = next(e["bot_id"] for e in blinds if e["action"] == "small_blind")
        bb = next(e["bot_id"] for e in blinds if e["action"] == "big_blind")
        for b in (sb, bb):
            S(b)["hands"] += 1
        acts = [e for e in ev if e["type"] == "action"]
        pre = [e for e in acts if e["street"] == "preflop"]
        if pre and pre[0]["bot_id"] == sb:
            a = pre[0]["action"]
            S(sb)["btn_n"] += 1
            S(sb)["btn_raise" if a in _AGG else "btn_limp" if a in ("call", "check") else "btn_fold"] += 1
            if a in _AGG:
                rep = next((e for e in pre[1:] if e["bot_id"] == bb), None)
                if rep:
                    S(bb)["bb_vs_raise_n"] += 1
                    S(bb)["bb_reraise" if rep["action"] in _AGG else "bb_call" if rep["action"] in ("call", "check") else "bb_fold"] += 1
        pre_aggs = [e["bot_id"] for e in pre if e["action"] in _AGG]
        flop = [e for e in acts if e["street"] == "flop"]
        if flop and pre_aggs:
            pfr = pre_aggs[-1]
            first = next((e for e in flop if e["bot_id"] == pfr), None)
            if first is not None:
                prior_bet = any(e["action"] in _AGG for e in flop[:flop.index(first)])
                if not prior_bet:
                    S(pfr)["pfr_flop_n"] += 1
                    if first["action"] in _AGG:
                        S(pfr)["pfr_flop_bet"] += 1
        pend = {}                                    # bot -> True when an opponent bet/raise is waiting for his reply
        for e in flop:
            b = e["bot_id"]
            if pend.get(b):
                s = S(b)
                s["face_flop_n"] += 1
                s["face_flop_raise" if e["action"] in _AGG else "face_flop_call" if e["action"] in ("call", "check") else "face_flop_fold"] += 1
                pend[b] = False
            if e["action"] in _AGG:
                for o in (sb, bb):
                    if o != b:
                        pend[o] = True
    return out
