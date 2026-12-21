"""Statistics over the real season 1 hand histories. Every number in docs/season2/notes/real-data-analysis.md
comes from this script.  Run:  python3 -I tools/real_stats.py   (from season2-handoff)

Uses only clean hands (tools/real_logs.py reconstructed with no issue), de-duplicated by match_id, and skips the
one match with no winner records (m06).  Statistic definitions are in the notes file and in the comments here.
"""
from __future__ import annotations

import csv
import json
import math
import os
import statistics as st
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools import real_logs as R  # noqa: E402

OUT = os.path.join(R.ROOT, "data", "real_s1")
BB = 100
OUR = {"IveyBot": "9fa3d814", "skantbot8": "695ec11e"}
SKIP_FILES = {"m06_50cd0a56.json"}     # no winners[] recorded at all
MIN_HANDS = 150
OPEN_POS = ["UTG", "HJ", "CO", "BTN", "SB"]
FRACS = None


def is_aggr(a):
    return a.action in ("raise", "all_in") and a.raise_to > a.cur_bet_before


def sd(xs):
    return st.pstdev(xs) if len(xs) > 1 else 0.0


def top_share(counter, k):
    tot = sum(counter.values())
    return [(v, c / tot) for v, c in counter.most_common(k)] if tot else []


class BotAcc:
    def __init__(self):
        self.hands = 0
        self.matches = set()
        self.vpip = self.pfr = 0
        self.t3_opp = self.t3 = 0
        self.f3_opp = self.f3 = 0
        self.cb_opp = self.cb = 0
        self.fcb_opp = self.fcb = 0
        self.saw_flop = self.wtsd = self.wsd = 0
        self.open_sizes = defaultdict(Counter)       # pos -> Counter(size in BB, 0.1 resolution)
        self.t3_mult = []
        self.t3_mult_c = Counter()
        self.bet_frac = Counter()
        self.free_dec = self.free_fold = 0
        self.net = []                                 # per hand net chips
        self.net_by_match = defaultdict(list)
        self.names = Counter()
        self.busts = 0
        self.match_final = {}


def iter_clean():
    """Yield (manifest_row, Hand) for clean hands of de-duplicated, usable matches."""
    for r, p in R.load_matches(dedupe=True):
        if r["new_name"] in SKIP_FILES:
            continue
        for h in R.reconstruct_match(p):
            if h.hand_num == -1 or h.issues:
                continue
            yield r, h


def match_finals():
    out = {}
    for r, p in R.load_matches(dedupe=True):
        if r["new_name"] in SKIP_FILES:
            continue
        d = json.load(open(p))
        out[r["match_id"]] = {b["bot_id"]: (b["final_stack"], b.get("bot_name")) for b in d["bots"]}
    return out


