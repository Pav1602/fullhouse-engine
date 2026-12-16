"""Task 4: drive our bots through scripted sequences on both engines and count illegal replies, exceptions and slow decisions.
Run: .venv/bin/python -I tools/real_analysis/fail_own.py [requests_per_cell]   (one process, ~1 min at the default 4000)
Writes results/real_analysis/fail_own.json."""
import json, os, sys, time, random, copy
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools.real_analysis import fail_drive as D

BOTS = {"ev2": "bots/variants/ev2/bot.py", "base_flags_off": "bots/variants/base_flags_off/bot.py", "skantbot8": "bots/skantbot8/bot.py"}
SPECIAL = ("lone_active", "lone_active_free", "other_all_in", "actor_already_all_in", "after_short_all_in_this_street",
           "can_raise_false", "call_only", "stack<1bb", "bet>=pot")


def mutations(view):
    """Legal-shaped but unusual requests built from a real engine request (the engine never sends these, a different
    organiser build might): keys missing, all-in actor, call-only, lone active with nothing owed."""
    out = []
    v = copy.deepcopy(view); v.pop("can_raise", None); v.pop("small_blind", None); v.pop("big_blind", None); out.append(("no_2027_keys", v))
    v = copy.deepcopy(view); v["can_raise"] = False; out.append(("can_raise_false", v))
    v = copy.deepcopy(view); v["your_stack"] = 0; v["players"][v["seat_to_act"]]["stack"] = 0; v["players"][v["seat_to_act"]]["is_all_in"] = True
    v["players"][v["seat_to_act"]]["state"] = "all_in"; out.append(("actor_all_in", v))
    if view["street"] != "preflop":      # consistent postflop state: everyone else all-in on an earlier street, nothing owed
        v = copy.deepcopy(view)
        for p in v["players"]:
            p["bet_this_street"] = 0
            if p["seat"] != v["seat_to_act"] and not p["is_folded"]:
                p["is_all_in"] = True; p["state"] = "all_in"; p["stack"] = 0
        v["amount_owed"] = 0; v["can_check"] = True; v["current_bet"] = 0; v["your_bet_this_street"] = 0; v["min_raise_to"] = 100
        out.append(("lone_active_free", v))
    v = copy.deepcopy(view); v["amount_owed"] = v["your_stack"] + 500; v["current_bet"] = v["your_bet_this_street"] + v["amount_owed"]
    v["can_check"] = False; v["min_raise_to"] = v["current_bet"] + 100; out.append(("owed_gt_stack", v))
    v = copy.deepcopy(view); v["match_action_log"] = []; out.append(("empty_match_log", v))
    return out


def run_mutations(bot, n, seed, year):
    """collect engine requests via a recording shim bot, then replay mutated copies"""
    rec = []

    class Shim:
        def decide(self, s):
            if s.get("type") == "action_request" and len(rec) < n:
                rec.append(copy.deepcopy(s))
            return bot.decide(s)
    D.run_hero(year, Shim(), n, seed + 99)
    res = {"requests": 0, "hard": {}, "conv": {}, "exceptions": [], "slow": 0, "max_s": 0.0}
    for s in rec:
        for name, v in mutations(s):
            t0 = time.perf_counter()
            try:
                r = bot.decide(v); exc = None
            except Exception as e:
                r, exc = {"action": "fold"}, repr(e)
            dt = time.perf_counter() - t0
            res["requests"] += 1; res["max_s"] = max(res["max_s"], dt); res["slow"] += dt > 0.5
            if exc:
                res["exceptions"].append((name, exc))
            hard, conv = D.judge(v, r, year)
            for h in hard: res["hard"][name + ":" + h] = res["hard"].get(name + ":" + h, 0) + 1
            for c in conv: res["conv"][name + ":" + c] = res["conv"].get(name + ":" + c, 0) + 1
    return res


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
    out = {}
    for name, path in BOTS.items():
        for year in (2026, 2027):
            bot = D.load_bot(os.path.join(ROOT, path), "fail_own_%s_%d" % (name, year))
            t = time.time()
            r = D.run_hero(year, bot, n, seed=11)
            m = run_mutations(bot, 300, 11, year)
            special = sum(r.tagcount[k] for k in ("lone_active", "other_all_in", "actor_already_all_in", "after_short_all_in_this_street", "can_raise_false", "call_only", "stack<1bb", "bet>=pot"))
            out["%s/%d" % (name, year)] = dict(requests=r.requests, hands=r.hands, special_state_requests=special, tags={k: r.tagcount[k] for k in sorted(r.tagcount)},
                                               hard=dict(r.hard), converted=dict(r.conv), exceptions=r.exceptions[:5], n_exceptions=len(r.exceptions),
                                               slow_over_0_5s=len(r.slow), max_s=round(r.max_s, 4), opp_asks_while_all_in=r.engine_asks_actor_all_in,
                                               mutated=m, seconds=round(time.time() - t, 1))
            print(name, year, "requests", r.requests, "special", special, "hard", dict(r.hard), "exc", len(r.exceptions), "slow", len(r.slow), "max_s", round(r.max_s, 4),
                  "| mutated", m["requests"], "hard", m["hard"], "exc", len(m["exceptions"]), "slow", m["slow"], "max_s", round(m["max_s"], 4), flush=True)
    json.dump(out, open(os.path.join(ROOT, "results", "real_analysis", "fail_own.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
