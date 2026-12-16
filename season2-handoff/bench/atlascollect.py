"""Per-firing evidence for the atlas probes (s9/probes_atlas.py) and probe_reraise.

Opt-in (BENCH_ATLAS_COLLECT=1, read by bench/runner.py's worker); must be installed BEFORE
bench.dbgcollect.install() so that this (inner) wrapper still sees the `_dbg` key. One record per
decision in which a probe changed the hero's action: street, which probe(s), what the base would have
done, the opponents' actions that followed in the same betting round (until the hero acts again),
and the hero's net chips over the whole hand.
"""
import threading

PROBES = ("steal", "steal_all", "isolate", "squeeze", "fourbet", "cbet_small", "cbet_big", "barrel",
          "stab", "raise_bet", "float", "probe_reraise", "bb_defend", "value_big")


def install(match_module=None):
    if match_module is None:
        from sandbox import match as match_module
    cls = match_module.BotProcess
    fired, lock, orig = [], threading.Lock(), cls.act

    def act(self, game_state):
        reply = orig(self, game_state)
        try:
            d = reply.get("_dbg") if isinstance(reply, dict) else None
            if d:
                feats = [k for k in PROBES if d.get(k)]
                if feats:
                    base = [k.split(".from_")[1] for k in d if ".from_" in k]
                    with lock:
                        fired.append({"hand_id": game_state.get("hand_id"), "bot": self.bot_id, "feats": feats,
                                      "street": game_state.get("street"), "n_prior": len(game_state.get("action_log") or []) - 2,
                                      "pot": game_state.get("pot"), "base": base[0] if base else None,
                                      "our": reply.get("amount") if reply.get("action") == "raise" else reply.get("action")})
        except Exception:
            pass
        return reply

    cls.act = act
    return fired


def summarize(res, fired):
    hands = {h["hand_id"]: (i, h) for i, h in enumerate(res["hands"])}
    out = []
    for f in fired:
        i, h = hands[f["hand_id"]]
        hero = f["bot"]
        acts = [e for e in h["events"] if e["type"] == "action"]
        k = f["n_prior"]
        if k < 0 or k >= len(acts) or acts[k]["bot_id"] != hero:
            out.append({"bad_align": True, "feats": f["feats"], "street": f["street"]})
            continue
        resp = []
        for e in acts[k + 1:]:
            if e["street"] != acts[k]["street"] or e["bot_id"] == hero:
                break
            resp.append([e["bot_id"], e["action"]])
        prev = res["hands"][i - 1]["final_stacks"].get(hero, 10000) if i else 10000
        out.append({"hand_num": h["hand_num"], "feats": f["feats"], "street": f["street"], "base": f["base"], "our": f["our"],
                    "pot": f["pot"], "resp": resp, "showdown": bool(h.get("showdown")),
                    "net": h["final_stacks"].get(hero, 0) - prev})
    return out