def analyse_hand(acc: dict, r, h):
    mid = r["match_id"]
    by_bot = defaultdict(list)
    for a in h.acts:
        by_bot[a.bot_id].append(a)
    pre = [a for a in h.acts if a.street == 0 and a.action not in ("small_blind", "big_blind")]
    # preflop aggression sequence
    rc_before = {}
    rc = 0
    last_aggr_seat = None
    opener_seat, open_to = None, None
    aggr_events = []
    for a in pre:
        rc_before[a.idx] = rc
        if is_aggr(a):
            aggr_events.append(a)
            rc += 1
            last_aggr_seat = a.seat
            if rc == 1:
                opener_seat, open_to = a.seat, a.raise_to
    flop_acts = [a for a in h.acts if a.street == 1]
    folded_pre = {a.bot_id for a in pre if a.action == "fold"}
    seen_flop = bool(h.board) and len(h.board) >= 3
    flop_first_aggr = next((a for a in flop_acts if is_aggr(a) or (a.action == "raise")), None)
    win_ids = {w["bot_id"] for w in h.winners if w["amount"] > 0}
    for s in h.seats:
        b = s["bot_id"]
        A = acc[b]
        A.hands += 1
        A.matches.add(mid)
        A.names[s["name"]] += 1
        net = h.stack_end[b] - s["stack"]
        A.net.append(net)
        A.net_by_match[mid].append(net)
        mine = by_bot.get(b, [])
        mypre = [a for a in mine if a.street == 0 and a.action not in ("small_blind", "big_blind")]
        # VPIP / PFR
        if any((a.action in ("call", "raise", "all_in") and a.put > 0) for a in mypre):
            A.vpip += 1
        if any(is_aggr(a) for a in mypre):
            A.pfr += 1
        # open raise sizes
        for a in mypre:
            if is_aggr(a) and rc_before[a.idx] == 0:
                pos = h.positions[a.seat]
                A.open_sizes[pos][round(a.raise_to / BB, 1)] += 1
                break
        # 3-bet opportunity / execution: first decision when exactly one raise is in front of the player and it has not raised
        first_dec = next((a for a in mypre if rc_before[a.idx] >= 1), None)
        if first_dec is not None and rc_before[first_dec.idx] == 1 and opener_seat != first_dec.seat:
            A.t3_opp += 1
            if is_aggr(first_dec):
                A.t3 += 1
                if open_to:
                    m = first_dec.raise_to / open_to
                    A.t3_mult.append(m)
                    A.t3_mult_c[round(m * 2) / 2] += 1
        # fold to 3-bet: opener's first decision facing >= 2 raises
        if opener_seat == s["seat"]:
            dec = next((a for a in mypre if rc_before[a.idx] >= 2), None)
            if dec is not None:
                A.f3_opp += 1
                if dec.action == "fold":
                    A.f3 += 1
        # continuation bet (flop) as last preflop aggressor
        if last_aggr_seat == s["seat"] and seen_flop and b not in folded_pre:
            first_flop = next((a for a in flop_acts if a.seat == s["seat"]), None)
            if first_flop is not None and first_flop.cur_bet_before == 0:
                A.cb_opp += 1
                if first_flop.action in ("raise", "all_in"):
                    A.cb += 1
        # fold to cbet: the aggressor made the first flop bet, this bot's first decision facing it
        if (last_aggr_seat is not None and last_aggr_seat != s["seat"] and seen_flop and b not in folded_pre
                and flop_first_aggr is not None and flop_first_aggr.seat == last_aggr_seat):
            dec = next((a for a in flop_acts if a.seat == s["seat"] and a.idx > flop_first_aggr.idx), None)
            if dec is not None and dec.to_call > 0:
                A.fcb_opp += 1
                if dec.action == "fold":
                    A.fcb += 1
        # showdown stats
        if seen_flop and b not in folded_pre:
            A.saw_flop += 1
            if b in h.revealed:
                A.wtsd += 1
                if b in win_ids:
                    A.wsd += 1
        # postflop bet sizes (opening bets: to_call == 0), fraction of pot
        for a in mine:
            if a.street >= 1 and a.action == "raise" and a.to_call == 0 and a.pot_before > 0:
                A.bet_frac[round(round(a.put / a.pot_before / 0.05) * 0.05, 2)] += 1
        # free-check folds: decisions with nothing to call
        for a in mine:
            if a.action in ("small_blind", "big_blind"):
                continue
            if a.to_call == 0 and a.action in ("fold", "check", "raise", "all_in"):
                A.free_dec += 1
                if a.action == "fold":
                    A.free_fold += 1


def fmt(x, nd=4):
    return "" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else x)


