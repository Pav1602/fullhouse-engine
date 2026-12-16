"""Shared decision-level table for the failure-fold study (docs/season2/notes/failure-folds.md).

Uses tools.real_analysis.eg_build.build() (6-seat complete matches; hands with hands_ok only) and replays each hand's
acts to attach the state the actor faced.  Read-only; no engine or bot code is touched.
Run: .venv/bin/python -I tools/real_analysis/fail_common.py   (prints counts)
"""
from __future__ import annotations
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from collections import defaultdict
from tools.real_analysis.eg_build import build
from tools.real_analysis.eg_common import is_ours

OUT = os.path.join(ROOT, "results", "real_analysis")
SB, BB = 50, 100


def decision_rows():
    """list of dict, one per voluntary decision (blinds excluded) in clean hands of 6-seat matches."""
    M, _, _ = build()
    rows = []
    meta = {"matches": len(M), "hands": 0}
    for m in M:
        mid = m["mid"]
        names = m["names"]
        for h in m["hands"]:
            if not m["hands_ok"].get(h.hand_num):
                continue
            meta["hands"] += 1
            stk = {s["seat"]: s["stack"] for s in h.seats}
            start = dict(stk)
            seat_of = {s["bot_id"]: s["seat"] for s in h.seats}
            stk[h.sb_seat] -= min(SB, stk[h.sb_seat])
            stk[h.bb_seat] -= min(BB, stk[h.bb_seat])
            folded, allin = set(), {s for s, v in stk.items() if v == 0}
            cur_street, last_inc, last_kind, last_sz = -1, BB, "none", 0.0
            for a in h.acts:
                if a.action in ("small_blind", "big_blind"):
                    continue
                if a.street != cur_street:
                    cur_street, last_inc, last_kind, last_sz = a.street, BB, "none", 0.0
                s = a.seat
                others = [x for x in stk if x != s and x not in folded]
                oth_allin = [x for x in others if x in allin]
                oth_chips = [x for x in others if x not in allin]
                aggr = a.action in ("raise", "all_in") and a.raise_to > a.cur_bet_before
                rows.append(dict(
                    src=m["src"], mid=mid, bot=a.bot_id, name=names.get(a.bot_id), ours=is_ours(a.bot_id),
                    hand=h.hand_num, street=a.street, pos=h.positions.get(s, "?"), n_seated=len(h.seats),
                    n_live=len(others) + 1, n_oth_allin=len(oth_allin), lone=(len(others) > 0 and not oth_chips),
                    actor_allin=(a.stack_before <= 0), spr=(a.stack_before / a.pot_before if a.pot_before else 99.0),
                    to_call=a.to_call, pot=a.pot_before, stack=a.stack_before, invested=start[s] - stk[s], action=a.action,
                    free=(a.to_call == 0), last_kind=last_kind, last_sz=last_sz, idx=a.idx))
                if a.action == "fold":
                    folded.add(s)
                stk[s] -= a.put
                if a.all_in_after or stk[s] == 0:
                    allin.add(s)
                if aggr:
                    inc = a.raise_to - a.cur_bet_before
                    short = inc < last_inc
                    if not short:
                        last_inc = inc
                    last_kind = "short_allin" if (a.action == "all_in" and short) else a.action
                    last_sz = a.raise_to / a.pot_before if a.pot_before else 0.0
    return rows, meta


def mark_dead(rows):
    """Flag decisions inside a dead-seat span: from some point to the end of the entry every decision is a fold,
    at least 5 decisions and at least one free fold (same definition as real-data-endgame-and-deaths.md)."""
    by = defaultdict(list)
    for i, r in enumerate(rows):
        by[(r["mid"], r["bot"])].append(i)
    for k, ids in by.items():
        ids.sort(key=lambda i: (rows[i]["hand"], rows[i]["idx"]))
        j = len(ids)
        while j > 0 and rows[ids[j - 1]]["action"] == "fold":
            j -= 1
        span = ids[j:]
        # trim leading non-free folds so onset is the first free fold
        while span and not rows[span[0]]["free"]:
            span = span[1:] if any(rows[i]["free"] for i in span[1:]) else []
        dead = len(span) >= 5 and any(rows[i]["free"] for i in span)
        for i in ids:
            rows[i]["dead"] = False
        if dead:
            for i in span:
                rows[i]["dead"] = True
    return rows


if __name__ == "__main__":
    rows, meta = decision_rows()
    mark_dead(rows)
    print(meta, "decisions", len(rows), "free folds", sum(r["free"] and r["action"] == "fold" for r in rows),
          "dead-span decisions", sum(r["dead"] for r in rows), "actor_allin rows", sum(r["actor_allin"] for r in rows))
