"""Builds the instrumented source bot_src.py from bots/skantbot9/bot.py (release bundle of s9/legacy_base.py).
Only adds logging + an optional variant switch; no decision logic is changed in variant 'base'."""
import re, sys
from pathlib import Path
here = Path(__file__).resolve().parent
src = (here / "frozen/base_orig.py").read_text()

def rep(old, new, count=1):
    global src
    assert src.count(old) == count, (old, src.count(old))
    src = src.replace(old, new)

# 1. logger
rep('''def _log_decision(state, branch_fired, local_vars):
    # skantbot8 appended JSON lines to CONFIG.log_path here. The real sandbox has no
    # writable disk, so s9 keeps the call sites and drops the write.
    return None
''', '''_FF_INFO = {}
_FF_CFG = None
_FF_FILE = None

def _ff_cfg():
    global _FF_CFG, _FF_FILE
    if _FF_CFG is None:
        import json as _j
        d = __file__.rsplit("/", 1)[0]
        try:
            _FF_CFG = _j.load(open(d + "/config.json"))
        except Exception:
            _FF_CFG = {"variant": "base", "log_dir": None}
        if _FF_CFG.get("log_dir"):
            import os as _o
            _FF_FILE = _FF_CFG["log_dir"] + "/" + str(_o.getpid()) + ".jsonl"
    return _FF_CFG

def _ff_round_range(r):
    return {k: round(v, 4) for k, v in (r or {}).items() if v and v > 0}

def _log_decision(state, branch_fired, lv):
    cfg = _ff_cfg()
    if _FF_FILE is None:
        return None
    if state.get("street") == "preflop" or not state.get("amount_owed", 0) > 0:
        return None
    try:
        me = state["seat_to_act"]
        rec = {
            "hand_id": state.get("hand_id"), "street": state["street"], "seat": me,
            "hole": state["your_cards"], "board": state["community_cards"],
            "pot": state["pot"], "owed": state["amount_owed"], "stack": state["your_stack"],
            "current_bet": state.get("current_bet"), "my_bet": state.get("your_bet_this_street"),
            "position": _FF_INFO.get("ctx_position"), "n_opp": _FF_INFO.get("ctx_n_opp"),
            "players": [[p.get("seat"), p.get("bot_id"), bool(p.get("is_folded")), bool(p.get("is_all_in"))] for p in state["players"]],
            "log": [[e.get("seat"), e.get("action"), e.get("amount")] for e in state.get("action_log", [])],
            "branch": branch_fired, "decision": lv.get("_action_to_return", {}).get("action"),
            "agg_seat": _FF_INFO.get("ctx_agg_seat"), "was_pf_aggressor": _FF_INFO.get("ctx_pfa"),
            "eq": _FF_INFO.get("ctx_eq"), "n_sims": _FF_INFO.get("ctx_n_sims"),
            "eq_source": "range" if _FF_INFO.get("ctx_v_range") is not None else "random",
            "pot_odds": lv.get("pot_odds"), "risk_pct": lv.get("risk_pct"),
            "variance_term": lv.get("variance_term"), "cold_caution": lv.get("cold_caution_call"),
            "required_eq": lv.get("required_eq"), "spr": lv.get("spr"),
            "commitment_factor": lv.get("commitment_factor"), "call_thresh": lv.get("call_thresh"),
            "callable_pot": lv.get("callable_pot"), "effective_owed": lv.get("effective_owed"),
            "river_required_eq": lv.get("required_eq") if state["street"] == "river" else None,
            "river_mdf": lv.get("mdf"),
            "info": {k: v for k, v in _FF_INFO.items() if not k.startswith("ctx_") and k != "base_range"},
            "base_range": _ff_round_range(_FF_INFO.get("base_range")),
            "v_range": _ff_round_range(_FF_INFO.get("ctx_v_range")),
            "variant": cfg.get("variant"),
        }
        with open(_FF_FILE, "a") as f:
            f.write(json.dumps(rec) + "\\n")
    except Exception as ex:
        try:
            with open(_FF_FILE, "a") as f:
                f.write(json.dumps({"error": repr(ex)}) + "\\n")
        except Exception:
            pass
    return None
''')

