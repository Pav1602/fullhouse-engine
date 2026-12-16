"""Rules (a) calls, (b) post-flop raises, (c) pre-flop commitments facing a raise, with an estimator each. Pure function of a recorded/live decision dict, shared by worker2.py and make_jobs2.py.
est: 'true' | 'bot' | 'E1' | 'E2' | 'E3' (min of E1, E2) | 'E4'.  Required equity = lib.required_eq (pot price plus the future-value margin)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import required_eq
import est as E

Q = 0.25


def in_scope(dec, which):
    k = dec.get("kind")
    if k is None or dec["a"] <= 0 or dec["cum"] <= Q * dec["S0"]: return False
    if which == "a": return dec["street"] != "preflop" and k == "call"
    if which == "b": return dec["street"] != "preflop" and k == "raise"
    if which == "c": return dec["street"] == "preflop" and dec["owed"] > 0 and (dec.get("pf") or {}).get("r", 0) >= 1
    return False


def bot_eq(dec):
    xq = dec.get("xq") or {}
    for key in ("eq", "equity", "eq_est", "eq_final"):
        if key in xq: return xq[key]
    return None


def estimate(dec, est, e1arr, rates):
    if est == "true": return dec.get("p_true")
    if est == "bot": return bot_eq(dec)
    e1 = E.e1_lookup(e1arr, dec["e1key"]) if (e1arr is not None and dec.get("e1key")) else None
    if est == "E1": return e1
    e2 = dec.get("e2")
    if est == "E2": return e2
    if est == "E3":
        v = [x for x in (e1, e2) if x is not None]
        return min(v) if v else None
    if est == "E4":
        if rates is None or dec.get("pf") is None or not dec.get("hole"): return None
        return E.e4_eq(dec["hole"], dec["pf"], rates)
    return None


def eval_rule(dec, which, est, fvtab, e1arr, rates, hno):
    if not in_scope(dec, which): return None
    P = dec["P_eff"] if dec["kind"] == "call" else dec["P_raise"]
    req = required_eq(fvtab, hno, dec["n_alive"], dec["stack"], dec["a"], P)
    pe = estimate(dec, est, e1arr, rates)
    return {"req": req, "p": pe, "veto": pe is not None and pe < req}


def cautious_action(dec, which):
    """fold when the action was a call; for a raise / bet / shove: check, or call when facing a bet -- except (c): call when calling stays under a quarter of the start stack, else fold."""
    if which == "c" and dec["kind"] == "raise":
        return {"action": "call"} if dec["inv"] + dec["owed"] <= Q * dec["S0"] else {"action": "fold"}
    if dec["kind"] == "call": return {"action": "fold"}
    return {"action": "call"} if dec["owed"] > 0 else {"action": "check"}
