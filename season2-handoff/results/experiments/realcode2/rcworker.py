"""docker-pool worker with the bench collectors added (no shared file edited). Started by rc.py in place of
`python -m bench.runner --pool-worker`. Adds to every match record: "dbg" (debug-build counters, bench/dbgcollect.py),
"probe" (bench/evcollect rows), "atlas" (bench/atlascollect rows), "host_decision" (per bot: n, max and sum of the host-side
wall time of one decision round trip, docker exec pipe included, so an upper bound on the bot's own time)."""
import sys, time, threading
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
from bench import runner as R                      # noqa
from sandbox import match as M                     # noqa
from bench import evcollect, atlascollect, dbgcollect   # noqa
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rcfire   # noqa

ev_rows = evcollect.install()
at_rows = atlascollect.install()
fire_rows = rcfire.install(M)
col = dbgcollect.install()
lat, lk, orig_act = {}, threading.Lock(), M.BotProcess.act
herolat = []

def act(self, game_state):
    t = time.perf_counter()
    r = orig_act(self, game_state)
    d = time.perf_counter() - t
    with lk:
        s = lat.setdefault(self.bot_id, [0, 0.0, 0.0])
        s[0] += 1; s[1] += d; s[2] = max(s[2], d)
        if self.bot_id == "hero": herolat.append(int(d * 1000))
    return r
M.BotProcess.act = act

orig_run = M.run_match
def run_match(*a, **k):
    ev_rows.clear(); at_rows.clear(); fire_rows.clear(); col.bots.clear()
    with lk:
        lat.clear(); herolat.clear()
    return orig_run(*a, **k)
M.run_match = run_match

orig_sum = R._summarize
def _summarize(spec, res, timing):
    out = orig_sum(spec, res, timing)
    try:
        out["probe"] = evcollect.summarize(res, ev_rows)
    except Exception as e:
        out["probe_error"] = repr(e)
    try:
        out["atlas"] = atlascollect.summarize(res, at_rows)
    except Exception as e:
        out["atlas_error"] = repr(e)
    try:
        out["fire"] = rcfire.summarize(res, fire_rows)
    except Exception as e:
        out["fire_error"] = repr(e)
    out["hero_dec_ms"] = list(herolat)
    out["dbg"] = col.summary()
    with lk:
        out["host_decision"] = {b: {"n": s[0], "sum_s": round(s[1], 4), "max_s": round(s[2], 4)} for b, s in lat.items()}
    return out
R._summarize = _summarize

if __name__ == "__main__":
    R._pool_worker()
