"""Big-pot range study (bpr_*): shared loading, split, line definition, events.
FIT/TEST = parity of the match id (int(uuid hex,16) % 2 == 0 -> FIT). Single process."""
from __future__ import annotations
import os, sys, pickle
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2); sys.path.insert(0, os.path.join(S2, "tools", "ghost"))
from collections import defaultdict
import numpy as np
from tools.ghost.data import load_real          # cached pickle: clean hands with revealed hole cards
from s9 import ghost as G

OUT = os.path.join(S2, "results", "real_analysis")
BB = 100
OURS = ("9fa3d814", "695ec11e")
SIZE_B = [(0.0, 0.4), (0.4, 0.8), (0.8, 1.3), (1.3, 1e9)]   # bet / pot at street start


def split_of(mid):
    return "fit" if int(mid.replace("-", ""), 16) % 2 == 0 else "test"


def size_bucket(f):
    for i, (lo, hi) in enumerate(SIZE_B):
        if f < hi:
            return i
    return len(SIZE_B) - 1


def is_aggr(a):
    return a["action"] == "raise" or (a["action"] == "all_in" and a["put_in"] > a["to_call"])


def hand_facts(rec):
    contrib = defaultdict(int)
    for b, v in rec["blinds"].items():
        contrib[b] += v
    for a in rec["actions"]:
        contrib[a["bot_id"]] += a["put_in"]
    cs = sorted(contrib.values(), reverse=True)
    unc = (cs[0] - cs[1]) if len(cs) > 1 and cs[0] > cs[1] else 0
    contested = sum(cs) - unc
    allin = any(a["action"] == "all_in" or (a["stack_before"] > 0 and a["put_in"] >= a["stack_before"]) for a in rec["actions"])
    return contested, allin


def line_of(rec, t, who, role):
    """Line of player `who` (role 'B' bettor: who made the last aggression before t; 'C' caller: who acts at t and calls it).
    Uses only actions with index <= t.  Features: street, role, size bucket of the street-total bet over the pot at street
    start (preflop: over 8 BB), all-in flag, number of raises on the street (1, 2+), preflop raise level (0 limped, 1 raised,
    2 re-raised, 3 4-bet+; preflop = level of this bet), players still in, did `who` bet/raise on an earlier postflop street."""
    acts = rec["actions"]
    st = acts[t]["street"]
    j = None
    for i in range(t - 1, -1, -1):
        if acts[i]["street"] != st:
            break
        if is_aggr(acts[i]):
            j = i; break
    if j is None:
        return None
    aj = acts[j]
    pot_start = next(x["pot_before"] for x in acts if x["street"] == st)
    n_street_raises = sum(1 for x in acts[: j + 1] if x["street"] == st and is_aggr(x))
    prior_in = sum(x["put_in"] for x in acts[:j] if x["street"] == st and x["bot_id"] == aj["bot_id"])
    if st == 0:
        prior_in += rec["blinds"].get(aj["bot_id"], 0)
    bet_total = prior_in + aj["put_in"]
    allin = aj["action"] == "all_in" or (aj["stack_before"] > 0 and aj["put_in"] >= aj["stack_before"])
    f = bet_total / BB / 8.0 if st == 0 else bet_total / max(pot_start, 1)
    if st == 0:
        pf = min(n_street_raises, 3)
    else:
        pf_r = sum(1 for x in acts if x["street"] == 0 and is_aggr(x))
        pf = min(pf_r, 3)
    folded = {x["bot_id"] for x in acts[:t] if x["action"] == "fold"}
    nalive = len([b for b in rec["players"] if b not in folded])
    prior = int(any(is_aggr(x) and x["bot_id"] == who and 1 <= x["street"] < st for x in acts[:t]))
    return dict(street=st, role=role, size=size_bucket(f), allin=int(allin), nr=min(n_street_raises, 2), pf=pf,
                np=2 if nalive <= 2 else 3, prior=prior, ratio=f, j=j)


KEYS = ["street", "role", "size", "nr", "pf", "np", "prior"]   # back-off: drop from the right


def line_key(L, depth):
    """depth 0 = full line; larger depth = coarser; (street, role, size|allin) -> (street, role) -> (street,)"""
    sz = ("A" if L["allin"] else L["size"])
    full = (L["street"], L["role"], sz, L["nr"], L["pf"], L["np"], L["prior"])
    cut = {0: 7, 1: 6, 2: 5, 3: 4, 4: 3, 5: 2, 6: 1}[depth]
    return full[:cut]


def build_events(matches):
    """-> list of events. Event = P calls (index t) a bet by O; both shown. Also gives reverse row (O vs P's call range)."""
    ev = []
    for m in matches:
        for h in m["hands"]:
            rec, hole, board = h["rec"], h["hole"], h["board"]
            if len(hole) < 2:
                continue
            acts = rec["actions"]
            contested, allin = hand_facts(rec)
            big = contested >= 50 * BB or allin
            for t, a in enumerate(acts):
                p = a["bot_id"]
                if p not in hole or a["action"] not in ("call", "all_in") or is_aggr(a):
                    continue
                if a["to_call"] <= 0 or a["put_in"] <= 0:
                    continue
                st = a["street"]
                o = None
                for i in range(t - 1, -1, -1):
                    if acts[i]["street"] != st:
                        break
                    if is_aggr(acts[i]):
                        o = acts[i]["bot_id"]; break
                if o is None or o == p or o not in hole:
                    continue
                if st >= 1 and len(board) < st + 2:
                    continue
                Lf = line_of(rec, t, o, "B")
                Lr = line_of(rec, t, p, "C")
                folded = {x["bot_id"] for x in acts[:t] if x["action"] == "fold"}
                live = [b for b in rec["players"] if b not in folded]
                ev.append(dict(mid=m["match_id"], split=m["split"], hn=rec["hand_num"], t=t, st=st, p=p, o=o,
                               hole_p=hole[p], hole_o=hole[o], board=board[: (st + 2 if st else 0)],
                               pot_before=a["pot_before"], call=min(a["to_call"], a["put_in"]) if a["action"] == "all_in" else a["to_call"],
                               put=a["put_in"], tocall=a["to_call"], big=bool(big), contested=contested, allin_hand=bool(allin), nlive=len(live),
                               Lf=Lf, Lr=Lr))
    return ev


def load_split():
    ms = load_real()
    for m in ms:
        m["split"] = split_of(m["match_id"])
    return ms


if __name__ == "__main__":
    ms = load_split()
    ev = build_events(ms)
    from collections import Counter
    print("matches", Counter(m["split"] for m in ms))
    print("showdown hands", Counter((m["split"]) for m in ms for h in m["hands"] if len(h["hole"]) >= 2))
    print("events", Counter((e["split"], e["big"]) for e in ev))
    print("events by street (big, test)", Counter(e["st"] for e in ev if e["big"] and e["split"] == "test"))
    print("HU big test", sum(1 for e in ev if e["big"] and e["split"] == "test" and e["nlive"] == 2))
    print("ours as P big test", sum(1 for e in ev if e["big"] and e["split"] == "test" and e["p"].startswith(OURS)))
    print("noL", sum(1 for e in ev if e["Lf"] is None or e["Lr"] is None))
