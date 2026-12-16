"""Freeze a private single-file copy of the s9 base (budget + rng + legacy_base + the original minimal main,
tracker and features left out) into frozen/base_orig.py. Reads s9/ only; writes only here. Control bot = this file unmodified."""
import hashlib
from pathlib import Path
here = Path(__file__).resolve().parent
s9 = here.parent.parent / "s9"
parts = []
for n in ("budget", "rng", "legacy_base"):
    s = (s9 / (n + ".py")).read_text()
    if n == "legacy_base":
        s = s.replace("from s9.budget import expired as _budget_expired", "_budget_expired = expired")
        s = s.replace("from s9.rng import decision_random as _s9_decision_random", "_s9_decision_random = decision_random")
    parts.append("# ---- s9/%s.py (sha1 %s)\n%s" % (n, hashlib.sha1((s9 / (n + ".py")).read_bytes()).hexdigest()[:12], s))
main = '''
import random as _random
CEILING_S = 0.75
_LEGAL = ("fold", "check", "call", "raise", "all_in")

def _is_legal_reply(a):
    return isinstance(a, dict) and a.get("action") in _LEGAL

def _fallback(state, base):
    try:
        if state.get("can_check"):
            return {"action": "check"}
    except Exception:
        pass
    if _is_legal_reply(base):
        return base
    return {"action": "fold"}

def _warmup():
    try:
        equity_vs_random(["As", "Kd"], [], n_sims=50, rng=_random.Random(1))
    except Exception:
        pass
    return {"ok": True}

def decide(game_state):
    base = None
    try:
        kind = game_state.get("type") if isinstance(game_state, dict) else None
        if kind == "warmup":
            return _warmup()
        if kind != "action_request":
            return {"ok": True}
        budget = budget_begin(CEILING_S)
        rng_begin_decision(game_state)
        base = legacy_decide(game_state)
        if not _is_legal_reply(base):
            return _fallback(game_state, None)
        if budget.expired():
            return _fallback(game_state, base)
        return base
    except Exception:
        try:
            return _fallback(game_state, base)
        except Exception:
            return {"action": "fold"}
'''
(here / "frozen" / "base_orig.py").write_text("\n".join(parts) + "\n# ---- main (as s9/main.py before features)\n" + main)
print("frozen", sum(1 for _ in open(here / "frozen" / "base_orig.py")))
