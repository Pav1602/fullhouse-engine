"""Aggression value, step 1: one row per opportunity for eight aggressive plays (see docs/season2/notes/real-data-aggression-value.md).

Run:  .venv/bin/python -I tools/real_analysis/agg_extract.py
Writes data/real_s1/analysis/agg_events.csv and agg_seathands.csv.
Uses tools.real_logs hands unchanged (clean hands only), via the cached eg_common loader.
"""
from __future__ import annotations
import csv, os, sys
from collections import defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools.real_analysis.eg_common import load_all, is_ours  # noqa: E402

AN = os.path.join(ROOT, "data", "real_s1", "analysis")
BB = 100
COLS = ["play", "sub", "match", "hand", "bot", "name", "ntab", "pos", "attempt", "act", "allin", "size", "net", "rel",
        "foldedout", "multiway", "resp_bot", "resp_act", "resp_size", "n_callers"]


def aggr(a):
    return a.action in ("raise", "all_in") and a.raise_to > a.cur_bet_before


def main():
    R = load_all()
    rows = []
    seat_rows = []
    for m in R:
        mid = m["meta"]["match_id"]
        for h in m["hands"]:
            if h.issues or not h.seats or len(h.seats) > 6:
                continue
            ntab = len(h.seats)
            start = {s["bot_id"]: s["stack"] for s in h.seats}
            name = {s["bot_id"]: s["name"] for s in h.seats}
            net = {b: h.stack_end[b] - start[b] for b in start}
            blind = defaultdict(int)
            for a in h.acts:
                if a.action in ("small_blind", "big_blind"):
                    blind[a.bot_id] += a.put
            for b in start:
                seat_rows.append((mid, h.hand_num, b, ntab, net[b]))
            A = [a for a in h.acts if a.action not in ("small_blind", "big_blind")]
            put_before = defaultdict(int)   # chips committed so far per bot (incl blinds)
            for b, v in blind.items():
                put_before[b] = v
            pos_of = {s["bot_id"]: h.positions.get(s["seat"], "?") for s in h.seats}

            def emit(play, sub, idx, a, attempt, size, foldedout, multiway, resp_bot, resp_act, resp_size, ncall, putb):
                rows.append([play, sub, mid, h.hand_num, a.bot_id, name.get(a.bot_id), ntab, pos_of[a.bot_id], int(attempt),
                             a.action, int(a.action == "all_in" or a.all_in_after), size, net[a.bot_id] / BB,
                             (net[a.bot_id] + putb) / BB, foldedout, multiway, resp_bot, resp_act, resp_size, ncall])

            def after(i, a, street, who=None):
                """foldedout flag; first responder (or specific bot) act after index i."""
                rest = [x for x in A[i + 1:]]
                same = [x for x in rest if x.street == street and x.bot_id != a.bot_id]
                later = [x for x in rest if x.street > street]
                fo = int(all(x.action == "fold" for x in same) and not later)
                cand = [x for x in same if (who is None or x.bot_id == who)]
                if who is not None:
                    cand = [x for x in rest if x.bot_id == who and x.street == street]
                if not cand:
                    return fo, "", "none"
                r = cand[0]
                cls = "fold" if r.action == "fold" else ("raise" if aggr(r) else ("call" if r.action in ("call", "all_in") else r.action))
                return fo, r.bot_id, cls

            # ---------------- preflop ----------------
            nr = 0; ncalls_after = 0; nlimp = 0; ncalls_any = 0
            raisers = []           # (bot, raise_to, idx)
            acted = defaultdict(int)
            calls_after_open = 0
            for i, a in enumerate(A):
                if a.street != 0:
                    break
                bot = a.bot_id
                first_act = acted[bot] == 0
                pos = pos_of[bot]
                is_a = aggr(a)
                cls = "raise" if is_a else a.action
                putb = put_before[bot]
                # 2: steal (first-in, last three positions before BB)
                if nr == 0 and ncalls_any == 0 and pos in ("CO", "BTN", "SB") and first_act:
                    sz = a.raise_to / BB if is_a else 0
                    fo, rb, ra = after(i, a, 0) if is_a else (0, "", "")
                    emit("2_steal", "", i, a, is_a, sz, fo, 0, rb, ra, "", 0, putb)
                # 3: raise over limpers
                if nr == 0 and nlimp >= 1 and first_act:
                    sz = a.raise_to / BB if is_a else 0
                    fo, rb, ra = after(i, a, 0) if is_a else (0, "", "")
                    emit("3_isolate", "", i, a, is_a, sz, fo, 0, rb, ra, "", nlimp, putb)
                # 1: re-raise over a single open, no callers
                if nr == 1 and ncalls_any == 0 and first_act:
                    op_bot, op_to, _ = raisers[0]
                    sz = a.raise_to / op_to if is_a else 0
                    if is_a:
                        fo, rb, ra = after(i, a, 0, who=op_bot)
                        fo2, _, _ = after(i, a, 0)
                        fo = fo2
                    else:
                        fo, rb, ra = 0, "", ""
                    emit("1_threebet", "", i, a, is_a, sz, fo, 0, rb, ra, sz, 0, putb)
                # 4: squeeze (open + >=1 caller)
                if nr == 1 and calls_after_open >= 1 and first_act:
                    op_bot, op_to, _ = raisers[0]
                    sz = a.raise_to / op_to if is_a else 0
                    if is_a:
                        fo, rb, ra = after(i, a, 0, who=op_bot)
                        fo2, _, _ = after(i, a, 0)
                        fo = fo2
                    else:
                        fo, rb, ra = 0, "", ""
                    emit("4_squeeze", "", i, a, is_a, sz, fo, 0, rb, ra, sz, calls_after_open, putb)
                # 5: four-bet (opener facing a re-raise, nr == 2)
                if nr == 2 and raisers[0][0] == bot and acted[bot] == 1 and a.to_call > 0:
                    tb_bot, tb_to, _ = raisers[1]
                    sz = a.raise_to / tb_to if is_a else 0
                    if is_a:
                        fo, rb, ra = after(i, a, 0, who=tb_bot)
                        fo2, _, _ = after(i, a, 0)
                        fo = fo2
                    else:
                        fo, rb, ra = 0, "", ""
                    emit("5_fourbet", "", i, a, is_a, sz, fo, 0, rb, ra, sz, calls_after_open, putb)
                # state update
                put_before[bot] += a.put
                acted[bot] += 1
                if is_a:
                    nr += 1
                    raisers.append((bot, a.raise_to, i))
                    calls_after_open = 0
                    ncalls_any += 0
                elif a.action == "call":
                    ncalls_any += 1
                    if nr == 0:
                        nlimp += 1
                    else:
                        calls_after_open += 1
            # chips committed by street end are needed for put_before postflop
            # ---------------- postflop ----------------
            pre_aggr_bot = raisers[-1][0] if raisers else None
            folded_pre = {a.bot_id for a in A if a.street == 0 and a.action == "fold"}
            live0 = [s["bot_id"] for s in h.seats if s["bot_id"] not in folded_pre]
            # rebuild chips put before each postflop act: use cumulative per street
            cum = defaultdict(int)
            for b, v in blind.items():
                cum[b] = v
            cum_at = {}
            for i, a in enumerate(A):
                cum_at[i] = cum[a.bot_id]
                cum[a.bot_id] += a.put
            street_info = {}
            for st in (1, 2, 3):
                idxs = [i for i, a in enumerate(A) if a.street == st]
                if idxs:
                    street_info[st] = idxs
            # live players at start of each street
            fold_cum = set(folded_pre)
            live_at = {}
            for st in (1, 2, 3):
                live_at[st] = len([s for s in h.seats if s["bot_id"] not in fold_cum])
                for i in street_info.get(st, []):
                    if A[i].action == "fold":
                        fold_cum.add(A[i].bot_id)
            # per street aggressor stats
            st_aggr = {}   # st -> list of (idx, bot)
            st_calls = {}
            for st, idxs in street_info.items():
                st_aggr[st] = [(i, A[i].bot_id) for i in idxs if aggr(A[i])]
                st_calls[st] = [i for i in idxs if A[i].action == "call"]
            for st, idxs in street_info.items():
                seen_a = defaultdict(int)
                naggr = 0
                for i in idxs:
                    a = A[i]
                    bot = a.bot_id
                    first = seen_a[bot] == 0
                    seen_a[bot] += 1
                    is_a = aggr(a)
                    putb = cum_at[i]
                    mw = int(live_at[st] >= 3)
                    # 6/7: bet by designated actor, first decision on the street with nothing to call
                    designated = None
                    play = None
                    if st == 1 and bot == pre_aggr_bot:
                        play, sub = "6_cbet", "flop"
                    elif st in (2, 3):
                        prev = st_aggr.get(st - 1, [])
                        pc = st_calls.get(st - 1, [])
                        if len(prev) == 1 and prev[0][1] == bot and any(c > prev[0][0] for c in pc):
                            play, sub = "7_barrel", ("turn" if st == 2 else "river")
                    if play and first and a.to_call == 0 and naggr == 0:
                        sz = a.raise_to / a.pot_before if is_a and a.pot_before > 0 else 0
                        if is_a:
                            fo, rb, ra = after(i, a, st)
                        else:
                            fo, rb, ra = 0, "", ""
                        emit(play, sub, i, a, is_a, sz, fo, mw, rb, ra, sz, 0, putb)
                    # 8: raise against a single flop bet
                    if st == 1 and first and naggr == 1 and a.to_call > 0 and st_aggr[1][0][1] != bot:
                        bet_bot = st_aggr[1][0][1]
                        sz = a.raise_to / a.cur_bet_before if is_a else 0
                        if is_a:
                            fo, rb, ra = after(i, a, st, who=bet_bot)
                            fo2, _, _ = after(i, a, st)
                            fo = fo2
                        else:
                            fo, rb, ra = 0, "", ""
                        emit("8_flopraise", "", i, a, is_a, sz, fo, mw, rb, ra, sz, 0, putb)
                    if is_a:
                        naggr += 1
    with open(os.path.join(AN, "agg_events.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        w.writerows(rows)
    with open(os.path.join(AN, "agg_seathands.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["match", "hand", "bot", "ntab", "net"])
        w.writerows(seat_rows)
    print(len(rows), "event rows;", len(seat_rows), "seat-hands")


if __name__ == "__main__":
    main()
