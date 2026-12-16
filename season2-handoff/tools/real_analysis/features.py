"""Per (match, bot) size events and per-bot signatures; shared by tests 1-3."""
from __future__ import annotations

import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tools.real_analysis import data as D  # noqa: E402

POS5 = ["UTG", "HJ", "CO", "BTN", "SB"]
GROUPS = ["open_any"] + [f"open_{p}" for p in POS5] + ["reraise_pre", "reraise_post", "bet_post"]
MIN_FIELD_N = 3          # events needed in a gallery signature before a mode counts as defined


def size_events(h, a):
    """Yield (group, value) for one action row; all-in actions are excluded (stack-limited, not a sizing choice)."""
    if a["action"] != "raise":
        return
    if a["street"] == 0:
        if a["cur"] == 100 and a["n_aggr"] == 0:
            v = round(a["raise_to"] / 10) / 10          # BB, 0.1 resolution
            yield "open_any", v
            if a["pos"] in POS5:
                yield "open_" + a["pos"], v
        elif a["cur"] > 100 or a["n_aggr"] >= 1:
            yield "reraise_pre", round(a["raise_to"] / a["cur"] / 0.25) * 0.25
    else:
        if a["cur"] == 0 and a["pot"] > 0:
            yield "bet_post", round(a["raise_to"] / a["pot"] / 0.05) * 0.05
        elif a["cur"] > 0:
            yield "reraise_post", round(a["raise_to"] / a["cur"] / 0.25) * 0.25


def build_events(hands):
    """ev[(match, bot)] = list of (hand_index_for_that_bot_in_match, group, value); hands_n[(match, bot)] = dealt hands."""
    ev = defaultdict(list)
    hn = defaultdict(int)
    for h in hands:
        m = h["match"]
        idx = {}
        for b, _, _ in h["seats"]:
            idx[b] = hn[(m, b)]
            hn[(m, b)] += 1
        for a in h["acts"]:
            for g, v in size_events(h, a):
                ev[(m, a["bot"])].append((idx[a["bot"]], g, v))
    return ev, hn


def hist_of(events, upto=None):
    H = defaultdict(Counter)
    for i, g, v in events:
        if upto is None or i < upto:
            H[g][v] += 1
    return H


def modes(H, min_n=MIN_FIELD_N):
    """group -> (mode, share, n, second, share2) when n >= min_n."""
    out = {}
    for g in GROUPS:
        c = H.get(g)
        if not c:
            continue
        n = sum(c.values())
        if n < min_n:
            continue
        mc = c.most_common(2)
        out[g] = (mc[0][0], mc[0][1] / n, n, mc[1][0] if len(mc) > 1 else None, mc[1][1] / n if len(mc) > 1 else 0.0)
    return out
