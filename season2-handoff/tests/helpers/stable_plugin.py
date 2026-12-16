"""pytest plugin: run the OFFICIAL engine tests with PokerEngine replaced by the seat-stable subclass.
  python -m pytest -p stable_plugin tests/test_engine.py   (PYTHONPATH must contain tests/helpers and the season2 root)
"""
import engine.game as g
from bench.stable_engine import make_stable_engine_class

g.PokerEngine = make_stable_engine_class(g.PokerEngine, [])
