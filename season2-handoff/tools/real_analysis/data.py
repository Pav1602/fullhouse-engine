"""Shared data layer for the real-data idea tests (docs/season2/notes/real-data-idea-tests.md).

Loads our 44 matches plus the 81 public match files, reconstructs hands with tools/real_logs.py (unchanged),
keeps only clean hands, de-duplicates by match_id (our copy wins), and flattens to per-action rows with the extra
context the tests need (minimum raise-to, last aggressor, live players).  Cached in data/real_s1/analysis/_cache.pkl.

Run:  .venv/bin/python -I tools/real_analysis/data.py
"""
from __future__ import annotations

import csv
import os
import pickle
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools import real_logs as R  # noqa: E402

AN = os.path.join(ROOT, "data", "real_s1", "analysis")
CACHE = os.path.join(AN, "_cache.pkl")
PUB_MANIFEST = os.path.join(ROOT, "data", "real_s1", "public", "MANIFEST.csv")
SKIP_FILES = {"m06_50cd0a56.json"}   # no winners[] recorded (same exclusion as tools/real_stats.py)
BB = 100


def match_files():
    """[(source, match_id, path)] ours first, then public; dedupe by match_id."""
    out, seen = [], set()
    for r, p in R.load_matches(dedupe=True):
        if r["new_name"] in SKIP_FILES or r["match_id"] in seen:
            continue
        seen.add(r["match_id"])
        out.append(("ours", r["match_id"], p))
    with open(PUB_MANIFEST) as fh:
        for r in csv.DictReader(fh):
            if r["status"] != "complete" or int(r["n_hands"] or 0) == 0 or r["match_id"] in seen:
                continue
            p = os.path.join(ROOT, "data", "real_s1", "public", r["source"], os.path.basename(r["new_path"]))
            seen.add(r["match_id"])
            out.append(("public:" + r["source"].split("__")[0], r["match_id"], p))
    return out


def flatten(source, h):
    """Hand -> dict with augmented action rows (tuples as dicts for clarity)."""
    acts = []
    cur = {}
    folded = set()
    allin = set()
    street = -1
    cur_bet = 0
    last_inc = BB
    last_aggr = None
    n_aggr = 0
    for a in h.acts:
        if a.action in ("small_blind", "big_blind"):
            cur_bet = max(cur_bet, a.raise_to)
            continue
        if a.street != street:
            street = a.street
            if street > 0:
                cur_bet = 0
                last_inc = BB
                last_aggr = None
                n_aggr = 0
        live = len(h.seats) - len(folded)
        aggr = a.action in ("raise", "all_in") and a.raise_to > a.cur_bet_before
        acts.append(dict(
            bot=a.bot_id, seat=a.seat, street=a.street, action=a.action, amount=a.amount, put=a.put,
            pot=a.pot_before, to_call=a.to_call, stack=a.stack_before, have=a.street_bet_before,
            cur=a.cur_bet_before, raise_to=a.raise_to, pos=h.positions.get(a.seat, "?"),
            min_raise_to=a.cur_bet_before + last_inc, last_inc=last_inc, n_aggr=n_aggr, last_aggr=last_aggr,
            live=live, aggr=aggr, free=(a.to_call == 0), idx=a.idx))
        if a.action == "fold":
            folded.add(a.bot_id)
        if aggr:
            inc = a.raise_to - a.cur_bet_before
            if inc >= last_inc:
                last_inc = inc
            n_aggr += 1
            last_aggr = a.bot_id
            cur_bet = a.raise_to
    return dict(
        source=source, match=h.match_id, hand=h.hand_num, seats=[(s["bot_id"], s["seat"], s["stack"]) for s in h.seats],
        pos={s["bot_id"]: h.positions.get(s["seat"], "?") for s in h.seats}, acts=acts, board=h.board,
        revealed=h.revealed, winners=[(w["bot_id"], w["amount"]) for w in h.winners], pot=h.pot,
        end=h.stack_end, street_ended=h.street_ended, n_players=len(h.seats))


def build():
    hands, names, stats = [], defaultdict(lambda: defaultdict(int)), defaultdict(int)
    for source, mid, p in match_files():
        import json
        d = json.load(open(p))
        for b in d["bots"]:
            names[b["bot_id"]][b.get("bot_name")] += 1
        n = nclean = 0
        for h in R.reconstruct_match(p):
            if h.hand_num == -1:
                continue
            n += 1
            if h.issues or not h.seats:
                continue
            nclean += 1
            hands.append(flatten(source, h))
        stats[source] += nclean
        stats[source + "_all"] += n
    return dict(hands=hands, names={k: dict(v) for k, v in names.items()}, stats=dict(stats))


def load(force=False):
    if os.path.exists(CACHE) and not force:
        with open(CACHE, "rb") as fh:
            return pickle.load(fh)
    d = build()
    os.makedirs(AN, exist_ok=True)
    with open(CACHE, "wb") as fh:
        pickle.dump(d, fh, protocol=4)
    return d


def bot_hand_counts(hands):
    c = defaultdict(int)
    for h in hands:
        for b, _, _ in h["seats"]:
            c[b] += 1
    return c


if __name__ == "__main__":
    d = load(force=True)
    hs = d["hands"]
    c = bot_hand_counts(hs)
    print("clean hands:", len(hs), "matches:", len({h['match'] for h in hs}), "bots:", len(c))
    print("per source (clean / all):", {k: v for k, v in d["stats"].items()})
    for t in (150, 300, 600):
        print(f"bots with >= {t} hands:", sum(1 for v in c.values() if v >= t))
    print("rows (actions):", sum(len(h['acts']) for h in hs))
