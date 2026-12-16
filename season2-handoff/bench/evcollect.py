"""Per-decision evidence for the ev_reraise feature (s9/ev_engine.py).

Opt-in (BENCH_EV_COLLECT=1, read by bench/runner.py's worker); installed BEFORE bench.dbgcollect so this inner wrapper
still sees the `_dbg` key. One record per hero decision that was a LONE OPEN (counter `ev.lone`: preflop, exactly one
raiser, no call, hero not yet acted, hero facing a bet), whatever the base did and whether the feature fired: base action
(from the `ev.base.<action>` counter), whether the trigger was met (`ev.opp`), held by guard / rule, fired, whether the
opener had no observed answer (`prior`), the predicted fold probability, and facts read from the request (cell: hand group
and position; open size; pot; opener's starting stack and all-in flag; players; hero stack). summarize() adds what followed:
hero's net chips for the whole hand and, when the hero's action was a raise, the opener's answer.
Version 1 records (`ev.opp` only, fields fired/guard/rule/lt5/p_milli/be_milli) are no longer written.
"""
import threading


def install(match_module=None):
    if match_module is None:
        from sandbox import match as match_module
    try:
        from s9 import ev_engine as E
        from s9.keymap import preflop_geometry as geom
    except Exception:
        E = geom = None
    cls = match_module.BotProcess
    recs, lock, orig = [], threading.Lock(), cls.act

    def act(self, game_state):
        reply = orig(self, game_state)
        try:
            d = reply.get("_dbg") if isinstance(reply, dict) else None
            if self.bot_id == "hero" and game_state.get("street") == "river" and isinstance(reply, dict) and reply.get("action") in ("raise", "all_in"):      # river bet or raise by the hero (logging only), docs/season2/notes/river-size-pricing.md
                _stk, _b0, _owed, _pot = (game_state.get("your_stack") or 0), (game_state.get("your_bet_this_street") or 0), (game_state.get("amount_owed") or 0), (game_state.get("pot") or 0)
                _to = (_stk + _b0) if reply.get("action") == "all_in" else (reply.get("amount") or 0)
                with lock:
                    _k = sum(1 for x in recs if x.get("kind") == "river_bet" and x.get("hand_id") == game_state.get("hand_id"))
                    recs.append({"kind": "river_bet", "hand_id": game_state.get("hand_id"), "bot": self.bot_id, "river_idx": _k, "pot": _pot, "owed": _owed, "bet": _b0, "to": _to,
                                 "share": ((_to - _b0 - _owed) / float(_pot + _owed) if _pot + _owed else None), "stack_behind": _stk + _b0 - _to, "hero_stack": _stk,
                                 "players_in": sum(1 for p in game_state.get("players") or [] if not p.get("is_folded") and p.get("state") != "busted"),
                                 "cards": list(game_state.get("your_cards") or []), "board": list(game_state.get("community_cards") or []), "changed": bool(d and d.get("river_size.to_size") or d and d.get("river_size.to_shove")),
                                 "base_to": ("allin" if (d and d.get("river_size.to_shove")) else None)})
            if d and d.get("def3.trig"):                        # ev_def3: every trigger (our open re-raised once, base any), whatever the rule decided (kind "def3"); rung three's own row is still written below
                row = {"kind": "def3", "hand_id": game_state.get("hand_id"), "bot": self.bot_id, "base": next((k[len("def3.base."):] for k in d if k.startswith("def3.base.")), None),
                       "fired": bool(d.get("def3.fired")), "case": "A" if d.get("def3.caseA") else ("B2" if d.get("def3.caseB2") else ("B" if d.get("def3.caseB") else ("C" if d.get("def3.caseC") else None))),
                       "hero_acts": sum(1 for a in (game_state.get("action_log") or []) if a.get("seat") == game_state.get("seat_to_act") and a.get("action") not in ("small_blind", "big_blind")),
                       "our": (reply.get("amount") if reply.get("action") == "raise" else reply.get("action")),
                       "pot": game_state.get("pot"), "owed": game_state.get("amount_owed"), "bet": game_state.get("your_bet_this_street"),
                       "hero_stack": game_state.get("your_stack"), "cards": list(game_state.get("your_cards") or []),
                       "dx": {k: v for k, v in d.items() if k.startswith("def3.")}}
                try:
                    from s9.keymap import rr4_geometry as g3
                    gg = g3(game_state)
                    if gg:
                        row["x"] = gg["x"].get("bot_id")
                    else:
                        from s9.ev_def3 import _d3c_geometry as gc3
                        yy = gc3(game_state)
                        if yy:
                            row["x"] = yy.get("bot_id")
                except Exception:
                    pass
                with lock:
                    recs.append(row)
            if d and d.get("evs.first_in"):                      # ev_steal: a first-in decision (kind "steal"), whatever the base did
                base = next((k[len("evs.base."):] for k in d if k.startswith("evs.base.")), None)
                row = {"kind": "steal", "hand_id": game_state.get("hand_id"), "bot": self.bot_id, "base": base,
                       "opp": bool(d.get("evs.opp")), "fired": bool(d.get("evs.fired")), "guard": bool(d.get("evs.held_guard")),
                       "short": bool(d.get("evs.held_short")), "no_model": bool(d.get("evs.no_model")), "rule": bool(d.get("evs.held_rule")),
                       "q_milli": d.get("evs.q_milli"), "prior": bool(d.get("evs.fired.prior")), "n_obs": d.get("evs.fired.n_obs"),
                       "owed": game_state.get("amount_owed"), "hero_stack": game_state.get("your_stack"),
                       "our": (reply.get("amount") if reply.get("action") == "raise" else reply.get("action")),
                       "dx": {k: v for k, v in d.items() if k.startswith(("evs.dx.", "evs.rec.", "evs.v2."))}}
                try:
                    from s9.keymap import steal_geometry as sgeom
                    sg = sgeom(game_state)
                    row["rank"] = sg["rank"] if sg else None
                    row["behind"] = [p.get("bot_id") for p in sg["behind"]] if sg else []
                    row["group"] = E._ev_hand_group(game_state.get("your_cards") or []) if E is not None else None
                except Exception:
                    pass
                with lock:
                    recs.append(row)
            elif d and d.get("sq.trig"):                       # ev_squeeze (rung four): every trigger (one raise, at least one call), whatever the base did
                base = next((k[len("sq.base."):] for k in d if k.startswith("sq.base.")), None)
                row = {"kind": "sq", "hand_id": game_state.get("hand_id"), "bot": self.bot_id, "base": base, "fired": bool(d.get("sq.fired")),
                       "our": (reply.get("amount") if reply.get("action") == "raise" else reply.get("action")),
                       "pot": game_state.get("pot"), "owed": game_state.get("amount_owed"), "bet": game_state.get("your_bet_this_street"),
                       "cur_bet": game_state.get("current_bet"), "min_raise_to": game_state.get("min_raise_to"), "hero_stack": game_state.get("your_stack"),
                       "n_players": sum(1 for p in game_state.get("players") or [] if p.get("state") != "busted"),
                       "dx": {k: v for k, v in d.items() if k.startswith("sq.")}}
                try:
                    from s9.keymap import sq_geometry as gsq
                    gg = gsq(game_state)
                    if gg:
                        row["opener"] = gg["opener"].get("bot_id")
                        row["live"] = [p.get("bot_id") for p in gg["live"]]
                        row["open_to"] = gg["open_to"]
                    row["group"] = E._ev_hand_group(game_state.get("your_cards") or []) if E is not None else None
                except Exception:
                    pass
                with lock:
                    recs.append(row)
            elif d and (d.get("ev4sq.trig") or d.get("hold.trig")):   # ev_rr4_sq (kind "rr4sq") and ev_hold (kind "hold"): every trigger, whatever the base did
                is_sq = bool(d.get("ev4sq.trig"))
                pre_ = "ev4sq." if is_sq else "hold."
                base = next((k[len(pre_ + "base."):] for k in d if k.startswith(pre_ + "base.")), None)
                row = {"kind": "rr4sq" if is_sq else "hold", "hand_id": game_state.get("hand_id"), "bot": self.bot_id, "base": base, "fired": bool(d.get(pre_ + "fired")),
                       "our": (reply.get("amount") if reply.get("action") == "raise" else reply.get("action")),
                       "pot": game_state.get("pot"), "owed": game_state.get("amount_owed"), "bet": game_state.get("your_bet_this_street"),
                       "hero_stack": game_state.get("your_stack"), "cards": list(game_state.get("your_cards") or []), "dx": {k: v for k, v in d.items() if k.startswith(pre_)}}
                try:
                    if is_sq:
                        from s9.keymap import rr4sq_geometry as gq
                        gg = gq(game_state)
                        if gg:
                            row["x"] = gg["x"].get("bot_id")
                            row["callers"] = [p.get("bot_id") for p in gg["callers"]]
                    else:
                        from s9.keymap import hold_geometry as gh
                        gg = gh(game_state)
                        if gg:
                            row["x"] = gg["y"].get("bot_id")
                    row["group"] = E._ev_hand_group(game_state.get("your_cards") or []) if E is not None else None
                except Exception:
                    pass
                with lock:
                    recs.append(row)
            elif d and d.get("ev4.trig"):                      # ev_rr4 (rung three): every trigger (hero opened, one opponent re-raised), whatever the base did
                base = next((k[len("ev4.base."):] for k in d if k.startswith("ev4.base.")), None)
                row = {"kind": "rr4", "hand_id": game_state.get("hand_id"), "bot": self.bot_id, "base": base, "fired": bool(d.get("ev4.fired")),
                       "our": (reply.get("amount") if reply.get("action") == "raise" else reply.get("action")),
                       "pot": game_state.get("pot"), "owed": game_state.get("amount_owed"), "bet": game_state.get("your_bet_this_street"),
                       "cur_bet": game_state.get("current_bet"), "min_raise_to": game_state.get("min_raise_to"), "hero_stack": game_state.get("your_stack"),
                       "n_players": sum(1 for p in game_state.get("players") or [] if p.get("state") != "busted"),
                       "dx": {k: v for k, v in d.items() if k.startswith("ev4.")}}
                try:
                    from s9.keymap import rr4_geometry as g4
                    gg = g4(game_state)
                    if gg:
                        row["x"] = gg["x"].get("bot_id")
                        row["x_start"] = (gg["x"].get("stack") or 0) + (gg["x"].get("bet_this_street") or 0)
                        row["x_to"] = gg["x_to"]
                        row["open_to"] = gg["open_to"]
                    row["group"] = E._ev_hand_group(game_state.get("your_cards") or []) if E is not None else None
                    row["pos"] = E._ev_position(game_state) if E is not None else None
                except Exception:
                    pass
                with lock:
                    recs.append(row)
            elif d and d.get("ev.lone"):
                base = next((k[len("ev.base."):] for k in d if k.startswith("ev.base.")), None)
                row = {"hand_id": game_state.get("hand_id"), "bot": self.bot_id, "base": base,
                       "opp": bool(d.get("ev.opp")), "fired": bool(d.get("ev.fired")), "guard": bool(d.get("ev.held_guard")),
                       "rule": bool(d.get("ev.held_rule")),
                       "prior": bool(d.get("ev.opp.prior") or d.get("ev.fired.prior") or d.get("ev.held_rule.prior")),
                       "p_milli": d.get("ev.p_milli"),
                       "open_to": game_state.get("current_bet"), "min_raise_to": game_state.get("min_raise_to"),
                       "pot": game_state.get("pot"), "owed": game_state.get("amount_owed"), "hero_stack": game_state.get("your_stack"),
                       "n_players": sum(1 for p in game_state.get("players") or [] if p.get("state") != "busted"),
                       "our": (reply.get("amount") if reply.get("action") == "raise" else reply.get("action"))}
                if E is not None:
                    try:
                        row["pos"] = E._ev_position(game_state)
                        row["group"] = E._ev_hand_group(game_state.get("your_cards") or [])
                        g = geom(game_state)
                        if g:
                            o = g["opener"]
                            row["opener"] = o.get("bot_id")
                            row["opener_start"] = (o.get("stack") or 0) + (o.get("bet_this_street") or 0)
                            row["opener_allin"] = bool(o.get("is_all_in"))
                    except Exception:
                        pass
                with lock:
                    recs.append(row)
        except Exception:
            pass
        return reply

    cls.act = act
    return recs


