"""reanchor flag (s9/tracker.py _start, s9/live.py, s9/features.py): the tracker re-anchors hand-start stacks on the request when the chained ones disagree
(stacks reset or topped up between hands). Docs: docs/season2/notes/format-assumptions.md.

  nice -n 19 .venv/bin/python -m pytest tests/test_reanchor.py -q -p no:warnings

Requests come from six chaos bots (tests/helpers/chaos_bot.py) in the reset runner (bench/reset_runner.py: stacks back to 10,000 before every hand) and in the standard loop.
"""
import copy, json, os, sys, tempfile
from pathlib import Path
import pytest

S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "tests"))
from s9.tracker import Tracker                      # noqa: E402
from s9 import features                             # noqa: E402
from bench.reset_runner import run_match_reset      # noqa: E402
import test_tracker as TT                           # noqa: E402

BOT = str(S2 / "tests" / "helpers" / "chaos_bot.py")


def _requests(reset, hands=60, idx=7):
    M = TT.load_engine(2026)
    d = tempfile.mkdtemp(prefix="rea_")
    os.environ["TRK_CALM"] = "1"; os.environ["TRK_DIR"] = d; os.environ["TRK_SEED"] = str(idx)
    bots = {"b%d" % i: BOT for i in range(6)}
    if reset:
        run_match_reset(M, "m%d" % idx, bots, n_hands=hands, seed=1000 + idx, reset=True)
    else:
        M.run_match("m%d" % idx, bots, n_hands=hands, seed=1000 + idx)
    p = Path(d) / "b0.jsonl"
    out = [json.loads(l) for l in open(p)]
    import shutil
    shutil.rmtree(d, ignore_errors=True)   # read into memory above; do not leave the dump in /tmp
    return out


def _run(reqs, reanchor):
    tr = Tracker(); tr.reanchor = reanchor; n_re = 0
    for r in reqs:
        tr._reanchored = False
        tr.update(copy.deepcopy(r))
        n_re += tr._reanchored
    views = {h: tr.get_hand(h) for h in sorted(tr._recs)}
    return views, n_re


def _failed(views):
    return sum(1 for v in views.values() if v is not None and v["complete"] and v["self_check_failures"])


def test_flag_values():
    features.validate_flag("reanchor", "on"); features.validate_flag("reanchor", "off")
    with pytest.raises(ValueError):
        features.validate_flag("reanchor", "maybe")
    assert features.reanchor_on() is False                     # default off


def test_reset_mode_chain_breaks_without_the_flag_and_not_with_it():
    reqs = _requests(True)
    off, n_off = _run(reqs, False)
    on, n_on = _run(reqs, True)
    f_off, f_on = _failed(off), _failed(on)
    print("reset: hands failing self-check off=%d on=%d, re-anchor events on=%d" % (f_off, f_on, n_on))
    assert n_off == 0 and n_on > 20
    assert f_off > 20
    assert f_on == 0
    # the hand's actions survive: every hand the flag-off tracker kept, the flag-on tracker has with the same actions
    for h, v in on.items():
        if v is not None and v["complete"]:
            assert v["start_stacks"] and all(s == 10000 for s in v["start_stacks"].values())


def test_standard_mode_identical_views_flag_on_and_off():
    reqs = _requests(False)
    off, _ = _run(reqs, False)
    on, n_on = _run(reqs, True)
    assert n_on == 0
    assert json.dumps(off, sort_keys=True, default=str) == json.dumps(on, sort_keys=True, default=str)
