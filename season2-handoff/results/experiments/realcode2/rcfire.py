"""Host-side per-firing collector for the crude probes (Batch C). Wraps BotProcess.act from outside (no bot or s9 file is touched,
so no decision can change). A row is written for every reply whose `_dbg` payload carries a probe flag (the same condition as
bench/atlascollect.py), holding facts read from the request the bot saw and the reply it gave. Must be installed before
bench.dbgcollect (which pops `_dbg`). summarize() joins hand number and the hero's net result for the hand."""
import threading
from bench.atlascollect import PROBES


def install(M):
    cls = M.BotProcess
    rows, lock, orig = [], threading.Lock(), cls.act

    def act(self, gs):
        reply = orig(self, gs)
        try:
            d = reply.get("_dbg") if isinstance(reply, dict) else None
            feats = [k for k in PROBES if d.get(k)] if d else []
            if feats:
                me = gs.get("seat_to_act")
                pl = gs.get("players") or []
                owed = int(gs.get("amount_owed") or 0)
                mybet = int(gs.get("your_bet_this_street") or 0)
                act_ = reply.get("action")
                if act_ == "raise":
                    put = int(reply.get("amount") or 0) - mybet
                elif act_ == "call":
                    put = min(owed, int(gs.get("your_stack") or 0))
                elif act_ == "all_in":
                    put = int(gs.get("your_stack") or 0)
                else:
                    put = 0
                live = [p for p in pl if p.get("seat") != me and not p.get("is_folded") and p.get("state") not in ("folded", "busted")]
                alog = gs.get("action_log") or []
                agg = next((e for e in reversed(alog) if e.get("action") in ("raise", "all_in") and e.get("seat") != me), None)
                bysite = {p.get("seat"): p.get("bot_id") for p in pl}
                rows.append({
                    "hand_id": gs.get("hand_id"), "probes": feats, "street": gs.get("street"),
                    "hole": gs.get("your_cards"), "board": gs.get("community_cards"), "pot": gs.get("pot"), "owed": owed,
                    "put_in": put, "our": act_, "our_amount": reply.get("amount"), "hero_seat": me, "your_stack": gs.get("your_stack"),
                    "n_live": len(live) + 1, "n_players": len(pl),
                    "target_aggressor": ({"seat": agg["seat"], "bot": bysite.get(agg["seat"]), "amount": agg.get("amount")} if agg else None),
                    "live_others": [{"seat": p["seat"], "bot": p.get("bot_id"), "after_hero": ((p["seat"] - me) % 6) if me is not None else None,
                                     "bet": p.get("bet_this_street"), "stack": p.get("stack"), "all_in": p.get("is_all_in")} for p in live],
                    "base": next((k.split(".from_")[1] for k in d if ".from_" in k), None),
                    "n_prior_actions": len(alog)})
        except Exception:
            pass
        return reply
    cls.act = act
    return rows


def summarize(res, rows):
    hands = {h["hand_id"]: (i, h) for i, h in enumerate(res["hands"])}
    out = []
    for f in rows:
        i, h = hands[f["hand_id"]]
        prev = res["hands"][i - 1]["final_stacks"].get("hero", 10000) if i else 10000
        out.append(dict(f, hand_num=h["hand_num"], net=h["final_stacks"].get("hero", 0) - prev, showdown=bool(h.get("showdown"))))
    return out
