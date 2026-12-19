"""mode="inproc": the six bots of a match run inside the worker process, a function call instead of a process and a pipe.

Opt-in (`python -m bench.runner --mode inproc`, or `run_specs(..., mode="inproc")`, or BENCH_MODE=inproc). The default
path is untouched. Nothing under sandbox/ or engine/ is edited: `install()` replaces `sandbox.match.BotProcess` with
`InProcBot`, which has the same interface (act, warmup, stderr_lines, stop, .errors, .bot_id) and applies the same reply
rules as sandbox/runner.py:main (lines 90-127), so sandbox.match.run_match runs unchanged.

Why this can be exact: every bot is wrapped by the seed shim (bench/seedshim.py), which re-seeds `random` and numpy
before each action_request as a pure function of the decision point. Nothing else is shared between the bots but the
interpreter. A bot that keeps process-global state outside those two generators (prints to stdout, mutates sys.modules or
sys.path, installs signal handlers, sets os.environ or the numeric libraries' global state, imports a sibling module under
a name another bot also uses) can break identity; tools/bench_equiv.py lists such bots by id.

Reply rules reproduced from sandbox/runner.py:
- the bot gets an independent copy of the state with JSON types (what it would get off the pipe);
- decide() raising, or returning something that is not a dict with an "action" key, or a reply json cannot encode, is
  {"action": "fold", "error": "exception"}; the error text is appended to .errors exactly as BotProcess.act does;
- a call that takes longer than ACTION_TIMEOUT is {"action": "fold", "error": "timeout"}. The real runner abandons the
  thread at the deadline; here the call cannot be interrupted, so the fold is applied after it returns (same decision,
  more wall time);
- a bot that fails to load answers every request with {"action": "fold", "error": "load_failed"};
- a mount failure behaves like BotProcess (no process: fold "no_process", error list holds "mount_prep_failed: ...").
The reply is passed through json dumps/loads like the pipe does.

Copy of the state: BENCH_INPROC_COPY=fast (default; a hand-written recursive copy
of the JSON types; falls back to the round trip for anything else) or =json (json.loads(json.dumps(state))). "fast" is the default because tools/bench_equiv.py
showed it exact on 140 of 140 stored matches (arm iii); see docs/season2/notes/bench-speed.md.

Per-bot decision timing: the shim writes timing.json from its atexit hook; in one process that hook runs too late (the shim
folder is gone), so stop() calls the shim's own _dump() and bench.runner's read_timing finds the file as usual.

Supported: the 2026 engine (stable_decks, start_stacks and the collectors BENCH_COLLECT_DBG, BENCH_EV_COLLECT,
BENCH_PROBE_COLLECT, BENCH_ATLAS_COLLECT work because install() runs before they wrap BotProcess.act). Not supported:
engine "2027" (its BotProcess differs: byte pipes, host deadlines, thread caps), mode docker.
"""
import importlib.util
import json
import os
import time

_ENV_KEYS = ("BOT_PATH", "BOT_DATA_DIR", "ACTION_TIMEOUT")
_COPY = os.environ.get("BENCH_INPROC_COPY", "fast")


def _clone(x):
    """Exact copy of a JSON-typed structure with what json.loads(json.dumps(x)) would give (tuples become lists, keys stay str).
    Anything it does not know exactly raises TypeError and the caller uses the round trip."""
    t = type(x)
    if t is str or t is int or t is float or t is bool or x is None:
        return x
    if t is dict:
        out = {}
        for k, v in x.items():
            if type(k) is not str:
                raise TypeError("non-str key")
            out[k] = _clone(v)
        return out
    if t is list or t is tuple:
        return [_clone(v) for v in x]
    raise TypeError("not plain json")


def copy_state(state):
    if _COPY == "fast":
        try:
            return _clone(state)
        except TypeError:
            pass
    return json.loads(json.dumps(state))


