"""seated_count (s9/legacy_base.py, flag default off): the heads-up branch, field widening and the SB opening chart count players dealt into the hand,
not players still unfolded. Unit tests run the base module in process with the flag patched; identity (flag off == ev3g) is tools/solver/seated_identity.py."""
import sys
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "tools" / "solver"))
import probe_short as P                      # noqa: E402
from s9 import features as F                 # noqa: E402
from s9 import legacy_base as L              # noqa: E402


@pytest.fixture
def flag():
    def setf(v):
        if v: F.FLAGS["seated_count"] = "on"
        else: F.FLAGS.pop("seated_count", None)
    yield setf
    F.FLAGS.pop("seated_count", None)


def _req(n, hero, seq, cards=("As", "Ah"), hid="t_h0001"):
    return P.build(n, 100, hero, seq, list(cards), hid, [])


def test_heads_up_branch_only_when_two_were_dealt(flag, monkeypatch):
    calls = []
    monkeypatch.setattr(L, "decide_preflop_hu", lambda *a, **k: calls.append(1) or {"action": "fold"})
    six = _req(6, 5, [(0, "fold", 0), (1, "fold", 0), (2, "fold", 0), (3, "raise", 201), (4, "fold", 0)])        # 6 dealt in, hero BB, only BTN and BB left
    two = _req(2, 1, [(0, "raise", 201)])                                                                           # genuinely heads-up
    for on, expect_six in ((False, 1), (True, 0)):
        flag(on); calls.clear(); L.legacy_decide(dict(six)); assert len(calls) == expect_six
        calls.clear(); L.legacy_decide(dict(two)); assert len(calls) == 1                                          # heads-up unchanged either way


def test_field_widening_gets_the_dealt_in_count(flag, monkeypatch):
    seen = []
    real = L.field_widening
    monkeypatch.setattr(L, "field_widening", lambda n, cfg: seen.append(n) or real(n, cfg))
    st = _req(6, 0, [(3, "fold", 0), (4, "fold", 0), (5, "fold", 0)])        # 6 dealt in, hero on the button, first in after three folds
    for on, expect in ((False, 3), (True, 6)):
        flag(on); seen.clear(); L.legacy_decide(dict(st))
        assert seen == [expect], (on, seen)


def test_small_blind_first_in_with_three_dealt_uses_the_sb_chart(flag):
    st = _req(3, 1, [(0, "fold", 0)])                                  # 3 dealt in, button folded, hero SB acts first in
    flag(False); assert L.legacy_decide(dict(st))["action"] == "fold"   # old behaviour: heads-up branch, SB never opens
    flag(True)
    r = L.legacy_decide(dict(st)); assert r["action"] == "raise"       # AA from the SB: the SB chart (RFI_FREQS["SB"]) through the normal first-in path
    weak = _req(3, 1, [(0, "fold", 0)], cards=("7s", "2d")); assert L.legacy_decide(dict(weak))["action"] == "fold"   # 72o is not in the SB chart
