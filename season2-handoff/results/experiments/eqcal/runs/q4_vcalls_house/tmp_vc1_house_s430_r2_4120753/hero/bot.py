import atexit, importlib.util, json, os, random, sys, time, zlib

_BASE = int(os.environ.get("BENCH_SHIM_BASE", "3053225688"))   # env only set in docker-pool mode
_REAL = os.environ.get("BENCH_SHIM_REAL", '/home/gsgill/Projects/Poker-bot/fullhouse-engine/season2-handoff/results/experiments/eqcal/builds/q4_noHouseRef_vcalls_debug/bot.py')
_TIMING = os.path.join(os.path.dirname(os.path.abspath(__file__)), "timing.json")
_stats = {"n": 0, "sum_s": 0.0, "max_s": 0.0}


def _seed_all(tag):
    s = zlib.crc32((str(_BASE) + "|" + tag).encode()) & 0xFFFFFFFF
    random.seed(s)
    np = sys.modules.get("numpy")
    if np is not None:
        np.random.seed(s)


def _dump():
    try:
        with open(_TIMING, "w") as f:
            json.dump(_stats, f)
    except Exception:
        pass


atexit.register(_dump)
_seed_all("import")
_spec = importlib.util.spec_from_file_location("real_bot", _REAL)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
if not hasattr(_mod, "decide"):
    raise AttributeError("bot.py must define a decide() function")
_seed_all("postimport")

_XQ = {}
def _hook(state, branch, lv):
    f = sys._getframe(1)
    d = {"line": f.f_lineno, "func": f.f_code.co_name, "branch": str(branch)[:40]}
    for k, v in lv.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool) and ("eq" in k or "odds" in k or "mdf" in k) and len(d) < 16:
            d[k] = round(float(v), 4)
    _XQ.clear(); _XQ.update(d)
_mod._log_decision = _hook


def decide(state):
    if state.get("type") != "action_request":
        return _mod.decide(state)
    _seed_all("%s|%s|%d" % (state.get("hand_id"), state.get("street"), len(state.get("action_log") or [])))
    t0 = time.perf_counter()
    _XQ.clear()
    try:
        _r = _mod.decide(state)
        if isinstance(_r, dict):
            _r = dict(_r); _r["_xq"] = dict(_XQ)
        return _r
    finally:
        dt = time.perf_counter() - t0
        _stats["n"] += 1
        _stats["sum_s"] += dt
        if dt > _stats["max_s"]:
            _stats["max_s"] = dt
        if _stats["n"] % 50 == 0:
            _dump()
