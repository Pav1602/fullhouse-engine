"""The two candidate rules, shared by the offline pre-screen (make_jobs.py rules) and, as the same arithmetic, by worker.py (checked after the runs).
(a) every stack-committing CALL (chips in this hand after the call > 25% of the hand-start stack) needs equity >= required_eq (pot price plus the margin implied by the future-value curve), else fold.
(b) every stack-committing postflop RAISE / BET / SHOVE needs the same, else check / call.  info = 'true' (equity vs the actual live cards) or 'bot' (the bot's own `eq` at the decision, when it logs one; no `eq` = no veto)."""
from lib import required_eq


def rule_eval(dec, which, info, tab, hno):
    kind = dec.get("kind")
    if "p_true" not in dec: return None
    if not ((which == "a" and kind == "call") or (which == "b" and kind == "raise" and dec["street"] != "preflop")): return None
    P = dec["P_eff"] if kind == "call" else dec["P_raise"]
    req = required_eq(tab, hno, dec["n_alive"], dec["stack"], dec["a"], P)
    if info == "true": pe = dec["p_true"]
    else:
        pe = None; xq = dec.get("xq") or {}
        for key in ("eq", "equity", "eq_est", "eq_final"):
            if key in xq: pe = xq[key]; break
    return {"req": req, "p": pe, "veto": pe is not None and pe < req}
