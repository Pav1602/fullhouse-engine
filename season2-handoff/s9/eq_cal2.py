"""eq_cal=veto2: the eq_cal veto with the FACE value read by how often the opponent who bet makes bets and raises after the flop.
Bundled only with `eq_cal=veto2` (tools/bundle.py); s9/eq_cal.py and its table are unchanged. Notes: docs/season2/notes/eq-cal-v1.md.

The bettor is the last opponent to bet or raise on the current street before our decision. Their frequency = bets and raises / all
post-flop actions in the match's earlier hands, counted here from the tracker's view of each finished, unambiguous hand (each hand once).
With at least EQC2_MIN_N actions observed the FACE value comes from EQC2_FACE[band] (bands at EQC2_CUTS); otherwise, or with no
bettor, it is the pooled eq_cal FACE value, so veto2 starts as veto. Everything else (trigger, BET table, prices, bet trims) is veto.

On import this module re-binds the registered `eq_cal` feature in place (same priority) to a dispatcher: `veto2` runs here, every
other value runs the original eq_cal function unchanged; the flag check accepts `veto2` as well.

Debug counters: as eq_cal, plus eqc2.fb.<0|1|2|none> (face decisions that triggered), eqc2.bn (actions observed for the bettor),
eqc2.bf_milli (their frequency x 1000), eqc2.hands (hands counted), eqc2.diff (decisions where the banded value differs from the pooled one).
"""
from s9.features import _int, _REGISTRY as _EQC2_REGISTRY, _VALUE_CHECKS as _EQC2_VALUE_CHECKS
from s9.counters import fired as _eqc2_fired
from s9.eq_cal import eqc_decide, eqc_aggressive, eqc_value, _eqc_view, _check_eqc, EQC_NCELL, EQC_STREETS
from s9.eq_cal import _EQC_LIVE as _EQC2_LIVE, _EQC_LAST_EQ as _EQC2_LAST_EQ, _EQC_FACE as _EQC2_POOLED_FACE
try:
    from s9.eq_cal2_tables import EQC2_FACE as _EQC2_FACE, EQC2_CUTS as _EQC2_CUTS, EQC2_MIN_N as _EQC2_MIN_N
except ImportError:
    _EQC2_FACE, _EQC2_CUTS, _EQC2_MIN_N = None, (0.30, 0.50), 10

_EQC2_CNT = {}          # bot_id -> [post-flop actions, post-flop bets + raises] in counted hands
_EQC2_SEEN = set()      # hand numbers counted or given up
_EQC2_GIVE_UP = 8       # a hand still not clean this many hands after it is skipped (the live model's rule)


def eqc2_band(n, freq):
    if n is None or freq is None or n < _EQC2_MIN_N:
        return None
    return 0 if freq < _EQC2_CUTS[0] else (1 if freq < _EQC2_CUTS[1] else 2)


def eqc2_count_hand(actions, cnt):
    """Add one hand's post-flop actions (tracker action dicts) to cnt {bot: [actions, aggressive]}."""
    for a in actions:
        if a.get("street") in (None, "preflop"):
            continue
        b = a.get("bot_id")
        s = cnt.setdefault(b, [0, 0])
        s[0] += 1
        if a.get("action") != "fold" and eqc_aggressive(a.get("action"), a.get("put_in"), a.get("to_call")):
            s[1] += 1


def eqc2_bettor(actions, street, me):
    """Last opponent to bet or raise on `street` in this hand's actions so far, or None."""
    b = None
    for a in actions:
        if a.get("street") == street and a.get("bot_id") != me and a.get("action") != "fold" \
                and eqc_aggressive(a.get("action"), a.get("put_in"), a.get("to_call")):
            b = a.get("bot_id")
    return b


def _eqc2_ingest(L, current):
    """Count every finished, clean hand before `current` not yet counted. Cheap: only new hand numbers are looked at."""
    try:
        for h in L.tr.hand_numbers():
            if h in _EQC2_SEEN or current is None or h >= current:
                continue
            v = L.tr.get_hand(h)
            if v is not None and v.get("complete") and not v.get("ambiguous_actions") and isinstance(v.get("actions"), list):
                eqc2_count_hand(v["actions"], _EQC2_CNT)
                _EQC2_SEEN.add(h)
                _eqc2_fired("eqc2.hands")
            elif current - h > _EQC2_GIVE_UP:
                _EQC2_SEEN.add(h)
    except Exception:
        _eqc2_fired("eqc2.ingest_error")


