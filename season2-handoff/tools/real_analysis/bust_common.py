"""Shared layer for the bust / collector / calling-rule notes (docs/season2/notes/real-data-busts-and-collectors.md).
Reads the 106 matches of real-data-endgame-and-deaths.md via eg_build.build() (unchanged), hands_ok hands only.
Per action it adds: effective stack at street start, 'large' flag (bet or raise-to >= half effective stack),
facing-bettor info. Cached in the scratchpad (not in the repo)."""
from __future__ import annotations
import os, sys, pickle
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from collections import Counter, defaultdict
from tools.real_analysis.eg_build import build
from tools.real_analysis.eg_common import is_ours

CACHE = "/tmp/claude-1000/s/607335823378/scratchpad/bust_cache.pkl"
BB = 100
BLINDS = ("small_blind", "big_blind")
OUT = os.path.join(ROOT, "results", "real_analysis")
os.makedirs(OUT, exist_ok=True)


def act_rows(m, h):
    """one dict per non-blind action with context. rem = chips behind at the START of the street."""
    start = {s["bot_id"]: s["stack"] for s in h.seats}
    contrib = Counter()
    folded = set()
    rows = []
    street = -1
    srem = dict(start)
    last_aggr = None      # (bot, row index)
    for a in h.acts:
        if a.street != street:
            street = a.street
            srem = {b: start[b] - contrib[b] for b in start}
            last_aggr = None
        b = a.bot_id
        if a.action in BLINDS:
            contrib[b] += a.put
            continue
        live = [x for x in start if x not in folded]
        others = [x for x in live if x != b]
        aggr = a.action in ("raise", "all_in") and a.raise_to > a.cur_bet_before
        eff = min(srem[b], max((srem[x] for x in others), default=0)) if others else 0
        large = bool(aggr and eff > 0 and a.raise_to >= 0.5 * eff)
        r = dict(mid=m["mid"], hn=h.hand_num, idx=a.idx, bot=b, street=a.street, action=a.action, put=a.put,
                 pot=a.pot_before, to_call=a.to_call, stack=a.stack_before, cur=a.cur_bet_before, raise_to=a.raise_to,
                 allin=bool(a.all_in_after or a.action == "all_in"), aggr=aggr, eff=eff, large=large, live=len(live),
                 others=others, streetbet=a.street_bet_before, srem_self=srem[b], contrib_before=contrib[b],
                 start=start[b], bettor=None, big_face=False, face_allin=False, face_eff=0)
        if last_aggr is not None and a.to_call > 0 and a.stack_before > 0:
            bb_, brow = last_aggr
            r["bettor"] = bb_
            fe = min(srem[b], srem[bb_])
            r["face_eff"] = fe
            r["big_face"] = bool(fe > 0 and a.cur_bet_before >= 0.5 * fe)
            r["face_allin"] = brow["allin"]
            r["bettor_row"] = brow
        rows.append(r)
        contrib[b] += a.put
        if a.action == "fold":
            folded.add(b)
        if aggr:
            last_aggr = (b, r)
    return rows


def load():
    if os.path.exists(CACHE):
        return pickle.load(open(CACHE, "rb"))
    M, _, _ = build()
    hands = []
    meta = {}
    for m in M:
        meta[m["mid"]] = dict(target=m["target"], tracked=m["chip_tracked"], src=m["src"], fin=m["fin"],
                              names=m["names"], truncated=m["truncated"])
        for h in m["hands"]:
            if not m["hands_ok"].get(h.hand_num):
                continue
            start = {s["bot_id"]: s["stack"] for s in h.seats}
            contrib = Counter(); pay = Counter()
            for a in h.acts:
                contrib[a.bot_id] += a.put
            for w in h.winners:
                pay[w["bot_id"]] += w["amount"]
            hands.append(dict(mid=m["mid"], hn=h.hand_num, n=len(h.seats), n_alive=m["ra"][h.hand_num], start=start,
                              end=dict(h.stack_end), net={b: pay[b] - contrib[b] for b in start},
                              board=list(h.board), revealed={k: list(v) for k, v in h.revealed.items()},
                              rows=act_rows(m, h), positions=dict(h.positions)))
    out = (hands, meta)
    pickle.dump(out, open(CACHE, "wb"))
    return out


if __name__ == "__main__":
    hands, meta = load()
    print(len(hands), len(meta), sum(len(h["rows"]) for h in hands))
