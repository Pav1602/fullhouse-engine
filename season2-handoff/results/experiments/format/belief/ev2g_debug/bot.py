"""Recording wrapper (format-robustness check). Loads the frozen ev2g_debug bot unchanged and, after each action_request,
appends the bot's own tracker belief (s9 Tracker sim of the hand being played) to the reply as `_fmt_belief`.
fmt_worker.py removes that key before the engine sees the reply. Reads bot internals only; changes no decision."""
import importlib.util, os
_REAL = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "frozen", "ev2g_debug", "bot.py")
_spec = importlib.util.spec_from_file_location("real_bot_inner", _REAL)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)


def decide(state):
    r = _mod.decide(state)
    if isinstance(state, dict) and state.get("type") == "action_request" and isinstance(r, dict):
        try:
            hid = state["players"][state["seat_to_act"]]["bot_id"]
            tr = _mod.LIVE.tr
            rec = tr._recs.get(tr._last)
            sim = rec.sim
            ids = list(sim.ids)
            s = ids.index(hid)
            r["_fmt_belief"] = {
                "hand_id": rec.hand_id, "pot": sim.pot, "stack": sim.stack[s], "cur": sim.cur, "bet": sim.bet[s],
                "owed": max(0, sim.cur - sim.bet[s]), "mrt": sim.cur + sim.min_raise, "n": sim.n,
                "stacks": dict(zip(ids, sim.stack)), "actor_ok": ids[sim.actor] == hid, "degraded": bool(tr.degraded),
                "selfcheck": {k: v for k, v in tr.stats.items() if k.startswith("selfcheck_")}}
        except Exception as e:
            r["_fmt_belief"] = {"error": repr(e)[:200]}
    return r
