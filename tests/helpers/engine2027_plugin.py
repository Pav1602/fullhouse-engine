"""pytest plugin: make `import match` / `import engine` resolve to the vendored 2027 engine (engine_2027/) for tests that
import the official match module by path (tests/test_tracker.py). No test or vendored file is edited.
  PYTHONPATH=tests/helpers python -m pytest -p engine2027_plugin tests/test_tracker.py
"""
import sys
from pathlib import Path

E27 = Path(__file__).resolve().parents[2] / "engine_2027"
sys.path.insert(0, str(E27 / "sandbox"))
sys.path.insert(0, str(E27))
import match  # noqa: E402,F401  (cached in sys.modules, so the test's own `import match` gets this one)
import engine.game as _g  # noqa: E402

assert Path(match.__file__).resolve().parent.parent == E27, match.__file__
assert hasattr(_g, "PokerEngine") and "small_blind" in _g.PokerEngine.__init__.__code__.co_varnames