def eqc2_face_table(band):
    """The FACE table (a sequence indexed by cell) for a band; the pooled one for None."""
    if band is None or _EQC2_FACE is None:
        return _EQC2_POOLED_FACE
    return _EQC2_FACE[band * EQC_NCELL:(band + 1) * EQC_NCELL]


def _eqc2_run(state, base):
    L = _EQC2_LIVE
    if L is None or not L._ok() or _EQC2_POOLED_FACE is None:
        return None
    v, hv = _eqc_view(L)
    if v is not None:
        _eqc2_ingest(L, v.get("hand_num"))
    if not isinstance(base, dict) or state.get("street") not in EQC_STREETS or base.get("action") not in ("call", "raise", "all_in"):
        return None
    if v is None:
        _eqc2_fired("eqc.view_bad")
        return None
    me = v.get("me")
    S0, inv0 = _int(hv["start_stacks"].get(me), -1), _int(hv["invested"].get(me), -1)
    if S0 <= 0 or inv0 < 0 or S0 - inv0 != _int(state.get("your_stack")):
        _eqc2_fired("eqc.view_bad")
        return None
    band, bn, bf = None, None, None
    if _int(state.get("amount_owed")) > 0:
        b = eqc2_bettor(v["actions"], state.get("street"), me)
        if b is not None:
            n, g = _EQC2_CNT.get(b, (0, 0))
            bn, bf = n, (g / float(n) if n else None)
            band = eqc2_band(bn, bf)
    new, info = eqc_decide(state, base, "veto", v["actions"], S0, inv0, face_tab=eqc2_face_table(band))
    if info is None:
        return None
    _eqc2_fired("eqc.trig")
    _eqc2_fired("eqc.trig." + info["kind"])
    _eqc2_fired("eqc.base." + str(info["base"]))
    eqv = _EQC2_LAST_EQ
    if eqv[0] == state.get("hand_id") and eqv[1] == state.get("street") and eqv[2] == len(state.get("action_log") or []) and eqv[3] is not None:
        _eqc2_fired("eqc.own_milli", int(round(1000 * float(eqv[3]))))
    else:
        _eqc2_fired("eqc.no_eq")
    if info.get("cal") is not None:
        _eqc2_fired("eqc.cal_milli", int(round(1000 * info["cal"])))
    if info.get("price") is not None:
        _eqc2_fired("eqc.price_milli", int(round(1000 * info["price"])))
    if info.get("cf") is not None:
        _eqc2_fired("eqc.cellf", info["cf"] + 1)
        _eqc2_fired("eqc2.fb." + ("none" if band is None else str(band)))
        if bn is not None:
            _eqc2_fired("eqc2.bn", bn)
        if bf is not None:
            _eqc2_fired("eqc2.bf_milli", int(round(1000 * bf)))
        if band is not None and eqc_value(eqc2_face_table(band), info["cf"]) != eqc_value(_EQC2_POOLED_FACE, info["cf"]):
            _eqc2_fired("eqc2.diff")
    if info.get("cb") is not None:
        _eqc2_fired("eqc.cellb", info["cb"] + 1)
    _eqc2_fired("eqc.final." + str(info["final"]))
    if new is not None:
        _eqc2_fired("eqc.changed")
        _eqc2_fired("eqc.changed." + info["kind"])
    return new


def _check_eqc2(value):
    if str(value) != "veto2":
        _check_eqc(value)


def _eqc2_install():
    for i, (name, fn) in enumerate(_EQC2_REGISTRY):
        if name == "eq_cal" and not getattr(fn, "_eqc2", False):
            orig = fn

            def _eq_cal_dispatch(state, ctx, base, param, _orig=orig):
                if str(param) == "veto2":
                    return _eqc2_run(state, base)
                return _orig(state, ctx, base, param)
            _eq_cal_dispatch._eqc2 = True
            _EQC2_REGISTRY[i] = ("eq_cal", _eq_cal_dispatch)
    _EQC2_VALUE_CHECKS["eq_cal"] = _check_eqc2


_eqc2_install()
