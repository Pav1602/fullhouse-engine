"""Per-entry behaviour counts, bust events, decisions and free-check folds from reconstructed hands.
Only hands with hands_ok (clean reconstruction and tracked table size == raw table size) are used."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from collections import Counter, defaultdict
from tools.real_analysis.eg_build import build
from tools.real_analysis.eg_common import is_ours

BLINDS = ("small_blind", "big_blind")


def analyse(M):
    """returns entries {(mid,bot): Counter}, busts [dict], freefolds [dict], decisions {(mid,bot): [(hand, act, free)]}"""
    ent = defaultdict(Counter)
    busts, ff = [], []
    dec = defaultdict(list)
    for m in M:
        mid = m["mid"]
        for h in m["hands"]:
            if not m["hands_ok"].get(h.hand_num):
                continue
            n_alive = m["ra"][h.hand_num]
            bots = [s["bot_id"] for s in h.seats]
            start = {s["bot_id"]: s["stack"] for s in h.seats}
            for b in bots:
                ent[(mid, b)]["hands"] += 1
            nraise = 0
            raisers = set()
            opp3, seen3 = set(), set()
            f3_pending = {}   # bot -> True once it raised and then faces >=2 raises
            folded = set()
            any_allin = False
            vpip, pfr, allin_hand = set(), set(), set()
            cum = Counter()
            bust_act = {}
            for a in h.acts:
                b = a.bot_id
                key = (mid, b)
                cum[b] += a.put
                if b in start and b not in bust_act and start[b] > 0 and cum[b] >= start[b]:
                    bust_act[b] = a
                if a.action in BLINDS:
                    continue
                if a.stack_before <= 0:
                    continue   # all-in player asked to act (engine quirk), not a decision
                c = ent[key]
                is_raise = a.action in ("raise", "all_in") and a.raise_to > a.cur_bet_before
                if a.street == 0:
                    # 3-bet opportunity: first decision facing exactly one raise, not the raiser
                    if nraise == 1 and b not in seen3 and b not in raisers:
                        c["opp3"] += 1
                        if is_raise: c["succ3"] += 1
                        seen3.add(b)
                    # fold to re-raise: bot raised earlier, now facing >=2 raises, first decision
                    if nraise >= 2 and b in raisers and b not in f3_pending:
                        f3_pending[b] = True
                        c["opp_f3"] += 1
                        if a.action == "fold": c["fold_f3"] += 1
                    if a.action in ("call", "raise", "all_in") and a.put > 0:
                        vpip.add(b)
                    if is_raise:
                        pfr.add(b); raisers.add(b)
                    if is_raise:
                        nraise += 1
                if a.action == "all_in" or a.all_in_after:
                    allin_hand.add(b)
                free = (a.action == "fold" and a.to_call == 0)
                c["decisions"] += 1
                if a.to_call == 0:
                    c["free_chances"] += 1
                if free:
                    c["free_folds"] += 1
                    ff.append(dict(mid=mid, src=m["src"], bot=b, hand=h.hand_num, street=a.street, n_alive=n_alive,
                                   in_hand=len(bots) - len(folded), prior_allin=any_allin, pot=a.pot_before,
                                   stack=a.stack_before, pos=h.positions.get(a.seat), board=list(h.board)))
                dec[key].append((h.hand_num, a.action, free, a.street))
                if a.action == "fold":
                    folded.add(a.seat)
                if a.all_in_after or a.action == "all_in":
                    any_allin = True
            for b in vpip: ent[(mid, b)]["vpip"] += 1
            for b in pfr: ent[(mid, b)]["pfr"] += 1
            for b in allin_hand: ent[(mid, b)]["allin"] += 1
            for b in bots:
                if start[b] > 0 and h.stack_end[b] == 0:
                    a = bust_act.get(b)
                    busts.append(dict(mid=mid, src=m["src"], target=m["target"], bot=b, hand=h.hand_num, n_alive=n_alive,
                                      street=(a.street if a else None), kind=(("blind" if a.action in BLINDS else
                                              ("aggressor" if (a.action in ("raise", "all_in") and a.raise_to > a.cur_bet_before) else "caller")) if a else "unknown"),
                                      stack_bb=(a.stack_before / 100 if a else None), start_stack=start[b]))
    return ent, busts, ff, dec


if __name__ == "__main__":
    M, *_ = build()
    ent, busts, ff, dec = analyse(M)
    print(len(ent), len(busts), len(ff))
    print(Counter(b["kind"] for b in busts), Counter(b["street"] for b in busts))
