"""Enrich every logged facing-a-bet decision with hindsight quantities. Usage: hindsight.py LOGDIR OUT.jsonl [workers]
exact: eq_bettor (vs the bettor's real hand), eq_all (vs every live hand), classes of hero/bettor.
MC (own seeded Random): eq_base (vs the bot's un-narrowed base range), eq_rand (vs one random hand), eq_vr (vs the bot's assumed range, 4000 sims, de-noised)."""
import json, random, sys
from multiprocessing import Pool
from ffcommon import *

_M = None
def _init():
    global _M
    _M = load_base_module()

def range_class_dist(rng_dict, hole, board):
    """Weighted class distribution of a freq-dict range (blocked combos removed)."""
    used = set(hole) | set(board)
    tot = {c: 0.0 for c in CLASSES}
    for hc, f in rng_dict.items():
        if f <= 0:
            continue
        for combo in _M._hand_class_to_combos(hc, used):
            tot[classify(list(combo), board)] += f
    s = sum(tot.values())
    return {k: (v / s if s else 0.0) for k, v in tot.items()}, s

def enrich(rec):
    if not attach_cards(rec):
        rec["cards_ok"] = False
        return rec
    hole, board = rec["hole"], rec["board"]
    me = rec["seat"]
    rec["hero_class"] = classify(hole, board)
    live = [p[0] for p in rec["players"] if not p[2] and p[0] != me]
    rec["n_live"] = len(live)
    bs = rec["agg_seat"]
    pot_before = rec["pot"] - rec["owed"]
    rec["bet_frac"] = rec["owed"] / pot_before if pot_before > 0 else None
    rec["bettor_id"] = next((p[1] for p in rec["players"] if p[0] == bs), None)
    rec["bettor_arch"] = archetype(rec["bettor_id"])
    if bs is not None and bs in live:
        bh = rec["all_hole"][bs]
        rec["bettor_hand"] = bh
        rec["bettor_class"] = classify(bh, board)
        rec["eq_bettor"] = exact_equity(hole, [bh], board)
    else:
        rec["eq_bettor"] = None
    rec["eq_all"] = exact_equity(hole, [rec["all_hole"][s] for s in live], board) if live else None
    r = random.Random(rec["seed"] * 7919 + rec["hand_num"] * 31 + len(rec["log"]))
    n = 2000
    try:
        rec["eq_base"] = _M.equity_vs_range(hole, board, rec["base_range"], n_sims=n, rng=r) if rec["base_range"] else None
    except Exception:
        rec["eq_base"] = None
    rec["eq_rand"] = _M.equity_vs_random(hole, board, n_sims=n, n_opp=1, rng=r)
    rec["eq_vr"] = _M.equity_vs_range(hole, board, rec["v_range"], n_sims=4000, rng=r) if rec["v_range"] else None
    if rec["v_range"]:
        rec["assumed_dist"], rec["assumed_mass"] = range_class_dist(rec["v_range"], hole, board)
    if rec["base_range"]:
        rec["base_dist"], _ = range_class_dist(rec["base_range"], hole, board)
    for k in ("log", "players"):
        pass
    return rec

if __name__ == "__main__":
    recs = load_records(sys.argv[1])
    w = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    with Pool(w, initializer=_init) as p:
        out = p.map(enrich, recs, chunksize=20)
    bad = sum(1 for r in out if not r.get("cards_ok"))
    print("records", len(out), "card reconstruction mismatches", bad, file=sys.stderr)
    with open(sys.argv[2], "w") as f:
        for r in out:
            r.pop("all_hole", None); r.pop("full_board", None)
            f.write(json.dumps(r) + "\n")
