"""Decision-level events (rates with opportunities) shared by tests 3, 4, 6, 7.
Definitions follow docs/season2/notes/real-data-analysis.md section 3, plus a few extra rates (listed in STATS).

Event tuple: (stat, bot, match, hand_num, success, n_players, opp, pos, street, tc_pot, tc_stack)
  opp = bot id of the last aggressor the decision faces (None when not applicable)
"""
from __future__ import annotations

import os
import pickle
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.real_analysis import data as D  # noqa: E402

CACHE = os.path.join(D.AN, "_events.pkl")
STATS = ["vpip", "pfr", "rfi_open", "limp", "t3", "f3", "cb", "fcb", "steal_def_fold", "fold_pre_raise", "fold_post_bet",
         "raise_post_bet", "bet_post"]
# stat -> (opportunity description)
DESC = {
    "vpip": "per dealt hand: voluntary chips preflop", "pfr": "per dealt hand: preflop raise above the bet",
    "rfi_open": "first in (everyone folded to bot, not BB): open raise", "limp": "first in: call (limp)",
    "t3": "first decision facing exactly one raise (not the opener): raise", "f3": "opener facing 2+ raises: fold",
    "cb": "last preflop raiser acts first on flop, nothing to call: bet", "fcb": "facing the c-bet, first decision: fold",
    "steal_def_fold": "SB/BB facing a first-in raise from CO/BTN/SB: fold",
    "fold_pre_raise": "any preflop decision facing a raise: fold", "fold_post_bet": "any postflop decision facing a bet: fold",
    "raise_post_bet": "any postflop decision facing a bet: raise", "bet_post": "postflop decision with nothing to call: bet"}


def is_aggr(a):
    return a["aggr"]


def hand_events(h, out, faced):
    m, hn, npl = h["match"], h["hand"], h["n_players"]
    acts = [a for a in h["acts"]]
    by_bot = defaultdict(list)
    for a in acts:
        by_bot[a["bot"]].append(a)
    pre = [a for a in acts if a["street"] == 0]
    rc = 0
    opener = open_to = None
    opener_pos = None
    last_aggr = None
    first_in_open = None   # opener if no voluntary action preceded the open
    vol_before_open = False
    for a in pre:
        a["_rc"] = rc
        if a["aggr"]:
            rc += 1
            last_aggr = a["bot"]
            if rc == 1:
                opener, open_to, opener_pos = a["bot"], a["raise_to"], a["pos"]
                first_in_open = not vol_before_open
        elif a["action"] == "call" and rc == 0 and a["put"] > 0:
            vol_before_open = True
    flop = [a for a in acts if a["street"] == 1]
    folded_pre = {a["bot"] for a in pre if a["action"] == "fold"}
    saw_flop = len(h["board"]) >= 3
    flop_first_aggr = next((a for a in flop if a["aggr"] or a["action"] == "raise"), None)
    for b, seat, st0 in h["seats"]:
        mine = by_bot.get(b, [])
        mypre = [a for a in mine if a["street"] == 0]
        pos = h["pos"][b]
        ev = lambda stat, succ, opp=None, street=0, tcp=None, tcs=None: out.append(
            (stat, b, m, hn, int(succ), npl, opp, pos, street, tcp, tcs))
        ev("vpip", any(a["action"] in ("call", "raise", "all_in") and a["put"] > 0 for a in mypre))
        ev("pfr", any(a["aggr"] for a in mypre))
        # first-in decisions
        first = mypre[0] if mypre else None
        if first is not None and first["_rc"] == 0 and pos != "BB" and not any(
                x["action"] == "call" and x["put"] > 0 for x in pre if x["idx"] < first["idx"]):
            ev("rfi_open", first["aggr"])
            ev("limp", first["action"] == "call")
        # 3-bet opportunity
        fd = next((a for a in mypre if a["_rc"] >= 1), None)
        if fd is not None and fd["_rc"] == 1 and opener != b:
            ev("t3", fd["aggr"], opp=opener)
            if first_in_open and pos in ("SB", "BB") and opener_pos in ("CO", "BTN", "SB"):
                ev("steal_def_fold", fd["action"] == "fold", opp=opener)
        if opener == b:
            fd2 = next((a for a in mypre if a["_rc"] >= 2), None)
            if fd2 is not None:
                ev("f3", fd2["action"] == "fold", opp=fd2["last_aggr"])
        for a in mypre:
            if a["to_call"] > 0 and a["_rc"] >= 1 and a["action"] in ("fold", "call", "raise", "all_in"):
                ev("fold_pre_raise", a["action"] == "fold", opp=a["last_aggr"], tcp=a["to_call"] / a["pot"], tcs=min(1.0, a["to_call"] / max(a["stack"], 1)))
                faced.append((b, m, hn, 0, a["to_call"] / a["pot"], min(1.0, a["to_call"] / max(a["stack"], 1)), int(a["action"] == "fold"), a["last_aggr"]))
        # c-bet
        if last_aggr == b and saw_flop and b not in folded_pre:
            ff = next((a for a in flop if a["bot"] == b), None)
            if ff is not None and ff["cur"] == 0:
                ev("cb", ff["aggr"], street=1)
        if (last_aggr is not None and last_aggr != b and saw_flop and b not in folded_pre and flop_first_aggr is not None
                and flop_first_aggr["bot"] == last_aggr):
            dec = next((a for a in flop if a["bot"] == b and a["idx"] > flop_first_aggr["idx"]), None)
            if dec is not None and dec["to_call"] > 0:
                ev("fcb", dec["action"] == "fold", opp=last_aggr, street=1,
                   tcp=dec["to_call"] / dec["pot"], tcs=min(1.0, dec["to_call"] / max(dec["stack"], 1)))
        for a in mine:
            if a["street"] >= 1 and a["action"] in ("fold", "call", "raise", "all_in", "check"):
                if a["to_call"] > 0 and a["action"] != "check":
                    ev("fold_post_bet", a["action"] == "fold", opp=a["last_aggr"], street=a["street"],
                       tcp=a["to_call"] / a["pot"], tcs=min(1.0, a["to_call"] / max(a["stack"], 1)))
                    ev("raise_post_bet", a["aggr"], opp=a["last_aggr"], street=a["street"])
                    faced.append((b, m, hn, a["street"], a["to_call"] / a["pot"], min(1.0, a["to_call"] / max(a["stack"], 1)), int(a["action"] == "fold"), a["last_aggr"]))
                elif a["to_call"] == 0:
                    ev("bet_post", a["aggr"] or a["action"] == "raise", street=a["street"])


def load(force=False):
    if os.path.exists(CACHE) and not force:
        with open(CACHE, "rb") as fh:
            return pickle.load(fh)
    d = D.load()
    out, faced = [], []
    for h in d["hands"]:
        hand_events(h, out, faced)
    res = dict(events=out, faced=faced)
    with open(CACHE, "wb") as fh:
        pickle.dump(res, fh, protocol=4)
    return res


if __name__ == "__main__":
    r = load(force=True)
    from collections import Counter
    c = Counter(e[0] for e in r["events"])
    s = Counter(e[0] for e in r["events"] if e[4])
    for k in STATS:
        print(f"{k:16s} opps {c[k]:7d} success {s[k]:7d} rate {s[k]/max(c[k],1):.3f}")
    print("faced-bet decisions:", len(r["faced"]))
