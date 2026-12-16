"""E2: frequency-implied population range (the F estimator of tools/real_analysis/bpr_f.py) evaluated live from an engine hand in progress.
Each opponent's range (s9/ghost.py Range, beta/tau/ordering from results/ghost/fit_real.json) is updated with every action it has taken in this hand, using POPULATION frequencies C
per observation key (popF.json = FIT half of the real matches, make_popF.py), never the opponent's own history.  Equity = hero vs the range of the last aggressor on this street when
facing a bet, else the minimum over live opponents.  Postflop only (needs >= 3 board cards)."""
import json, os, sys
from pathlib import Path
import numpy as np
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "tools" / "ghost"))
from s9 import ghost as G
from s9.obs import from_engine_events
import ghosteval as GE
from tools.ghost.data import decisions, key_kind, to_policy
_fit = json.load(open(S2 / "results/ghost/fit_real.json"))
PARAMS = G.Params(beta=_fit["beta"], tau=_fit["tau"], preflop=_fit["ordering"])
_pop = {k: np.array(v) for k, v in json.load(open(S2 / "results/experiments/bust/popF.json")).items()}
GE.install_ctx()


def C(key):
    kind, k = key_kind(key)
    c = _pop.get(key); c = np.zeros(3) if c is None else c
    pr = np.full(k, 0.5)
    if key_kind(key) == ("cb", 3): pr = np.array([0.0, 0.5, 0.5])
    return (c[:k] + pr) / (c[:k] + pr).sum()


def equity(eng, state, hole, board, hero_id, match_id):
    try:
        hd = {"events": eng.events, "final_stacks": {p.bot_id: p.stack for p in eng.players}, "hand_num": 0}
        rec = from_engine_events(hd, match_id, big_blind=100)
        acts = rec["actions"]; decs = decisions(rec)
        rng = {b: G.Range(params=PARAMS) for b in rec["players"]}
        last_aggr = None
        for a, d in zip(acts, decs):
            b, st = a["bot_id"], a["street"]
            if d is not None and b != hero_id:
                key, o = d
                kind, fCp, op = to_policy(key, C(key), o)
                bs = board[:st + 2] if st >= 1 else []
                rng[b].update(op, fCp, kind if kind == "fcr" else "cb", board=bs, street=st, params=PARAMS)
            act = a["action"]
            if act == "all_in": act = "raise" if a["put_in"] > a["to_call"] else "call"
            if act == "raise" and st == {"flop": 1, "turn": 2, "river": 3}[state["street"]]: last_aggr = b
        live = [p.bot_id for p in eng.players if not p.is_folded and p.bot_id != hero_id]
        if state["amount_owed"] > 0 and last_aggr in live: targets = [last_aggr]
        else: targets = live
        vals = [G.equity_vs_range(hole, board, rng[b], params=PARAMS) for b in targets]
        vals = [v for v in vals if v is not None]
        return min(vals) if vals else None
    except Exception:
        return None
