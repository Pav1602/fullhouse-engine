"""Per-hand evidence for a feature probe: which hands the probe fired in, and what happened next.

Opt-in (BENCH_PROBE_COLLECT=1, read by bench/runner.py's worker). Nothing vendored is edited.
install() wraps sandbox.match.BotProcess.act and must run BEFORE bench.dbgcollect.install(), so
this wrapper (the inner one) still sees the `_dbg` key that dbgcollect pops. summarize() then
reads the preflop `action` events of each fired hand from the engine's hand records.
"""
import threading

FEATURE = "probe_reraise"


def install(match_module=None, feature=FEATURE):
    if match_module is None:
        from sandbox import match as match_module
    cls = match_module.BotProcess
    fired, lock, orig = [], threading.Lock(), cls.act

    def act(self, game_state):
        reply = orig(self, game_state)
        try:
            d = reply.get("_dbg") if isinstance(reply, dict) else None
            if d and d.get(feature):
                with lock:
                    fired.append({"hand_id": game_state.get("hand_id"), "bot": self.bot_id,
                                  "open_to": game_state.get("current_bet"), "min_raise_to": game_state.get("min_raise_to"),
                                  "our": reply.get("amount") if reply.get("action") == "raise" else "all_in"})
        except Exception:
            pass
        return reply

    cls.act = act
    return fired


def summarize(res, fired):
    """One record per probe firing: opponents' preflop answers, flop seen, showdown, hero chips."""
    hands = {h["hand_id"]: (i, h) for i, h in enumerate(res["hands"])}
    out = []
    for f in fired:
        i, h = hands[f["hand_id"]]
        hero = f["bot"]
        pre = [e for e in h["events"] if e["type"] == "action" and e["street"] == "preflop"]
        k = next(j for j, e in enumerate(pre) if e["bot_id"] == hero)
        opener = next(e["bot_id"] for e in pre[:k] if e["action"] in ("raise", "all_in"))
        after = pre[k + 1:]
        resp, stop = [], False
        for e in after:                        # answers until hero acts again
            if e["bot_id"] == hero:
                break
            resp.append([e["bot_id"], e["action"]])
        opener_resp = next((a for b, a in resp if b == opener), None)
        prev = res["hands"][i - 1]["final_stacks"].get(hero, 10000) if i else 10000
        out.append({"hand_num": h["hand_num"], "hero": hero, "opener": opener, "open_to": f["open_to"], "our": f["our"],
                    "opener_resp": opener_resp, "responses": resp,
                    "hero_acted_again": any(e["bot_id"] == hero for e in after),
                    "saw_flop": any(e["type"] == "street_start" and e["street"] == "flop" for e in h["events"]),
                    "showdown": bool(h.get("showdown")), "net": h["final_stacks"].get(hero, 0) - prev})
    return out
