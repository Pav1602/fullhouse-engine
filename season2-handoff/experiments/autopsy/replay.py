"""Replay recorded hero decisions through s9/legacy_base.py (unmodified, OLD_SEEDING=True = skantbot8's seeding) with the
shim's per-decision seeding of `random` and numpy, and capture the line in legacy_base.py of the _log_decision call that
made the decision (the decision's return branch). Monkeypatches the module from outside; s9/ is not edited."""
import json, sys, zlib, random
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
import numpy as np
from bench.seedshim import base_seed
import s9.legacy_base as LB
from s9.budget import budget_begin
LB.OLD_SEEDING = True
CAP = []
KEYS = ("eq", "equity", "required_eq", "pot_odds", "tier", "spr", "action", "bet_frac", "hand", "position", "n_opp", "threshold", "call_thresh")

def _hook(state, branch_fired, local_vars):
    f = sys._getframe(1)
    d = {"line": f.f_lineno, "func": f.f_code.co_name, "branch": branch_fired}
    for k in KEYS:
        v = local_vars.get(k)
        if isinstance(v, (int, float, str)):
            d[k] = round(v, 4) if isinstance(v, float) else v
    CAP.append(d)
LB._log_decision = _hook

def replay_state(match_seed, hero_id, state):
    base = base_seed(match_seed, hero_id)
    s = zlib.crc32((str(base) + "|" + "%s|%s|%d" % (state.get("hand_id"), state.get("street"), len(state.get("action_log") or []))).encode()) & 0xFFFFFFFF
    random.seed(s); np.random.seed(s)
    CAP.clear()
    budget_begin(30.0)
    st = json.loads(json.dumps(state))
    r = LB.legacy_decide(st)
    info = CAP[-1] if CAP else {}
    return r, info

def same(a, b):
    return a.get("action") == b.get("action") and int(a.get("amount") or 0) == int(b.get("amount") or 0)

def replay_hand(raw, hand_id):
    """raw: parsed raw match json. returns list of per-decision dicts."""
    out = []
    for st, rec in raw["hero_states"].get(hand_id, []):
        r, info = replay_state(raw["seed"], raw["hero"], st)
        out.append({"street": st["street"], "rec": rec, "rep": {k: r.get(k) for k in ("action", "amount")}, "match": same(r, rec), **info})
    return out

if __name__ == "__main__":
    f = sys.argv[1]
    raw = json.load(open(f))
    tot = ok = 0
    for hid in raw["hero_states"]:
        for d in replay_hand(raw, hid):
            tot += 1; ok += d["match"]
            if not d["match"]: print("MISMATCH", hid, d)
    print(f, tot, ok)