def build_bot_stats():
    acc = defaultdict(BotAcc)
    n_hands = 0
    for r, h in iter_clean():
        n_hands += 1
        analyse_hand(acc, r, h)
    finals = match_finals()
    for mid, fin in finals.items():
        for b, (fs, nm) in fin.items():
            if mid in acc[b].matches:
                acc[b].match_final[mid] = fs
    rows = []
    for b, A in acc.items():
        if A.hands < MIN_HANDS:
            continue
        name = A.names.most_common(1)[0][0]
        nm_matches = len(A.matches)
        busts = sum(1 for v in A.match_final.values() if v == 0)
        bb100 = st.mean(A.net) / BB * 100
        per_match = [st.mean(v) / BB * 100 for v in A.net_by_match.values()]
        row = dict(bot_id=b, name=name, hands=A.hands, matches=nm_matches,
                   vpip=A.vpip / A.hands, pfr=A.pfr / A.hands,
                   threebet=A.t3 / A.t3_opp if A.t3_opp else None, threebet_n=A.t3, threebet_opp=A.t3_opp,
                   fold_to_3bet=A.f3 / A.f3_opp if A.f3_opp else None, fold_to_3bet_n=A.f3, fold_to_3bet_opp=A.f3_opp,
                   fold_to_cbet=A.fcb / A.fcb_opp if A.fcb_opp else None, fold_to_cbet_n=A.fcb, fold_to_cbet_opp=A.fcb_opp,
                   cbet=A.cb / A.cb_opp if A.cb_opp else None, cbet_n=A.cb, cbet_opp=A.cb_opp,
                   wtsd=A.wtsd / A.saw_flop if A.saw_flop else None, wtsd_n=A.wtsd, saw_flop=A.saw_flop,
                   wsd=A.wsd / A.wtsd if A.wtsd else None, wsd_n=A.wsd,
                   threebet_x_median=st.median(A.t3_mult) if A.t3_mult else None,
                   free_fold_rate=A.free_fold / A.free_dec if A.free_dec else None,
                   free_fold_n=A.free_fold, free_decisions=A.free_dec,
                   bust_rate=busts / nm_matches, busts=busts,
                   bb100=bb100, bb100_se_hands=sd(A.net) / BB * 100 / math.sqrt(A.hands),
                   bb100_se_matches=(sd(per_match) / math.sqrt(len(per_match))) if len(per_match) > 1 else None)
        for pos in OPEN_POS:
            c = A.open_sizes.get(pos, Counter())
            tot = sum(c.values())
            row[f"open_{pos}_n"] = tot
            for k, (v, sh) in enumerate(top_share(c, 2), start=1):
                row[f"open_{pos}_size{k}"] = v
                row[f"open_{pos}_share{k}"] = sh
        for k, (v, sh) in enumerate(top_share(A.t3_mult_c, 2), start=1):
            row[f"threebet_x_mode{k}"] = v
            row[f"threebet_x_mode{k}_share"] = sh
        for k, (v, sh) in enumerate(top_share(A.bet_frac, 3), start=1):
            row[f"postflop_bet_frac{k}"] = v
            row[f"postflop_bet_frac{k}_share"] = sh
        row["postflop_bets_n"] = sum(A.bet_frac.values())
        rows.append(row)
    rows.sort(key=lambda r: -r["hands"])
    return rows, n_hands, acc


def write_csv(path, rows, cols=None):
    cols = cols or sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 999)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()})


STAT_COLS = ["vpip", "pfr", "threebet", "fold_to_3bet", "fold_to_cbet", "cbet", "wtsd", "wsd", "free_fold_rate",
             "bust_rate", "bb100"]


POOL = {"vpip": ("vpip", None), "pfr": ("pfr", None),
        "threebet": ("threebet_n", "threebet_opp"), "fold_to_3bet": ("fold_to_3bet_n", "fold_to_3bet_opp"),
        "fold_to_cbet": ("fold_to_cbet_n", "fold_to_cbet_opp"), "cbet": ("cbet_n", "cbet_opp"),
        "wtsd": ("wtsd_n", "saw_flop"), "wsd": ("wsd_n", "wtsd_n"), "free_fold_rate": ("free_fold_n", "free_decisions")}


def pooled(rows, c):
    if POOL[c][1] is None:
        return sum(r[c] * r["hands"] for r in rows) / sum(r["hands"] for r in rows)
    n = sum(r[POOL[c][0]] for r in rows)
    d = sum(r[POOL[c][1]] for r in rows)
    return n / d if d else None


