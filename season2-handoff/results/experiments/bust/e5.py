"""E5: the 480-cell calibration table of results/experiments/postflop_pricing (pp_rules.py Table, rule A2): true equity of the hero's hand vs the bettor's actual hand by (street, bettor's bet-frequency band, size band of the bet faced, hero strength decile),
pooling chain (st,fb,sb,pd) -> (st,fb,pd) -> (st,pd) -> (pd) -> root, k = 5.  Applies to the first bet faced (hero not yet aggressive on the street, exactly one other aggressive action).
Live inputs: the bettor's bet frequency from completed hands of this match (pp_lib.Counts, same observation code as the build) shrunk with weight 2 to the population rate; hero strength percentile on the board (s9/ghost strength)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "results/experiments/postflop_pricing"))
import pp_lib as L
F_EDGES = (0.15, 0.30, 0.50); R_EDGES = (0.5, 0.75, 1.3); C = 2.0; K = 5.0
STI = {"flop": 0, "turn": 1, "river": 2}


def band(x, edges):
    for i, e in enumerate(edges):
        if x < e: return i
    return len(edges)


def cell_live(eng, state, hole, board, counts, pop, hero_id):
    """-> cell [street, f band, size band, strength decile] or None when the spot is not 'first bet faced'."""
    owed = state["amount_owed"]
    if owed <= 0 or len(board) < 3: return None
    st = state["street"]; me = state["seat_to_act"]
    sidx = L.STREETS[st]
    cur = [a for a in (eng.action_log) if False]
    # actions of this street so far from the engine's rich events
    evs = [e for e in eng.events if e["type"] == "action"]
    street_evs = []
    cur_street = None
    for e in eng.events:
        if e["type"] == "street_start": cur_street = e["street"]
        elif e["type"] == "action" and cur_street == st: street_evs.append(e)
    if cur_street != st: return None
    if any(e["bot_id"] == hero_id and e["action"] in ("raise", "all_in") for e in street_evs): return None
    others = [e for e in street_evs if e["bot_id"] != hero_id and e["action"] in ("raise", "all_in")]
    if len(others) != 1: return None
    bt = others[0]["bot_id"]
    prev = {"turn": "flop", "river": "turn", "flop": "preflop"}[st]
    prev_aggr = []; cs = None
    for e in eng.events:
        if e["type"] == "street_start": cs = e["street"]
        elif e["type"] == "action" and cs == prev and e["action"] in ("raise", "all_in"): prev_aggr.append(e)
    role = "cbet" if (prev_aggr and prev_aggr[-1]["bot_id"] == bt) else "probe"
    x, n = counts.get("bet", role, L.cls_of(st), bt)
    m = pop.get("bet|%s|%s" % (role, L.cls_of(st)), 0.3)
    f = (x + m * C) / (n + C)
    r = min(owed / float(max(1, state["pot"] - owed)), 9.9)
    pct = L.hero_pct(hole, board)
    return [STI[st], band(f, F_EDGES), band(r, R_EDGES), min(9, int(pct * 10))]
