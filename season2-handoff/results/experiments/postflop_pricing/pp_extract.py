"""Decision extraction from baseline matches (base/*.json.gz) -> dec/<match_id>.json.gz.
A: hero facing the first bet on a street (nobody raised it; hero has not bet or raised that street), flop/turn/river.
B: hero's own postflop bet or raise holding two pair or better that improves on the board's own category.
Each record carries the hero's equity against the top-share-f range (grid over f), the live counts of the opponent(s) as of the start of the hand
(completed hands only, as the build's tracker), the true equity against the bettor's actual hand (A), and what the engine did.
Usage: pp_extract.py [procs=3]   (nice yourself)"""
import gzip, json, sys, os
from multiprocessing import Pool
from pathlib import Path
import pp_lib as L

HERE = L.HERE
STREET_IDX = {"flop": 1, "turn": 2, "river": 3}


def board_cat(board):
    if len(board) == 5:
        return L.handtype_rank(board)
    from collections import Counter
    c = sorted(Counter(x[0] for x in board).values(), reverse=True)
    return {4: 7, 3: 3}.get(c[0], 2 if c[:2] == [2, 2] else (1 if c[0] == 2 else 0))


def process(path):
    out = HERE / "dec" / Path(path).name
    if out.exists():
        return str(out)
    m = L.load(path)
    hero = m["hero"]; tag = m["tag"]
    counts = L.Counts()
    A, B = [], []
    dealt = 0
    for h in m["hands"]:
        if hero in h["alive"]:
            dealt += 1
            ev = h["ev"]
            hero_ev = [i for i, e in enumerate(ev) if e["type"] == "action" and e["bot_id"] == hero]
            for idx, req, reply in h["hero_reqs"]:
                try:
                    ei = hero_ev[idx]
                except IndexError:
                    continue
                st = req["street"]; board = req["community_cards"]
                cur = [e for e in ev[:ei] if e["type"] == "action" and e["street"] == st]
                hero_aggr = any(e["bot_id"] == hero and e["action"] in ("raise", "all_in") for e in cur)
                others_aggr = [e for e in cur if e["bot_id"] != hero and e["action"] in ("raise", "all_in")]
                act_ev = ev[ei]
                hole = req["your_cards"]
                npot = sum(1 for p in req["players"] if p[3] in ("active", "all_in"))
                base = {"match": m["match_id"], "family": tag["family"], "table": tag["table"], "seed": tag["seed"], "rot": tag["rot"],
                        "hand": h["n"], "idx": idx, "street": st, "npot": npot, "pot": req["pot"], "owed": req["amount_owed"],
                        "stack": req["your_stack"], "bet0": req["your_bet_this_street"], "cb": req["current_bet"], "minr": req["min_raise_to"],
                        "act": act_ev["action"], "amt": act_ev["amount"], "hole": hole, "board": board}
                if req["amount_owed"] > 0 and not hero_aggr and len(others_aggr) == 1:
                    bt = others_aggr[0]["bot_id"]
                    prev_aggr = [e for e in ev[:ei] if e["type"] == "action" and e["street"] == _prev_street(st) and e["action"] in ("raise", "all_in")]
                    role = "cbet" if (prev_aggr and prev_aggr[-1]["bot_id"] == bt) else "probe"
                    owed = req["amount_owed"]
                    r = owed / float(max(1, req["pot"] - owed))
                    r = min(r, 9.9)
                    rec = dict(base)
                    rec.update({"bettor": bt, "role": role, "cnt": counts.get("bet", role, L.cls_of(st), bt), "r": r,
                                "eqg": L.eq_grid(hole, board), "pct": L.hero_pct(hole, board),
                                "teq": L.true_eq(hole, h["hole"][bt], board)})
                    A.append(rec)
                if act_ev["action"] in ("raise", "all_in") and len(board) >= 3:
                    cat = L.handtype_rank(hole + board) if len(board) == 5 else None
                    if cat is None:                       # 3 or 4 board cards: rank counts of the 5-6 cards
                        from collections import Counter
                        cs = sorted(Counter(x[0] for x in hole + board).values(), reverse=True)
                        fl = max(Counter(x[1] for x in hole + board).values()) >= 5
                        cat = 7 if cs[0] == 4 else (6 if cs[:2] == [3, 2] or cs[:2] == [3, 3] else (5 if fl else (3 if cs[0] == 3 else (2 if cs[:2] == [2, 2] else (1 if cs[0] == 2 else 0)))))
                    if cat >= 2 and cat > board_cat(board):
                        c = L.cls_of(st)
                        opps = []
                        for p in req["players"]:
                            if p[1] != hero and p[3] == "active":
                                opps.append({"bot": p[1], "stack": p[2], "bet": p[4],
                                             "fold": [counts.get("fold", c, b, p[1]) for b in range(4)]})
                        pf_aggr = [e for e in ev[:ei] if e["type"] == "action" and e["street"] == "preflop" and e["action"] in ("raise", "all_in")]
                        prevs = _prev_street(st)
                        prev_ag = any(e["type"] == "action" and e["street"] == prevs and e["action"] in ("raise", "all_in") for e in ev[:ei])
                        is_bet = req["amount_owed"] == 0
                        excl = bool(is_bet and ((st == "flop" and pf_aggr and pf_aggr[-1]["bot_id"] == hero) or (st != "flop" and not prev_ag)))
                        rec = dict(base)
                        rec.update({"excl_other_worker": excl, "is_bet": is_bet, "cat": cat, "opps": opps, "n_allin_opp": sum(1 for p in req["players"] if p[1] != hero and p[3] == "all_in"),
                                    "eqg": L.eq_grid(hole, board)})
                        B.append(rec)
        counts.add_hand(h)
    pop = {}
    for k, v in counts.d.items():
        if k[-1] != hero:
            q = pop.setdefault("|".join(str(x) for x in k[:-1]), [0, 0]); q[0] += v[0]; q[1] += v[1]
    with gzip.open(out, "wt") as f:
        json.dump({"match": m["match_id"], "tag": tag, "dealt": dealt, "pop": pop, "A": A, "B": B}, f)
    return str(out)


def _prev_street(st):
    return {"flop": "preflop", "turn": "flop", "river": "turn"}[st]


if __name__ == "__main__":
    (HERE / "dec").mkdir(exist_ok=True)
    files = sorted((HERE / "base").glob("*.json.gz"))
    if len(sys.argv) > 2:
        files = files[: int(sys.argv[2])]
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    with Pool(min(n, 3)) as p:
        for i, r in enumerate(p.imap_unordered(process, files)):
            if i % 50 == 0:
                print(i, len(files), flush=True)