# 2. range internals
rep('''    pf_log = _preflop_action_log(state)
    pf_raises_pre = [e for e in pf_log if e.get("action") in ("raise", "all_in")]
    me = state.get("seat_to_act")
    if len(pf_raises_pre) == 2 and pf_raises_pre[-1].get("seat") == me:
        return _expand_to_freq_dict(''', '''    pf_log = _preflop_action_log(state)
    pf_raises_pre = [e for e in pf_log if e.get("action") in ("raise", "all_in")]
    me = state.get("seat_to_act")
    _FF_INFO.update({"agg_pos": agg_pos, "n_pf_aggressors": aggressors})
    if len(pf_raises_pre) == 2 and pf_raises_pre[-1].get("seat") == me:
        _FF_INFO["base_src"] = "called_our_3bet"
        _FF_INFO["strength"] = None
        _FF_INFO["base_range"] = _expand_to_freq_dict("99-22,AQs-A8s,KQs-KTs,QJs-Q9s,JTs-J9s,T9s-T8s,98s,87s,76s,AJo,KQo")
        return _expand_to_freq_dict(''')
rep("        base_range = THREEBET_CALL_FREQS[(agg_pos, opener_pos)]\n", "        base_range = THREEBET_CALL_FREQS[(agg_pos, opener_pos)]; _FF_INFO['base_src'] = 'bb_sb_defend'\n")
rep("        base_range = LIMP_FREQS[agg_pos]\n", "        base_range = LIMP_FREQS[agg_pos]; _FF_INFO['base_src'] = 'limp'\n")
rep("        base_range = THREEBET_FREQS[(agg_pos, opener_pos)]\n", "        base_range = THREEBET_FREQS[(agg_pos, opener_pos)]; _FF_INFO['base_src'] = '3bettor'\n")
rep("        base_range = RFI_FREQS[agg_pos]\n", "        base_range = RFI_FREQS[agg_pos]; _FF_INFO['base_src'] = 'rfi'\n")
rep('''        base_range = _expand_to_freq_dict("QQ+,AKs,AKo,A5s")\n''', '''        base_range = _expand_to_freq_dict("QQ+,AKs,AKo,A5s"); _FF_INFO['base_src'] = '3bet_generic'\n''')
rep('''        base_range = RFI_FREQS.get(agg_pos, RFI_FREQS["LJ"])\n        \n''', '''        base_range = RFI_FREQS.get(agg_pos, RFI_FREQS["LJ"]); _FF_INFO['base_src'] = 'rfi_fallback'\n        \n''')
rep('''    pf_raises = count_postflop_raises(state, agg_seat)
    if pf_raises == 0:
        return base_range
''', '''    pf_raises = count_postflop_raises(state, agg_seat)
    _FF_INFO["base_range"] = base_range
    _FF_INFO["pf_raises"] = pf_raises
    if pf_raises > 0 and len(state.get("community_cards", [])) == 3 and _ff_cfg().get("variant") == "nonarrow":
        _FF_INFO["strength"] = "off(variant)"
        return base_range          # variant: flop range narrowing switched off, equity vs the un-narrowed base range
    if pf_raises == 0:
        _FF_INFO["strength"] = "none"
        return base_range
''')
rep('''    narrowed = _narrow_range(base_range, strength, board=board)
''', '''    narrowed = _narrow_range(base_range, strength, board=board)
    _FF_INFO["strength"] = strength
    _FF_INFO["texture"] = board_texture(board) if board else None
''')

# 3. variant: call instead of the final fold on the flop
rep('''    _action_to_return = {"action": "fold"}
    branch_fired = 'decide_postflop_1930'
''', '''    _action_to_return = {"action": "fold"}
    if street == "flop" and _ff_cfg().get("variant") == "callflop":
        _action_to_return = {"action": "call"}
    branch_fired = 'decide_postflop_1930'
''')
# 4. stash decide_postflop context so the river path (decide_river) can log it too
rep('''    # Equity
    agg_seat = find_aggressor_seat(state)
    if agg_seat is not None and len(log) > 4:
        v_range = aggressor_likely_range(state, agg_seat)
        eq = equity_vs_range(hole, board, v_range, n_sims=n_sims, rng=rng)
    else:
        eq = equity_vs_random(hole, board, n_sims=n_sims, n_opp=min(n_opp, 3), rng=rng)
''', '''    # Equity
    _FF_INFO.clear()
    agg_seat = find_aggressor_seat(state)
    v_range = None
    if agg_seat is not None and len(log) > 4:
        v_range = aggressor_likely_range(state, agg_seat)
        eq = equity_vs_range(hole, board, v_range, n_sims=n_sims, rng=rng)
    else:
        eq = equity_vs_random(hole, board, n_sims=n_sims, n_opp=min(n_opp, 3), rng=rng)
    _FF_INFO.update({"ctx_agg_seat": agg_seat, "ctx_pfa": was_pf_aggressor, "ctx_n_opp": n_opp, "ctx_position": position,
                     "ctx_n_sims": n_sims, "ctx_eq": eq, "ctx_v_range": v_range})
''')
(here / "bot_src.py").write_text(src)
print("ok", len(src.splitlines()))