def field_aggregates(rows):
    """rows: bots with >= 150 hands, our two bots excluded."""
    out = []
    for c in STAT_COLS:
        vals = [r[c] for r in rows if r.get(c) is not None]
        qs = st.quantiles(vals, n=10) if len(vals) >= 3 else [None] * 9
        d = dict(stat=c, n_bots=len(vals), mean=st.mean(vals), sd=sd(vals), p10=qs[0], median=st.median(vals), p90=qs[8],
                 min=min(vals), max=max(vals))
        if c in POOL:
            d["pooled_all_bots"] = pooled(rows, c)
            pos = [r for r in rows if r["bb100"] > 0]
            d["pooled_bots_with_positive_bb100"] = pooled(pos, c) if pos else None
            if POOL[c][1] is not None and POOL[c][1] not in ("hands",):
                big = [r for r in rows if r.get(POOL[c][1], 0) >= 10]
                d["mean_over_bots_with_10plus_opps"] = st.mean([r[c] for r in big if r.get(c) is not None]) if big else None
                d["n_bots_10plus_opps"] = len(big)
        out.append(d)
    return out


# ---------------------------------------------------------------- our bots, situations
def situation_label(h, bot_id):
    """One mutually exclusive label per (hand, our bot), in priority order (see notes)."""
    acts = [a for a in h.acts if a.bot_id == bot_id and a.action not in ("small_blind", "big_blind")]
    pos = next((h.positions[s["seat"]] for s in h.seats if s["bot_id"] == bot_id), "?")
    pre = [a for a in h.acts if a.street == 0 and a.action not in ("small_blind", "big_blind")]
    rc = 0
    rcb = {}
    for a in pre:
        rcb[a.idx] = rc
        if is_aggr(a):
            rc += 1
    mypre = [a for a in acts if a.street == 0]
    for a in acts:
        if a.street == 3 and a.action == "call" and a.to_call > 0:
            return "river: called a bet"
    for a in acts:
        if a.street == 2 and a.action == "call" and a.to_call > 0:
            return "turn: called a bet"
    for a in acts:
        if a.street == 1 and a.action == "call" and a.to_call > 0:
            return "flop: called a bet"
    for a in acts:
        if a.street >= 1 and a.action == "fold" and a.to_call > 0:
            return f"{R.STREETS[a.street]}: folded to a bet"
    if any(a.action == "all_in" and a.street == 0 for a in mypre):
        return "preflop all-in"
    opened = next((a for a in mypre if is_aggr(a) and rcb[a.idx] == 0), None)
    if opened is not None:
        resp = next((a for a in mypre if rcb[a.idx] >= 2 and a.idx > opened.idx), None)
        if resp is not None:
            return {"fold": "opened, re-raised: folded", "call": "opened, re-raised: called"}.get(resp.action, "opened, re-raised: 4-bet+")
        if any(a.street >= 1 and a.action in ("raise", "all_in") for a in acts):
            return "opened, no re-raise: postflop bet/raise"
        return "opened, no re-raise: no postflop aggression"
    tb = next((a for a in mypre if is_aggr(a) and rcb[a.idx] == 1), None)
    if tb is not None:
        return "3-bet made"
    if any(a.street >= 1 and a.action in ("raise", "all_in") for a in acts):
        return "postflop bet/raise (not opener)"
    if mypre and mypre[0].action == "fold":
        if pos in ("SB", "BB"):
            return "preflop fold from a blind"
        return "preflop fold (not in blinds)"
    if any(a.action == "call" and a.street == 0 and rcb[a.idx] == 0 for a in mypre):
        return "limped"
    return "other (checked / called preflop open, no later call)"