def _river_row(row, h, hero):
    """What followed hero's river bet or raise: the first answer of each opponent still in (until hero acts again), whether it was called or raised, and, at a showdown with every hand shown,
    hero's result against the revealed hands (1, 0.5, 0: on the river that is the true equity) and hero's made-hand class."""
    ev = [e for e in h["events"] if e["type"] == "action" and e["street"] == "river"]
    ks = [j for j, e in enumerate(ev) if e["bot_id"] == hero]
    i = row.get("river_idx", 0)
    first = {}
    if len(ks) > i:
        for e in ev[ks[i] + 1:]:
            if e["bot_id"] == hero:
                break
            first.setdefault(e["bot_id"], e["action"])
    row["resp"] = [[b, a] for b, a in first.items()]
    row["called"] = any(a == "call" for a in first.values())
    row["raised"] = any(a in ("raise", "all_in") for a in first.values())
    row["all_fold"] = bool(first) and all(a == "fold" for a in first.values())
    try:
        import eval7
        hc, bd = [eval7.Card(c) for c in row["cards"]], [eval7.Card(c) for c in row["board"]]
        mine = eval7.evaluate(hc + bd)
        row["hand_class"] = eval7.handtype(mine)
        sd = [e for e in h["events"] if e["type"] == "showdown"]
        if sd:
            rev = sd[0].get("revealed") or {}
            others = [v for b, v in rev.items() if b != hero and first.get(b) in ("call", "raise", "all_in")]
            if others and len(sd[0].get("community_cards") or []) == 5:
                vs = [eval7.evaluate([eval7.Card(c) for c in v] + [eval7.Card(c) for c in sd[0]["community_cards"]]) for v in others]
                row["eq_called"] = 0.0 if any(v > mine for v in vs) else (0.5 if any(v == mine for v in vs) else 1.0)
    except Exception:
        pass
    return row


