"""seated_count: builds the flagged bundles, then replays the recorded corpus (the 10,405 requests of tests/test_ev_postflop.py) one process, in order per match.
  identity: frozen ev3g vs today's ev3g flags (seated_count off): count of differing replies (must be 0)
  change:   same build with seated_count=on vs off: differing replies, by spot.  nice -n 19 .venv/bin/python tools/solver/seated_identity.py"""
import copy, gzip, importlib.util, json, sys, collections
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(S2))
from tools import bundle as B
OUT = S2 / "results/experiments/solver/bundles"; REC = S2 / "results/s9_equiv/records.jsonl.gz"
FROZEN = S2 / "results/experiments/ev3/frozen/ev3g/bot.py"
EV3G = {"ev_reraise": "v12", "ev_steal": "on", "ev_rr4": "min:ind", "guard_can_raise": "on", "stack_from_game": "on"}
EV6 = {"ev_hold": "v2", "ev_reraise": "v12", "ev_rr4": "min:ind", "ev_rr4_sq": "on", "ev_steal": "on", "guard_can_raise": "on", "stack_from_game": "on"}
BASE = {"guard_can_raise": "on", "stack_from_game": "on"}
SPECS = {"ev3g_seated_off": (True, EV3G), "ev3g_seated_on": (True, dict(EV3G, seated_count="on")), "ev6_seated_on": (True, dict(EV6, seated_count="on")),
         "base_seated_on": (False, dict(BASE, seated_count="on"))}
def write(name):
    live, fl = SPECS[name]; text, _ = B.build(live_model=live, flags=fl); d = OUT / name; d.mkdir(parents=True, exist_ok=True); (d / "bot.py").write_text(text, encoding="utf-8"); return d / "bot.py"
def load(p, name):
    spec = importlib.util.spec_from_file_location(name, str(p)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); assert m.decide({"type": "warmup"}) == {"ok": True}; return m
def spot(s):
    log = s.get("action_log") or []; sb = log[0]["seat"] if log else None; bb = log[1]["seat"] if len(log) > 1 else None
    r = sum(1 for a in log if a.get("action") in ("raise", "all_in")); me = s["seat_to_act"]
    unf = sum(1 for p in s["players"] if not p.get("is_folded"))
    return "n%d unf%d raises%d %s" % (len(s["players"]), unf, r, "SB" if me == sb else "BB" if me == bb else "other")
def main():
    paths = {k: write(k) for k in SPECS}
    by = {}
    for l in gzip.open(REC, "rt"):
        d = json.loads(l); by.setdefault(d["m"], []).append(d["state"])
    mids, n = [], 0
    for m in sorted(by):
        if n >= 10000: break
        mids.append(m); n += len(by[m])
    tot = id_diff = on_diff = 0; hands = set(); hands6 = set(); req6 = 0; spots = collections.Counter(); spots_all = collections.Counter(); ex = []
    ev6_id = 0
    for mid in mids:
        a = load(FROZEN, "f" + mid); b = load(paths["ev3g_seated_off"], "o" + mid); c = load(paths["ev3g_seated_on"], "n" + mid)
        for s in by[mid]:
            ra, rb, rc = a.decide(copy.deepcopy(s)), b.decide(copy.deepcopy(s)), c.decide(copy.deepcopy(s))
            tot += 1; id_diff += ra != rb; hands.add((mid, s.get("hand_id")))
            six = len(s["players"]) == 6
            if six: req6 += 1; hands6.add((mid, s.get("hand_id")))
            if rb != rc:
                on_diff += 1; k = spot(s); spots_all[k] += 1
                if six: spots[k] += 1
                if len(ex) < 8: ex.append((k, rb, rc))
    res = {"requests": tot, "identity_differing_vs_frozen_ev3g": id_diff, "hands": len(hands), "hands_six_seated": len(hands6), "requests_six_seated": req6,
           "on_vs_off_differing": on_diff, "on_vs_off_differing_six_seated": sum(spots.values()),
           "per_100_hands_all": round(100 * on_diff / len(hands), 3), "per_100_hands_six": round(100 * sum(spots.values()) / max(1, len(hands6)), 3),
           "spots_all": dict(spots_all.most_common()), "spots_six": dict(spots.most_common()), "examples": ex}
    (S2 / "results/experiments/solver/shorthanded/seated_identity.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
main()
