"""Seed the opponents too.

The reference bots call random.* unseeded, so two matches on the same engine seed
differ. `make_shim` writes a temporary bot directory whose bot.py seeds Python's
`random` and (if loaded) `numpy.random`, then loads the REAL bot from its original
location and exposes its decide(). The real bot is never modified.

Seed derivation: base = crc32(f"{match_seed}|{identity}") where identity is the bot
id (directory name), never the seat. Before every action_request the generators are
re-seeded from (base, hand_id, street, len(action_log)), a pure function of the
decision point. So two paired matches that reach the same decision point give the
same opponent the same random numbers even if the hero's choices made earlier hands
diverge (a seed-once scheme would drift as soon as call counts differ).

The shim also measures decide() wall time per bot (n, sum, max, from outside the
vendored code) and writes it to timing.json in the shim dir. In container mode /bot is
read-only, so the write fails silently and timing is reported as n=0 (seeding does not
need any write).

NOT controlled: wall-clock logic (time.time/perf_counter budgets, e.g. skantbot8's
loop at bots/skantbot8/bot.py:2274), PYTHONHASHSEED (the runner sets it to 0 for
child processes, but the bots' sets of str are only stable because of that),
os.urandom / SystemRandom / random.Random() with no seed / numpy default_rng()
objects created without a seed / uuid, anything reading files or env that differs,
and timeouts caused by machine load (a timeout is a fold).
"""
import json
import os
import shutil
import zlib
from pathlib import Path

SHIM_TEMPLATE = '''\
import atexit, importlib.util, json, os, random, sys, time, zlib

_BASE = int(os.environ.get("BENCH_SHIM_BASE", "{base}"))   # env only set in docker-pool mode
_REAL = os.environ.get("BENCH_SHIM_REAL", {real_path!r})
_TIMING = os.path.join(os.path.dirname(os.path.abspath(__file__)), "timing.json")
_stats = {{"n": 0, "sum_s": 0.0, "max_s": 0.0}}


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


def decide(state):
    if state.get("type") != "action_request":
        return _mod.decide(state)
    _seed_all("%s|%s|%d" % (state.get("hand_id"), state.get("street"), len(state.get("action_log") or [])))
    t0 = time.perf_counter()
    try:
        return _mod.decide(state)
    finally:
        dt = time.perf_counter() - t0
        _stats["n"] += 1
        _stats["sum_s"] += dt
        if dt > _stats["max_s"]:
            _stats["max_s"] = dt
        if _stats["n"] % 50 == 0:
            _dump()
'''


def base_seed(match_seed: int, identity: str) -> int:
    return zlib.crc32(("%d|%s" % (match_seed, identity)).encode()) & 0xFFFFFFFF


def make_shim(real_dir, identity: str, match_seed: int, dest_root, copy_real: bool = False) -> Path:
    """Create <dest_root>/<identity>/bot.py wrapping the bot in real_dir.

    copy_real=True copies the real bot dir into the shim (needed for container mode,
    where only the shim dir is mounted); otherwise the original path is referenced
    and data/ is symlinked so BOT_DATA_DIR still resolves.
    """
    real_dir = Path(real_dir).resolve()
    shim = Path(dest_root) / identity
    shim.mkdir(parents=True, exist_ok=True)
    if copy_real:
        real_copy = shim / "real"
        if real_copy.exists():
            shutil.rmtree(real_copy)
        shutil.copytree(real_dir, real_copy)
        if (real_dir / "data").is_dir():          # runner points BOT_DATA_DIR at /bot/data
            if (shim / "data").exists():
                shutil.rmtree(shim / "data")
            shutil.copytree(real_dir / "data", shim / "data")
        real_path = "/bot/real/bot.py"          # container mount point
        if os.environ.get("USE_DOCKER", "false").lower() != "true":
            real_path = str(real_copy / "bot.py")
    else:
        real_path = str(real_dir / "bot.py")
        if (real_dir / "data").is_dir() and not (shim / "data").exists():
            os.symlink(real_dir / "data", shim / "data")
    (shim / "bot.py").write_text(SHIM_TEMPLATE.format(base=base_seed(match_seed, identity), real_path=real_path))
    return shim


def read_timing(shim_dir) -> dict:
    p = Path(shim_dir) / "timing.json"
    try:
        d = json.loads(p.read_text())
        n = d["n"]
        return {"n": n, "mean_s": (d["sum_s"] / n) if n else 0.0, "max_s": d["max_s"]}
    except Exception:
        return {"n": 0, "mean_s": None, "max_s": None}


def make_generic_shim(dest) -> Path:
    """Shim whose seed base and real-bot path come from the environment (docker-pool: BENCH_SHIM_BASE,
    BENCH_SHIM_REAL), so one read-only copy serves every match. Same code path as make_shim."""
    d = Path(dest)
    d.mkdir(parents=True, exist_ok=True)
    (d / "bot.py").write_text(SHIM_TEMPLATE.format(base=0, real_path="/bot/bot.py"))
    return d