class InProcBot:
    """Drop-in for sandbox.match.BotProcess (2026 engine)."""

    _load_seq = 0

    def __init__(self, bot_id, bot_path):
        from sandbox import match as M
        self.bot_id = bot_id
        self.bot_path = bot_path
        self.errors = []
        self._cleanup_dir = None
        self._mod = None
        self._loaded = False          # False: no process (mount failure); True with _mod None: load failed
        self._dead = 0
        try:
            self._mount_src, self._cleanup_dir = M._prepare_bot_mount(bot_path)
        except Exception as e:
            self.errors.append("mount_prep_failed: " + str(e))
            return
        self._loaded = True
        self._timeout = M.ACTION_TIMEOUT
        host_bot_py = os.path.join(self._mount_src, "bot.py")
        env = {"BOT_PATH": host_bot_py, "BOT_DATA_DIR": os.path.join(self._mount_src, "data"), "ACTION_TIMEOUT": str(M.ACTION_TIMEOUT)}
        self._env = env
        saved = {k: os.environ.get(k) for k in _ENV_KEYS}
        os.environ.update(env)
        try:
            spec = importlib.util.spec_from_file_location("bot", host_bot_py)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if not hasattr(mod, "decide"):
                raise AttributeError("bot.py must define a decide() function")
            self._mod = mod
        except Exception:
            self._mod = None                              # sandbox/runner.py:main: LOAD ERROR, every line answered with load_failed
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    # -- the call itself -------------------------------------------------
    def _call(self, state):
        """Run decide() with this bot's environment visible; returns (value, error, elapsed_s)."""
        saved = {k: os.environ.get(k) for k in _ENV_KEYS}
        os.environ.update(self._env)
        t0 = time.perf_counter()
        try:
            return self._mod.decide(state), None, time.perf_counter() - t0
        except SystemExit as e:
            return None, e, time.perf_counter() - t0
        except Exception as e:
            return None, e, time.perf_counter() - t0
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def act(self, game_state):
        if not self._loaded:
            return {"action": "fold", "error": "no_process"}
        try:
            if self._dead:
                raise BrokenPipeError(32, "Broken pipe")
            state = copy_state(game_state)              # json.dumps(game_state) raises here exactly as in BotProcess.act
            if self._mod is None:
                action = {"action": "fold", "error": "load_failed"}
            else:
                val, err, dt = self._call(state)
                if isinstance(err, SystemExit):         # the real runner process dies; the next read sees EOF
                    self._dead = 1
                    raise EOFError("Bot process died")
                if dt > self._timeout:
                    action = {"action": "fold", "error": "timeout"}
                elif err is not None or not isinstance(val, dict) or "action" not in val:
                    action = {"action": "fold", "error": "exception"}
                else:
                    try:
                        action = json.loads(json.dumps(val))
                    except Exception:
                        action = {"action": "fold", "error": "exception"}
            if "error" in action:
                self.errors.append(action["error"])
            return action
        except Exception as e:
            self.errors.append(str(e))
            return {"action": "fold", "error": str(e)}

    def warmup(self):
        if not self._loaded or self._mod is None:
            return
        try:
            reseed = getattr(self._mod, "_seed_all", None)      # the seed shim's state right after import, as in the lone process the bot would have had
            if reseed is not None:
                reseed("postimport")
            self._call({"type": "warmup"})              # errors and timeouts here are discarded, as in the runner
        except Exception:
            pass

    def stderr_lines(self):
        return []

    def stop(self):
        try:                                             # bench.seedshim: write timing.json now, the atexit hook would run after the folder is gone
            dump = getattr(self._mod, "_dump", None)
            if dump is not None:
                dump()
        except Exception:
            pass
        if self._cleanup_dir and os.path.isdir(self._cleanup_dir):
            import shutil
            shutil.rmtree(self._cleanup_dir, ignore_errors=True)


def install(match_module, spec):
    """Called by bench.runner._worker for mode "inproc", before any collector wraps BotProcess.act."""
    if spec.engine != "2026":
        raise RuntimeError("mode=inproc supports only engine '2026' (engine '%s' has a different BotProcess); use mode=subprocess" % spec.engine)
    match_module.BotProcess = InProcBot
    return InProcBot
