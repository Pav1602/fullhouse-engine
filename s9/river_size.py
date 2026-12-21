"""river_size=pub: one public size for every river bet or raise hero makes (flag `river_size`, value `pub`, default off).

The base decides WHETHER to bet or raise on the river and how big; this rung changes only the amount, from public facts only (pot, stacks), never from the hand:
  all in when hero's remaining stack is at most RS_SHOVE_STACK_POT times the pot, otherwise RS_SIZE of the pot (a bet: that share of the pot; a raise facing a bet: that share of the pot after calling),
  clamped to the legal amounts (min_raise_to up to stack + bet this street; a size that reaches the stack is the all-in).
Why: our sizes tell our hand (half-pot bets are mostly bluffs or thin, 0.6 pot and up are nearly all strong), and last season's players fold 0.40 to half pot and 0.60 to 0.9 to 1.3 pot.
Numbers and sources: docs/season2/notes/river-size-pricing.md, tables (a) and (b). Both constants are untuned; the rule is a hypothesis awaiting the bench bars R2 to R4 (same note).
Runs after the other rungs' own checks only when no earlier rung overrode the reply (apply_features returns the first override), so with ev_stab on, its river bet keeps its own size."""
from s9.features import feature, _int, _VALUE_CHECKS as _RS_VALUE_CHECKS
from s9.counters import fired as _rs_fired

RS_SHOVE_STACK_POT = 1.5     # all in when hero's stack is at most this many pots (table (a): the tell is size)
RS_SIZE = 0.9                # otherwise this share of the pot (table (b): river fold rate .60 at 0.9 to 1.3 pot against .40 at half pot)


def _check_rs(value):
    if str(value) not in ("pub", "off"):
        raise ValueError("river_size must be pub or off, got %r" % value)


_RS_VALUE_CHECKS["river_size"] = _check_rs


def rs_amount(state):
    """The public river size as a raise-to amount (int) for this request, or None when no bet or raise is possible."""
    pot, owed = _int(state.get("pot")), _int(state.get("amount_owed"))
    stack, bet0, min_to = _int(state.get("your_stack")), _int(state.get("your_bet_this_street")), _int(state.get("min_raise_to"))
    top = stack + bet0
    if stack <= owed:
        return None
    if stack <= RS_SHOVE_STACK_POT * pot:
        return top
    to = bet0 + owed + int(round(RS_SIZE * (pot + owed)))
    return max(min(to, top), min(min_to, top))


@feature("river_size")
def _river_size(state, ctx, base, param):
    if str(param) != "pub" or state.get("street") != "river" or not isinstance(base, dict) or base.get("action") not in ("raise", "all_in"):
        return None
    _rs_fired("river_size.seen")
    amt = rs_amount(state)
    if amt is None:
        return None
    top = _int(state.get("your_stack")) + _int(state.get("your_bet_this_street"))
    old = top if base.get("action") == "all_in" else _int(base.get("amount"))
    if old == amt:
        return None
    _rs_fired("river_size.to_shove" if amt >= top else "river_size.to_size")
    _rs_fired("river_size.larger" if amt > old else "river_size.smaller")
    return {"action": "raise", "amount": amt}