def _summarize_decisions(res, recs):
    hands = {h["hand_id"]: (i, h) for i, h in enumerate(res["hands"])}
    out = []
    for f in recs:
        i, h = hands[f["hand_id"]]
        hero = f["bot"]
        row = dict(f)
        row["hand_num"] = h["hand_num"]
        prev = res["hands"][i - 1]["final_stacks"].get(hero, 10000) if i else 10000
        row["net"] = h["final_stacks"].get(hero, 0) - prev
        row["saw_flop"] = any(e["type"] == "street_start" and e["street"] == "flop" for e in h["events"])
        if f.get("kind") == "river_bet":
            out.append(_river_row(row, h, hero))
            continue
        if f.get("kind") in ("rr4sq", "hold", "def3"):
            sd = [e for e in h["events"] if e["type"] == "showdown"]
            if sd and f.get("x") in (sd[0].get("revealed") or {}):
                row["x_cards"] = sd[0]["revealed"][f["x"]]
                row["board"] = sd[0].get("community_cards")
            if f["our"] not in ("fold", "call", "check"):      # the hero re-raised back / shoved: first answer of each player still in (until the hero acts again)
                pre = [e for e in h["events"] if e["type"] == "action" and e["street"] == "preflop"]
                ks = [j for j, e in enumerate(pre) if e["bot_id"] == hero]
                ia = f.get("hero_acts", 1)
                if len(ks) > ia:
                    first = {}
                    for e in pre[ks[ia] + 1:]:
                        if e["bot_id"] == hero:
                            break
                        first.setdefault(e["bot_id"], e["action"])
                    row["x_resp"] = first.get(f.get("x"))
                    row["resp"] = [[b, first.get(b)] for b in ([f.get("x")] + list(f.get("callers") or []))]
                    row["all_fold"] = all(a == "fold" for _, a in row["resp"])
            out.append(row)
            continue
        if f.get("kind") == "sq":
            if f["our"] not in ("fold", "call", "check"):      # the hero squeezed: first action of each player still in the hand (until the hero acts again)
                pre = [e for e in h["events"] if e["type"] == "action" and e["street"] == "preflop"]
                ks = [j for j, e in enumerate(pre) if e["bot_id"] == hero]
                if ks:
                    first = {}
                    # the squeeze is the hero's first (only) preflop action of this hand: the answers are the actions after it, until the hero acts again
                    for e in pre[ks[0] + 1:]:
                        if e["bot_id"] == hero:
                            break
                        first.setdefault(e["bot_id"], e["action"])
                    row["resp"] = [[b, first.get(b)] for b in f.get("live", [])]
                    row["all_fold"] = bool(row["resp"]) and all(a == "fold" for _, a in row["resp"])
            out.append(row)
            continue
        if f.get("kind") == "rr4":
            if f["our"] not in ("fold", "call", "check"):      # the hero re-raised back: X's first answer, and whether the hero acted again
                pre = [e for e in h["events"] if e["type"] == "action" and e["street"] == "preflop"]
                ks = [j for j, e in enumerate(pre) if e["bot_id"] == hero]
                if len(ks) >= 2:
                    after = pre[ks[1] + 1:]
                    row["x_resp"] = next((e["action"] for e in after if e["bot_id"] == f.get("x")), None)
                    row["others_after"] = [[e["bot_id"], e["action"]] for e in after if e["bot_id"] != f.get("x")][:4]
            out.append(row)
            continue
        if f.get("kind") == "steal":
            if f["our"] not in ("fold", "call", "check"):      # the hero raised: first action of each player behind (until the hero acts again)
                pre = [e for e in h["events"] if e["type"] == "action" and e["street"] == "preflop"]
                k = next((j for j, e in enumerate(pre) if e["bot_id"] == hero), None)
                if k is not None:
                    first = {}
                    for e in pre[k + 1:]:
                        if e["bot_id"] == hero:
                            break
                        first.setdefault(e["bot_id"], e["action"])
                    row["resp"] = [[b, first.get(b)] for b in f.get("behind", [])]
                    row["all_fold"] = bool(row["resp"]) and all(a == "fold" for _, a in row["resp"])
            out.append(row)
            continue
        if f["our"] not in ("fold", "call", "check"):          # the hero raised or went all-in: the opener's answer
            pre = [e for e in h["events"] if e["type"] == "action" and e["street"] == "preflop"]
            k = next((j for j, e in enumerate(pre) if e["bot_id"] == hero), None)
            if k is not None:
                opener = next((e["bot_id"] for e in pre[:k] if e["action"] in ("raise", "all_in")), None)
                after, resp = pre[k + 1:], []
                for e in after:
                    if e["bot_id"] == hero:
                        break
                    resp.append([e["bot_id"], e["action"]])
                row["opener_resp"] = next((a for b, a in resp if b == opener), None)
                row["hero_acted_again"] = any(e["bot_id"] == hero for e in after)
        out.append(row)
    return out


def summarize(res, recs):
    """Decision rows as before; with BENCH_HAND_ROWS=1 also one row per hand dealt to the bot "hero": kind "hand", hand_id, hand_num, the hero's net chips, and the preflop action sequence
    [[bot_id, action, amount], ...] (blinds excluded). Used by results/experiments/ev3/analyze_holes.py."""
    import os
    out = _summarize_decisions(res, recs)
    if os.environ.get("BENCH_HAND_ROWS"):
        for i, h in enumerate(res["hands"]):
            if "hero" not in h["final_stacks"]:
                continue
            prev = res["hands"][i - 1]["final_stacks"].get("hero", 10000) if i else 10000
            pf = [[e["bot_id"], e["action"], e.get("amount")] for e in h["events"] if e["type"] == "action" and e["street"] == "preflop"]
            out.append({"kind": "hand", "bot": "hero", "hand_id": h.get("hand_id"), "hand_num": h["hand_num"], "net": h["final_stacks"].get("hero", 0) - prev, "pf": pf})
    return out
