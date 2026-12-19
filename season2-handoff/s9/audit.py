"""audit=coin:<p> | audit=mod:<module>:<p>: the within-match coin-flip audit of every module (idea E57; note docs/season2/notes/coin-audit.md). A MEASUREMENT, debug builds only.

Wherever a module would change the decision (its reply differs from the reply it was handed), a coin seeded from (hand number, module name, the bot's hidden seed s9/rng.hidden_acc)
says withhold (probability p) or apply. A withheld module is skipped and the rest of the chain runs as normal. Coins are independent across modules (module name is in the seed) and
constant within a hand (a module's coin does not change between its decisions of one hand). `mod:<module>:1` withholds only that module (correctness tests); `coin:0` applies all.

Modules (AUDIT_MODULES in s9/features.py): ev_steal, ev_reraise, ev_hold, ev_rr4_sq (whole features, gated in features.apply_features); ev_def3 (its own rules) and ev_rr4 (rung three, called
inside ev_def3; standalone only when ev_def3 is off) gated in s9/ev_def3.py; eq_cal (calls and raises that the calibrated equity vetoes) and trim (the own-bet trims: a bet cut or turned into a
check, nothing owed; the E49 module) gated in s9/eq_cal.py; ev_lvkeys (ev_reraise reading the opener's level key; the module is a switch, so ev_reraise is run a second time with the pooled key and
the coin picks between the two replies when they differ; `lv_pair`).

Debug record, counters of the reply, per module and spot (`aud.s.<module>.`): applied | withheld (1), street (1 preflop .. 4 river), mod_act.<a> / mod_amt (the module's reply), alt_act.<a> / alt_amt (the reply it was
handed), tgt.<seat> (seats the play is aimed at: steal = opponents still to act, trim = opponents in the pot, others = the last raiser or bettor faced), pot, owed, stack, also (ev_def3 / ev_rr4: the other part
of ev_def3 also had a reply). The final reply of the decision is the arm's decision (the harness reads it).
"""
from s9.features import _AUDIT_PENDING as _AUD_PEND, AUDIT_L2_MODULES as _AUD_L2, FLAGS as _AUD_FLAGS, AUDIT_FLAG as _AUD_FLAG, AUDIT_MODULES as _AUD_MODULES, audit_parse as _aud_parse, legal_guard as _aud_legal, _AUDIT_HOOK as _AUD_HOOK, _AUDIT_LVOFF as _AUD_LVOFF
from s9.counters import fired as _aud_fired
from s9.rng import _mix64 as _aud_mix, _fnv64 as _aud_fnv, hidden_acc as _aud_hidden

_AUD_STREETS = ("preflop", "flop", "turn", "river")
_AUD_BLINDS = ("small_blind", "big_blind")


def _aud_prob(module):
    mod, p = _aud_parse(_AUD_FLAGS.get(_AUD_FLAG, "coin:0"))
    if mod == "L2":                      # layer 2: p is the probability of APPLYING the module; the layer-1 modules are never withheld
        return (1.0 - p) if module in _AUD_L2 else 0.0
    if module in _AUD_L2:                # coin:<p> is the layer-1 coin only
        return p if mod == module else 0.0
    return p if (mod is None or mod == module) else 0.0


def _aud_hand_num(state):
    hid = str(state.get("hand_id"))
    i = hid.rfind("_h")
    try:
        return int(hid[i + 2:]) if i >= 0 else _aud_fnv(hid) & 0xFFFF
    except ValueError:
        return _aud_fnv(hid) & 0xFFFF


def _aud_withheld(state, module):
    p = _aud_prob(module)
    if p <= 0.0:
        return False
    m = _aud_mix(_aud_hidden() ^ _aud_mix(_aud_fnv(module)) ^ _aud_mix(_aud_hand_num(state) + 1))
    return (m >> 11) / float(1 << 53) < p


def _aud_targets(state, module):
    me = state.get("seat_to_act")
    live = [p.get("seat") for p in (state.get("players") or []) if p.get("seat") != me and not p.get("is_folded") and p.get("state") not in ("busted", "folded")]
    log = state.get("action_log") or []
    if module == "trim":
        return live
    if module == "ev_steal":
        acted = {a.get("seat") for a in log if a.get("action") not in _AUD_BLINDS}
        return [s for s in live if s not in acted]
    for a in reversed(log):
        if a.get("action") in ("raise", "all_in") and a.get("seat") != me:
            return [a.get("seat")]
    return []


def _aud_act(r):
    return (r.get("action"), r.get("amount") if r.get("amount") is not None else -1) if isinstance(r, dict) else (None, -1)


def gate(state, module, base, ov, also=False, extra=None):
    """True = apply the module's reply `ov`, False = withheld. Logs the spot. Callers only pass replies that differ from `base`."""
    if module not in _AUD_MODULES:
        return True
    w = _aud_withheld(state, module)
    pre = "aud.s.%s." % module
    _aud_fired(pre + ("withheld" if w else "applied"))
    st = state.get("street")
    _aud_fired(pre + "street", (_AUD_STREETS.index(st) + 1) if st in _AUD_STREETS else 0)
    ma, mamt = _aud_act(ov)
    aa, aamt = _aud_act(base)
    _aud_fired(pre + "mod_act." + str(ma)); _aud_fired(pre + "mod_amt", mamt if mamt is not None else -1)
    _aud_fired(pre + "alt_act." + str(aa)); _aud_fired(pre + "alt_amt", aamt if aamt is not None else -1)
    for s in _aud_targets(state, module):
        _aud_fired(pre + "tgt.%d" % s)
    _aud_fired(pre + "pot", int(state.get("pot") or 0)); _aud_fired(pre + "owed", int(state.get("amount_owed") or 0)); _aud_fired(pre + "stack", int(state.get("your_stack") or 0))
    if also:
        _aud_fired(pre + "also")
    if module == "e61" and extra is None:
        extra, _AUD_PEND[0] = _AUD_PEND[0], None
    for k, v in (extra or {}).items():       # module-specific facts (layer 2): a string value is a category (counter name k.v), a number is a value
        _aud_fired(pre + k + "." + v) if isinstance(v, str) else _aud_fired(pre + k, int(v))
    return not w


def lv_pair(state, ctx, base, param, fn):
    """ev_reraise with the ev_lvkeys coin: run it with the level key and (when the flag is on) with the pooled key; where the two replies differ the coin picks one."""
    ov1 = fn(state, ctx, base, param)
    if str(_AUD_FLAGS.get("ev_lvkeys")) != "on":
        return ov1
    _AUD_LVOFF[0] = True
    try:
        ov0 = fn(state, ctx, base, param)
    finally:
        _AUD_LVOFF[0] = False
    e1 = ov1 if (ov1 is not None and _aud_legal(state, ov1)) else base
    e0 = ov0 if (ov0 is not None and _aud_legal(state, ov0)) else base
    if e1 == e0:
        return ov1
    return ov1 if gate(state, "ev_lvkeys", e0, e1) else ov0


class _AudHook:
    gate = staticmethod(gate)
    lv_pair = staticmethod(lv_pair)


if _AUD_FLAG in _AUD_FLAGS:          # registered only when the build carries the flag
    _AUD_HOOK[0] = _AudHook()
