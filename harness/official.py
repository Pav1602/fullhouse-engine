"""
Bridge from last season's commands to the season 2 official-protocol machinery.

This module holds NO copy of the protocol. It only
  * loads the vendored official match runner (season2-handoff/sandbox/match.py)
    under its own module name, so the two `sandbox` packages cannot collide;
  * imports the season 2 bench (season2-handoff/bench) for paired comparisons;
  * guards third-party bot code: it may only run in the container.

Used by `sandbox/match.py --protocol official` and `harness.cli compare --protocol official`.
"""

import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S2_ROOT = ROOT / "season2-handoff"
S2_MATCH_FILE = S2_ROOT / "sandbox" / "match.py"
SCENARIO_DIR = S2_ROOT / "pool" / "scenarios"

# Directories under S2/pool whose bots are third-party code: container only.
# "staged*" is a prefix rule (staged, staged_husky, ...).
_THIRD_PARTY_EXACT = ("src", "candidates", "forecast", "virtual", "qual")
_THIRD_PARTY_PREFIX = ("staged",)

_OFFICIAL_MODULE = "fullhouse_s2_official_match"


# ---------------------------------------------------------------------------
# Path guard
# ---------------------------------------------------------------------------

def is_third_party(path) -> bool:
    """True if `path` (file or dir; symlinks resolved) lies under a third-party S2/pool directory."""
    try:
        rel = Path(path).resolve().relative_to((S2_ROOT / "pool").resolve())
    except ValueError:
        return False
    if not rel.parts:
        return False
    top = rel.parts[0]
    return top in _THIRD_PARTY_EXACT or any(top.startswith(p) for p in _THIRD_PARTY_PREFIX)


def require_container(paths, container_mode: bool, what: str = "official mode"):
    """Exit if any path is third-party code and the run is not in container mode."""
    bad = [str(p) for p in paths if is_third_party(p)]
    if bad and not container_mode:
        sys.exit("REFUSED (%s): third-party bot code may only run in the container, never in-process or as a "
                 "plain subprocess. Offending path(s): %s\n  match.py: set USE_DOCKER=true;  "
                 "harness.cli compare: pass --bench-mode docker (or docker-pool)." % (what, ", ".join(bad)))


# ---------------------------------------------------------------------------
# Single match through the vendored official implementation
# ---------------------------------------------------------------------------

def official_bot_ids(bots):
    """Bot ids exactly as season2-handoff/sandbox/match.py's own command line derives them."""
    paths = {}
    for i, path in enumerate(bots):
        pp = Path(path)
        bot_id = pp.stem if pp.suffix in (".py", ".zip") else (pp.name or "bot_" + str(i))
        if bot_id in paths or bot_id in ("bot",):
            bot_id = pp.parent.name or ("bot_" + str(i))
        base = bot_id or "bot_" + str(i)
        bot_id, n = base, 2
        while bot_id in paths:
            bot_id = base + "_" + str(n)
            n += 1
        paths[bot_id] = path
    return paths


def load_official_match():
    """Import season2-handoff/sandbox/match.py as a separate module and verify it is the vendored file."""
    if _OFFICIAL_MODULE in sys.modules:
        return sys.modules[_OFFICIAL_MODULE]
    use_docker = os.environ.get("USE_DOCKER", "false").lower() == "true"
    if use_docker:                                    # same wrapper bench uses for the rootless-podman shim
        shim = str(S2_ROOT / "bench" / "container")
        if shim not in os.environ.get("PATH", "").split(os.pathsep):
            os.environ["PATH"] = shim + os.pathsep + os.environ.get("PATH", "")
    saved_path = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location(_OFFICIAL_MODULE, str(S2_MATCH_FILE))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[_OFFICIAL_MODULE] = mod
        spec.loader.exec_module(mod)
    finally:
        sys.path[:] = saved_path                      # the vendored file puts S2 first on sys.path; undo it
    assert Path(mod.__file__).resolve() == S2_MATCH_FILE.resolve(), mod.__file__
    assert Path(mod.RUNNER_PATH).resolve() == (S2_ROOT / "sandbox" / "runner.py").resolve(), mod.RUNNER_PATH
    return mod


def run_official_match(match_id, bots, n_hands, seed=None, verbose=False):
    """`bots` is a list of bot.py paths or bot folders. Returns the vendored run_match result dict."""
    paths = official_bot_ids(bots)
    require_container(paths.values(), os.environ.get("USE_DOCKER", "false").lower() == "true", "sandbox/match.py --protocol official")
    mod = load_official_match()
    return mod.run_match(match_id, paths, n_hands=n_hands, verbose=verbose, seed=seed)


# ---------------------------------------------------------------------------
# Paired comparison through the season 2 bench
# ---------------------------------------------------------------------------

def import_bench():
    """Import the S2 bench package (appended to sys.path, so ROOT's own packages keep precedence)."""
    if str(S2_ROOT) not in sys.path:
        sys.path.append(str(S2_ROOT))
    import bench.compare as bc          # noqa: F401
    import bench.runner as br           # noqa: F401
    import bench.scenarios as bs        # noqa: F401
    assert Path(bc.__file__).resolve().parent == (S2_ROOT / "bench").resolve(), bc.__file__
    return bc, br, bs


def hero_dir(path) -> str:
    """Bench heroes are directories. Accept a folder or a bot.py inside one."""
    p = Path(path).resolve()
    if p.is_file():
        if p.name != "bot.py":
            sys.exit("REFUSED: official mode takes a bot folder or a file named bot.py, got %s" % p)
        return str(p.parent)
    if not (p / "bot.py").is_file():
        sys.exit("REFUSED: %s has no bot.py" % p)
    return str(p)


def find_scenario(name, scenario_file=None):
    """Look a scenario up by name in one file or in every pool/scenarios/*.json that has a `scenarios` list."""
    files = [Path(scenario_file)] if scenario_file else sorted(SCENARIO_DIR.glob("*.json"))
    for f in files:
        try:
            d = json.loads(f.read_text())
        except Exception:
            continue
        if isinstance(d, dict):
            for s in d.get("scenarios", []):
                if isinstance(s, dict) and s.get("name") == name:
                    return s
    sys.exit("REFUSED: no scenario named %r in %s" % (name, scenario_file or SCENARIO_DIR))


def table_splits(table, bs):
    """Split label for each table bot that is a registered house bot (via the bench's own split_of); others are not labelled."""
    reg = {str((S2_ROOT / r["path"]).resolve()): r for r in bs.load_registry()}
    out = {}
    for t in table:
        r = reg.get(str(Path(t).resolve()))
        if r:
            out[t] = bs.split_of(r["archetype"], r["perturbation_level"])
    return out


def check_split(splits, gate_flag, what):
    gated = sorted({s for s in splits if s in ("validate", "sealed")})
    if gated and not gate_flag:
        sys.exit("REFUSED: %s is in the %s split. Never tune against validate or sealed. If this is a deliberate "
                 "gate run, pass --i-know-this-is-a-gate (sealed looks are also logged in SEALED_LOG.md)." % (what, "/".join(gated)))
    return gated