def our_bot_report(acc_hands):
    res = {}
    lines = defaultdict(lambda: Counter())
    street_net = defaultdict(float)
    street_n = Counter()
    per_match = defaultdict(lambda: defaultdict(list))
    names_by_prefix = {}
    for r, h in acc_hands:
        for s in h.seats:
            for nm, pref in OUR.items():
                if s["bot_id"].startswith(pref):
                    net = h.stack_end[s["bot_id"]] - s["stack"]
                    per_match[nm][r["match_id"]].append(net)
                    lab = situation_label(h, s["bot_id"])
                    lines[lab]["n"] += 1
                    lines[lab]["chips"] += net
                    # street the hand ended for the bot
                    mine = [a for a in h.acts if a.bot_id == s["bot_id"]]
                    folded = [a for a in mine if a.action == "fold"]
                    end_street = folded[0].street if folded else {"preflop": 0, "flop": 1, "turn": 2, "river": 3}[h.street_ended]
                    key = ("folded on " if folded else "reached end on ") + R.STREETS[end_street]
                    street_net[key] += net
                    street_n[key] += 1
    return per_match, lines, street_net, street_n


def gini(xs):
    xs = sorted(xs)
    n, tot = len(xs), sum(xs)
    if tot == 0:
        return 0.0
    return sum((2 * (i + 1) - n - 1) * x for i, x in enumerate(xs)) / (n * tot)


def table_dynamics(hands_by_match, finals):
    """hands_by_match: match_id -> list of clean Hand (in order)."""
    CK = [0, 25, 50, 100, 150, 200, 300, 400, 500, 600, 700, 799]
    surv_rows, spread_rows, bust_rows = [], [], []
    for k in CK:
        alive, dist, ginis, topsh, maxmult, sds = [], Counter(), [], [], [], []
        for mid, hs in hands_by_match.items():
            h = next((x for x in hs if x.hand_num == k), None)
            if h is None:
                continue
            alive.append(len(h.seats))
            dist[len(h.seats)] += 1
            stacks = [h.stack_end[b] + 0 for b in h.stack_end]       # after-hand stacks include busted zeros
            starts = {s["bot_id"]: s["stack"] for s in h.seats}
            full = [starts.get(b, 0) for b in h.stack_end]
            ginis.append(gini(full))
            topsh.append(max(full) / sum(full))
            maxmult.append(max(full) / R.START_STACK)
            sds.append(sd(full))
        if alive:
            surv_rows.append(dict(hand_num=k, matches_observed=len(alive), mean_alive=st.mean(alive),
                                  share_all6=dist[6] / len(alive), share_le3=sum(v for a, v in dist.items() if a <= 3) / len(alive),
                                  share_heads_up=dist[2] / len(alive)))
            spread_rows.append(dict(hand_num=k, matches_observed=len(alive), mean_gini=st.mean(ginis),
                                    mean_top_stack_share=st.mean(topsh), mean_max_stack_x10k=st.mean(maxmult),
                                    mean_stack_sd=st.mean(sds)))
    # bust events: first hand whose stack_end is 0 for a bot that had chips at the start of it
    for mid, hs in hands_by_match.items():
        seen = set()
        for h in hs:
            for sdct in h.seats:
                b = sdct["bot_id"]
                if h.stack_end[b] == 0 and b not in seen:
                    seen.add(b)
                    bust_rows.append(dict(match_id=mid, hand_num=h.hand_num, bot_id=b, name=sdct["name"],
                                          n_alive_before=len(h.seats), hands_in_match_observed=len(hs)))
    return surv_rows, spread_rows, bust_rows


