"""Counterfactual narrowing rules on the logged flop decisions (all offline, bot functions from the control copy).
N0: no narrowing (equity vs logged base range).  N1: narrowing as logged but the DRY-board lists always (undoes the non-dry
tightening, legacy_base.py:1033-1035).  N2: strong tier never used for a single raise on a paired board (undoes 1158-1161).
N3: narrowing as logged but without the intersection effect: medium list unioned with the whole base range at half weight (diagnostic).
Writes enriched_cf.jsonl with eq_N0..N3 (4000 sims each, own seeded Random)."""
import json, random, sys
from multiprocessing import Pool
from ffcommon import load_base_module
M = None
def init():
    global M
    M = load_base_module()
def work(r):
    if r["street"] != "flop" or not r["base_range"]:
        return r
    hole, board, br = r["hole"], r["board"], r["base_range"]
    strength = r["info"].get("strength")
    rg = random.Random(r["seed"] * 104729 + r["hand_num"] * 17 + len(r["log"]))
    n = 3000
    def eqr(rng_dict):
        return M.equity_vs_range(hole, board, rng_dict, n_sims=n, rng=rg) if rng_dict else None
    r["eq_N0"] = eqr(br)
    if strength in ("medium", "strong"):
        orig = M.board_texture
        M.board_texture = lambda b: "dry"
        try:
            r["eq_N1"] = eqr(M._narrow_range(br, strength, board=board))
        finally:
            M.board_texture = orig
        last = next((e for e in reversed(r["log"]) if e[0] == r["agg_seat"]), None)
        allin = last is not None and last[1] == "all_in"
        s2 = "medium" if (strength == "strong" and r["info"].get("pf_raises") == 1 and not allin) else strength
        r["eq_N2"] = eqr(M._narrow_range(br, s2, board=board))
    else:
        r["eq_N1"] = r["eq_N2"] = r["eq"]
    return r
if __name__ == "__main__":
    R = [json.loads(l) for l in open(sys.argv[1])]
    with Pool(int(sys.argv[3]), initializer=init) as p:
        out = p.map(work, R, chunksize=25)
    with open(sys.argv[2], "w") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
