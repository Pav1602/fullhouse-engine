"""realcode2 worker (rcworker.py) plus, per bot id: illegal-reply count (judged from the request and reply, the engine corrects them silently),
slowest/mean host decision time, and container peak memory (cgroup memory.peak read by `docker exec` at the end of the match, before release)."""
import sys, time, threading, subprocess
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from bench import runner as R                      # noqa
from sandbox import match as M                     # noqa
from bench import evcollect, atlascollect, dbgcollect   # noqa
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rcfire   # noqa

ev_rows = evcollect.install(); at_rows = atlascollect.install(); fire_rows = rcfire.install(M); col = dbgcollect.install()
lk, lat, ill, cont, herolat = threading.Lock(), {}, {}, {}, []
orig_act = M.BotProcess.act

def judge(gs, r):
    if not isinstance(r, dict) or "action" not in r: return "no_action_key"
    a = r["action"]; owed = int(gs.get("amount_owed") or 0)
    if a not in ("fold", "check", "call", "raise", "all_in"): return "unknown_action"
    if a == "check" and owed > 0: return "check_when_owing"
    if a == "call" and owed == 0: return "call_when_free"
    if a == "raise":
        x = r.get("amount")
        if not isinstance(x, (int, float)) or isinstance(x, bool): return "raise_no_amount"
        cap = int(gs.get("your_stack") or 0) + int(gs.get("your_bet_this_street") or 0)
        if x > cap: return "raise_over_stack"
        if x < int(gs.get("min_raise_to") or 0) and x < cap: return "raise_below_min"
    return None

def act(self, game_state):
    t = time.perf_counter()
    r = orig_act(self, game_state)
    d = time.perf_counter() - t
    try:
        j = judge(game_state, r)
        args = list(getattr(self._proc, "args", []) or [])
        name = args[args.index("python3") - 1] if "python3" in args else None
    except Exception:
        j, name = None, None
    with lk:
        s = lat.setdefault(self.bot_id, [0, 0.0, 0.0]); s[0] += 1; s[1] += d; s[2] = max(s[2], d)
        if name: cont[self.bot_id] = name
        if j: ill.setdefault(self.bot_id, {}); ill[self.bot_id][j] = ill[self.bot_id].get(j, 0) + 1
        if self.bot_id == "hero": herolat.append(int(d * 1000))
    return r
M.BotProcess.act = act

orig_run = M.run_match
def run_match(*a, **k):
    ev_rows.clear(); at_rows.clear(); fire_rows.clear(); col.bots.clear()
    with lk: lat.clear(); ill.clear(); cont.clear(); herolat.clear()
    return orig_run(*a, **k)
M.run_match = run_match

def peak(name):
    try:
        r = subprocess.run(["docker", "exec", name, "cat", "/sys/fs/cgroup/memory.peak"], capture_output=True, text=True, timeout=60)
        return int(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip().isdigit() else None
    except Exception:
        return None

orig_sum = R._summarize
def _summarize(spec, res, timing):
    out = orig_sum(spec, res, timing)
    for key, fn in (("probe", lambda: evcollect.summarize(res, ev_rows)), ("atlas", lambda: atlascollect.summarize(res, at_rows)), ("fire", lambda: rcfire.summarize(res, fire_rows))):
        try: out[key] = fn()
        except Exception as e: out[key + "_error"] = repr(e)
    out["hero_dec_ms"] = list(herolat)
    out["dbg"] = col.summary()
    with lk:
        out["host_decision"] = {b: {"n": s[0], "sum_s": round(s[1], 4), "max_s": round(s[2], 4)} for b, s in lat.items()}
        out["illegal"] = {b: dict(v) for b, v in ill.items()}
        names = dict(cont)
    out["peak_mem_mb"] = {b: (round(p / 1048576, 1) if p else None) for b, p in ((b, peak(n)) for b, n in names.items())}
    return out
R._summarize = _summarize

if __name__ == "__main__":
    R._pool_worker()