def main():
    os.makedirs(OUT, exist_ok=True)
    rows, n_hands, acc = build_bot_stats()
    cols = list(rows[0].keys())
    allcols = []
    for r in rows:
        for k in r:
            if k not in allcols:
                allcols.append(k)
    write_csv(os.path.join(OUT, "bot_stats.csv"), rows, allcols)
    n_bots_all = len(acc)
    print(f"clean hands analysed: {n_hands}; distinct bot ids observed: {n_bots_all}; with >= {MIN_HANDS} hands: {len(rows)}")
    print("matches used:", len({r['match_id'] for r, _ in R.load_matches(True) if r['new_name'] not in SKIP_FILES}))
    field_rows = [r for r in rows if not any(r["bot_id"].startswith(p_) for p_ in OUR.values())]
    agg = field_aggregates(field_rows)
    keys = []
    for a in agg:
        for k in a:
            if k not in keys:
                keys.append(k)
    write_csv(os.path.join(OUT, "field_aggregates.csv"), agg, keys)
    print(f"\nFIELD AGGREGATES (bots with >=150 hands, our two excluded: {len(field_rows)} bots):")
    for a in agg:
        print("  " + " ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}" for k, v in a.items()))
    nff = sum(1 for r in field_rows if r["free_fold_n"] > 0)
    print(f"\nfield bots (excl. ours) with >=1 free-check fold: {nff} of {len(field_rows)}; >=5 folds: "
          f"{sum(1 for r in field_rows if r['free_fold_n']>=5)}; >=20 folds: {sum(1 for r in field_rows if r['free_fold_n']>=20)}; "
          f"rate>1%: {sum(1 for r in field_rows if (r['free_fold_rate'] or 0)>0.01)}; rate>10%: {sum(1 for r in field_rows if (r['free_fold_rate'] or 0)>0.10)}")
    print("our bots free-check folds:", {r['name']: (r['free_fold_n'], r['free_decisions']) for r in rows if r['bot_id'].startswith(tuple(OUR.values()))})
    opp = [r for r in rows if not r["bot_id"].startswith(tuple(OUR.values()))][:25]
    t25 = [dict(name=r["name"], bot_id=r["bot_id"][:8], hands=r["hands"], matches=r["matches"], vpip=r["vpip"], pfr=r["pfr"],
                threebet=r["threebet"], fold_to_3bet=r["fold_to_3bet"], f3_n=r["fold_to_3bet_n"], f3_opp=r["fold_to_3bet_opp"],
                fold_to_cbet=r["fold_to_cbet"], fcb_n=r["fold_to_cbet_n"], fcb_opp=r["fold_to_cbet_opp"], cbet=r["cbet"],
                bb100=r["bb100"], bust_rate=r["bust_rate"], free_fold_n=r["free_fold_n"],
                open_btn=f"{r.get('open_BTN_size1','')}", postflop_top=f"{r.get('postflop_bet_frac1','')}") for r in opp]
    write_csv(os.path.join(OUT, "top25_opponents.csv"), t25, list(t25[0].keys()))
    sd_hands = sum(1 for r_, h_ in iter_clean() if h_.revealed)
    all_h = sum(1 for _ in iter_clean())
    print(f"hands with revealed cards (showdown): {sd_hands} of {all_h} clean hands ({sd_hands/all_h:.3f})")
    print("top 25 by hands:")
    for r in rows[:25]:
        print(f"  {r['bot_id'][:8]} {str(r['name'])[:18]:18s} h={r['hands']:5d} m={r['matches']:2d} vpip={r['vpip']:.3f} pfr={r['pfr']:.3f} "
              f"3b={fmt(r['threebet'],3)} f3b={fmt(r['fold_to_3bet'],2)}({r['fold_to_3bet_n']}/{r['fold_to_3bet_opp']}) "
              f"fcb={fmt(r['fold_to_cbet'],2)} cb={fmt(r['cbet'],2)} bb100={r['bb100']:.1f} bust={r['bust_rate']:.2f} ff={r['free_fold_n']}")


    # ------------------------------------------------ item 6 and 7
    hands_by_match = defaultdict(list)
    all_clean = []
    for r, h in iter_clean():
        hands_by_match[r["match_id"]].append(h)
        all_clean.append((r, h))
    per_match, lines, street_net, street_n = our_bot_report(all_clean)
    print("\nOUR BOTS (per match BB/100; hands = dealt-in hands)")
    pm_rows = []
    pooled_net, pooled_n = [], 0
    all_pm = []
    for nm, mm in per_match.items():
        vals = []
        for mid, nets in mm.items():
            bb = st.mean(nets) / BB * 100
            vals.append(bb)
            pm_rows.append(dict(bot=nm, match_id=mid, hands=len(nets), bb100=bb, net_chips=sum(nets),
                                final_stack=match_finals().get(mid, {}).get(next((b for b in match_finals().get(mid, {}) if b.startswith(OUR[nm])), ""), (None,))[0]))
            all_pm.append((bb, len(nets)))
        allnets = [x for nets in mm.values() for x in nets]
        print(f"  {nm}: matches={len(mm)} hands={len(allnets)} BB/100={st.mean(allnets)/BB*100:.1f} "
              f"SE(hands)={sd(allnets)/BB*100/math.sqrt(len(allnets)):.1f} SE(matches)={sd(vals)/math.sqrt(len(vals)):.1f} "
              f"match-mean BB/100={st.mean(vals):.1f}")
    allnets = [x for mm in per_match.values() for nets in mm.values() for x in nets]
    vals = [v for v, _ in all_pm]
    wmean = sum(v * n for v, n in all_pm) / sum(n for _, n in all_pm)
    print(f"  COMBINED (same code): bot-matches={len(vals)} hands={len(allnets)} BB/100={st.mean(allnets)/BB*100:.1f} "
          f"SE(hands)={sd(allnets)/BB*100/math.sqrt(len(allnets)):.1f} SE(bot-matches)={sd(vals)/math.sqrt(len(vals)):.1f} "
          f"hand-weighted match mean={wmean:.1f}")
    print(f"  bot-matches with positive BB/100: {sum(1 for v in vals if v>0)} of {len(vals)}")
    write_csv(os.path.join(OUT, "our_bots_by_match.csv"), pm_rows, list(pm_rows[0].keys()))
    # busts from file
    fin = match_finals()
    for nm, pref in OUR.items():
        bs = [(mid, f[next(b for b in f if b.startswith(pref))][0]) for mid, f in fin.items() if any(b.startswith(pref) for b in f)]
        print(f"  {nm} appears in {len(bs)} usable matches; busted (final stack 0) in {sum(1 for _, v in bs if v == 0)}")
    lrows = [dict(line=k, n=v["n"], chips=v["chips"], chips_per_occurrence=v["chips"] / v["n"], bb_per_100_hands_total=v["chips"] / BB / len(allnets) * 100)
             for k, v in sorted(lines.items(), key=lambda kv: kv[1]["chips"])]
    write_csv(os.path.join(OUT, "our_bots_lines.csv"), lrows, list(lrows[0].keys()))
    print("  situation lines (worst 8 by total chips), total hands", len(allnets), "net", sum(allnets))
    for r_ in lrows[:8]:
        print(f"    {r_['line']:55s} n={r_['n']:5d} chips={r_['chips']:9.0f} per={r_['chips_per_occurrence']:8.1f}")
    print("  best 3:")
    for r_ in lrows[-3:]:
        print(f"    {r_['line']:55s} n={r_['n']:5d} chips={r_['chips']:9.0f} per={r_['chips_per_occurrence']:8.1f}")
    # same labels for every other bot with >= 150 hands (field), for a relative-leak comparison
    ours_pref = tuple(OUR.values())
    fl = defaultdict(lambda: [0, 0.0])
    field_hands = 0
    elig = {r_["bot_id"] for r_ in rows if not r_["bot_id"].startswith(ours_pref)}
    for r, h in all_clean:
        for s_ in h.seats:
            if s_["bot_id"] in elig:
                field_hands += 1
                lab = situation_label(h, s_["bot_id"])
                fl[lab][0] += 1
                fl[lab][1] += h.stack_end[s_["bot_id"]] - s_["stack"]
    rel = []
    for lab, v in lines.items():
        fn, fc = fl.get(lab, [0, 0.0])
        ours_freq = v["n"] / len(allnets) * 100
        field_freq = fn / field_hands * 100
        ours_bb = v["chips"] / BB / len(allnets) * 100
        field_bb = fc / BB / field_hands * 100
        rel.append(dict(line=lab, ours_n=v["n"], ours_per100hands=ours_freq, field_per100hands=field_freq,
                        ours_bb_per100=ours_bb, field_bb_per100=field_bb, diff_bb_per100=ours_bb - field_bb,
                        ours_chips=v["chips"], ours_chips_per_occ=v["chips"] / v["n"], field_chips_per_occ=(fc / fn if fn else None)))
    rel.sort(key=lambda r_: r_["diff_bb_per100"])
    write_csv(os.path.join(OUT, "our_bots_lines_vs_field.csv"), rel, list(rel[0].keys()))
    print("  lines vs field (diff = our BB/100 contribution minus the field's), worst 6:")
    for r_ in rel[:6]:
        print(f"    {r_['line']:52s} ours n={r_['ours_n']:5d} ({r_['ours_per100hands']:.1f}/100h, {r_['ours_bb_per100']:+.1f} BB/100) "
              f"field ({r_['field_per100hands']:.1f}/100h, {r_['field_bb_per100']:+.1f}) diff={r_['diff_bb_per100']:+.1f}  chips/occ ours {r_['ours_chips_per_occ']:.0f} field {fmt(r_['field_chips_per_occ'],0)}")
    srows = [dict(outcome_street=k, n=street_n[k], chips=v, chips_per_hand=v / street_n[k]) for k, v in sorted(street_net.items())]
    write_csv(os.path.join(OUT, "our_bots_by_street.csv"), srows, list(srows[0].keys()))
    print("  by street the hand ended for us:")
    for r_ in srows:
        print(f"    {r_['outcome_street']:24s} n={r_['n']:5d} chips={r_['chips']:9.0f}")
    surv, spread, busts = table_dynamics(hands_by_match, fin)
    write_csv(os.path.join(OUT, "survival_by_hand.csv"), surv, list(surv[0].keys()))
    write_csv(os.path.join(OUT, "stack_spread.csv"), spread, list(spread[0].keys()))
    write_csv(os.path.join(OUT, "bust_events.csv"), busts, list(busts[0].keys()))
    print("\nSURVIVAL (alive players at start of hand k)")
    for r_ in surv:
        print("  ", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r_.items()})
    print("STACK SPREAD")
    for r_ in spread:
        print("  ", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r_.items()})
    hn = [b["hand_num"] for b in busts]
    nb = Counter(b["match_id"] for b in busts)
    print(f"BUSTS: {len(busts)} bust events in {len(hands_by_match)} matches (mean {len(busts)/len(hands_by_match):.2f} per match); "
          f"hand number of bust: median={st.median(hn)}, p10={st.quantiles(hn, n=10)[0]:.0f}, p90={st.quantiles(hn, n=10)[8]:.0f}")
    print("  busts per match distribution:", sorted(Counter(nb.get(m, 0) for m in hands_by_match).items()))
    for lo, hi in [(0, 50), (50, 100), (100, 200), (200, 400), (400, 800)]:
        print(f"  busts in hands [{lo},{hi}): {sum(1 for x in hn if lo <= x < hi)}")
    first = []
    for m in hands_by_match:
        hs = [b["hand_num"] for b in busts if b["match_id"] == m]
        if hs:
            first.append(min(hs))
    print(f"  first bust in a match: median hand {st.median(first)}, p10 {st.quantiles(first, n=10)[0]:.0f}, p90 {st.quantiles(first, n=10)[8]:.0f}; matches with a bust: {len(first)}")
    # final-stack dispersion from the files
    fin_ratios = []
    for mid, f in fin.items():
        stacks = sorted((v[0] for v in f.values()), reverse=True)
        fin_ratios.append(stacks[0])
    print(f"  winner's final stack: median {st.median(fin_ratios):.0f}, p10 {st.quantiles(fin_ratios, n=10)[0]:.0f}, p90 {st.quantiles(fin_ratios, n=10)[8]:.0f}")
    print(f"  matches ending with exactly one survivor: {sum(1 for f in fin.values() if sum(1 for v in f.values() if v[0] > 0) == 1)} of {len(fin)}")


if __name__ == "__main__":
    main()
