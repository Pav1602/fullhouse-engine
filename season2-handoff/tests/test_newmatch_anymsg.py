"""Flags newmatch=reset, anymsg=act, shortraise=allin (s9/main.py, s9/features.py, s9/tracker.py, s9/live.py). Docs: docs/season2/notes/format-assumptions.md, section "Two robustness flags".

  nice -n 19 .venv/bin/python -m pytest tests/test_newmatch_anymsg.py -q -p no:warnings
"""
import copy, gzip, importlib.util, json, sys
from pathlib import Path
import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "tests"))
from s9 import features, main as M                  # noqa: E402
from s9.tracker import Tracker                      # noqa: E402
from tools import bundle as B                       # noqa: E402
import test_reanchor as TR                          # noqa: E402

RECORDS = S2 / "results" / "s9_equiv" / "records.jsonl.gz"
FLAGS_BASE = {"ev_hold": "v2", "ev_reraise": "v12", "ev_rr4": "min:ind", "ev_rr4_sq": "on", "ev_steal": "on", "guard_can_raise": "on", "stack_from_game": "on"}


@pytest.fixture
def flags():
    old = dict(features.FLAGS)
    yield features.FLAGS
    features.FLAGS.clear(); features.FLAGS.update(old)


def _corpus(n_matches=2):
    by = {}
    with gzip.open(RECORDS, "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line); by.setdefault(d["m"], []).append(d["state"])
            if len(by) > n_matches and d["m"] not in list(by)[:n_matches]:
                break
    return [by[m] for m in list(by)[:n_matches]]


def test_flag_values():
    for k, good, bad in (("newmatch", "reset", "yes"), ("anymsg", "act", "all"), ("shortraise", "allin", "raise")):
        features.validate_flag(k, "off"); features.validate_flag(k, good)
        with pytest.raises(ValueError):
            features.validate_flag(k, bad)
    assert not features.newmatch_on() and not features.anymsg_on()          # default off


# ------------------------------------------------------------------ K2
def test_anymsg_off_keeps_the_ok_reply(flags):
    st = _corpus(1)[0][0]
    assert M.decide(dict(copy.deepcopy(st), type="hand_complete")) == {"ok": True}


def test_anymsg_act_answers_a_request_whatever_its_type(flags):
    flags["anymsg"] = "act"
    st = _corpus(1)[0][0]
    for t in ("hand_complete", "ACTION_REQUEST", "action_request ", None, 7):
        m = copy.deepcopy(st); m["type"] = t
        if t is None: del m["type"]
        r = M.decide(m)
        assert r.get("action") in ("fold", "check", "call", "raise", "all_in"), (t, r)
    m = copy.deepcopy(st); del m["your_cards"]; m["type"] = "x"          # a key missing: not a request
    assert M.decide(m) == {"ok": True}
    for junk in (None, 5, "x", [], {"type": "x"}, {"type": "warmup"}):
        assert isinstance(M.decide(junk), dict)                          # never raises


# ------------------------------------------------------------------ K3: tracker
def test_tracker_rebases_instead_of_raising():
    reqs = TR._requests(False, hands=30)
    poisoned = copy.deepcopy(reqs[3]); poisoned["hand_id"] = poisoned["hand_id"].rsplit("_h", 1)[0] + "_h8669"
    seq = reqs[:3] + [poisoned] + reqs[4:12]
    off = Tracker(); on = Tracker(); on.rebase = True
    for r in seq:
        off.update(copy.deepcopy(r)); on.update(copy.deepcopy(r))
    assert off.stats["errors"] > 0 and off.degraded           # K3 as found
    assert on.stats["errors"] == 0 and on.rebased == 1


def test_tracker_rebase_off_is_inert_in_order():
    reqs = TR._requests(False, hands=30)
    a, b = Tracker(), Tracker(); b.rebase = True
    for r in reqs:
        a.update(copy.deepcopy(r)); b.update(copy.deepcopy(r))
    assert b.rebased == 0
    assert json.dumps({h: a.get_hand(h) for h in a._recs}, sort_keys=True, default=str) == json.dumps({h: b.get_hand(h) for h in b._recs}, sort_keys=True, default=str)


# ------------------------------------------------------------------ K3: main, on a built bundle (flags on)
def _bundle(tmp_path, **extra):
    text, _ = B.build(live_model=True, flags=dict(FLAGS_BASE, **extra))
    d = tmp_path / ("b%d" % len(list(tmp_path.iterdir()))); d.mkdir(); f = d / "bot.py"; f.write_text(text, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("nm_" + d.name, str(f)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def _play(m, seqs, warm_between):
    for k, seq in enumerate(seqs):
        if k == 0 or warm_between:
            assert m.decide({"type": "warmup"}) == {"ok": True}
        out = [m.decide(copy.deepcopy(s)) for s in seq]
    return out


@pytest.mark.skipif(not RECORDS.exists(), reason="records missing")
def test_second_match_plays_as_in_a_fresh_process(tmp_path):
    A, Bm = _corpus(2)
    A, Bm = A[:120], Bm[:120]
    fresh = _play(_bundle(tmp_path, newmatch="reset"), [Bm], True)
    for warm in (True, False):
        second = _play(_bundle(tmp_path, newmatch="reset", **({"anymsg": "act"} if warm else {})), [A, Bm], warm)
        assert second == fresh, "warm=%s" % warm


@pytest.mark.skipif(not RECORDS.exists(), reason="records missing")
def test_flag_off_bundle_answers_like_the_flag_on_one_on_one_match(tmp_path):
    A = _corpus(1)[0][:150]
    off = _play(_bundle(tmp_path), [A], True)
    on = _play(_bundle(tmp_path, newmatch="reset", anymsg="act"), [A], True)
    assert off == on


# ------------------------------------------------------------------ K1
def _short(reply, stack=150, bet=0, mn=200):
    return {"min_raise_to": mn, "your_stack": stack, "your_bet_this_street": bet}, reply


def test_shortraise(flags):
    st, r = _short({"action": "raise", "amount": 150})
    assert features.shortraise_guard(st, r) == r                      # off
    flags["shortraise"] = "allin"
    assert features.shortraise_guard(st, r) == {"action": "all_in", "amount": 150}
    st, r = _short({"action": "raise", "amount": 150}, stack=100, bet=50, mn=200)      # stack + bet = 150 < 200
    assert features.shortraise_guard(st, r) == {"action": "all_in", "amount": 150}
    st, r = _short({"action": "raise", "amount": 400}, stack=5000, mn=200)             # can cover: unchanged
    assert features.shortraise_guard(st, r) == r
    st, r = _short({"action": "raise", "amount": 200}, stack=150, mn=200)              # at the minimum: not this case (the engine repairs it by chips, not below-min)
    assert features.shortraise_guard(st, r) == r
    for r in ({"action": "call"}, {"action": "all_in"}, {"action": "raise"}, {"action": "raise", "amount": "9"}, None, 5):
        assert features.shortraise_guard(st, r) == r
    assert features.shortraise_guard(None, {"action": "raise", "amount": 1}) == {"action": "raise", "amount": 1}
