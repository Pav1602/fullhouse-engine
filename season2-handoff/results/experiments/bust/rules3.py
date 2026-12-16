"""Phase-2 addendum: rule (d) own bets, and (b2) = (b) restricted to raises over a bet (so (b2)+(d) partition (b)).  Extends rules2.
(d): post-flop bet / raise made when not facing a bet (owed == 0) that takes the hero's chips in the hand past a quarter of its hand-start stack.
Estimator E1c: the E1 binned table built only from bets that were called or raised, target = hero's true equity against the hands that continued. alt 'check' or 'cut' (size cut so the hand total stays at a quarter)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import required_eq, price
import est as E
import rules2
Q = 0.25


def in_scope(dec, which):
    k = dec.get("kind")
    if which in ("a", "b", "c"): return rules2.in_scope(dec, which)
    if k is None or dec["a"] <= 0 or dec["cum"] <= Q * dec["S0"] or dec["street"] == "preflop": return False
    if which == "b2": return k == "raise" and dec["owed"] > 0
    if which == "d": return k == "raise" and dec["owed"] == 0
    return False


def estimate(dec, est, e1arr, rates, e1carr=None, e5arr=None):
    if est == "E5":
        c = dec.get("e5")
        return float(e5arr[tuple(c)]) if (c and e5arr is not None) else None
    if est in ("E1c", "E3c"):
        c = E.e1_lookup(e1carr, dec["e1key"]) if (e1carr is not None and dec.get("e1key")) else None
        if est == "E1c": return c
        v = [x for x in (c, dec.get("e2")) if x is not None]
        return min(v) if v else None
    return rules2.estimate(dec, est, e1arr, rates)


def eval_rule(dec, which, est, fvtab, e1arr, rates, hno, e1carr=None, e5arr=None, margin=True):
    if not in_scope(dec, which): return None
    P = dec["P_eff"] if dec["kind"] == "call" else dec["P_raise"]
    req = required_eq(fvtab, hno, dec["n_alive"], dec["stack"], dec["a"], P) if margin else price(dec["a"], P)
    pe = estimate(dec, est, e1arr, rates, e1carr, e5arr)
    return {"req": req, "p": pe, "veto": pe is not None and pe < req}


def cautious_action(dec, which, alt="check"):
    if which == "d":
        if alt == "cut":
            a_cut = int(Q * dec["S0"]) - dec["inv"]
            to = dec["bts"] + a_cut
            if a_cut > 0 and to >= dec["mrt"] and a_cut < dec["stack"]: return {"action": "raise", "amount": to}
        return {"action": "check"}
    return rules2.cautious_action(dec, "b" if which == "b2" else which)
