"""bench/inproc.py (mode "inproc"), BENCH_ONE_THREAD and bench/slots.py.

Nothing here depends on machine load: the time-out test uses a zero-second budget (any call is "too slow") against a bot that
returns at once under a ten-second budget; the slot test counts holders, not seconds. The identity tests replay 80 hands of two
stored matches (one light, one heavy table) in subprocess and in inproc mode, and compare with the stored record.

  nice -n 19 .venv/bin/python -m pytest tests/test_bench_inproc.py -q
"""
import json
import os
import sys
import threading
import time
from pathlib import Path

import pytest

S2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(S2))
os.environ.setdefault("PYTHONHASHSEED", "0")

from bench import inproc, slots                      # noqa: E402
from bench import runner as R                        # noqa: E402

STORED = [("light", "g2b_ev8t_g21h"), ("heavy", "ev8_rival_ev8b")]
HANDS = 80


def _stored(run_id):
    p = R.RUNS_ROOT / run_id / "matches.jsonl"
    if not p.exists():
        pytest.skip("stored run %s not present" % run_id)
    for line in p.read_text().splitlines():
        r = json.loads(line)
        s = r["spec"]
        if r["status"] == "ok" and not any(os.path.basename(b).startswith(("t02", "t04", "t07", "t10", "u02", "u03", "u06", "u08", "u10", "u12")) for b in s["bots"]):
            if all(Path(b).exists() for b in s["bots"]):
                return r
    pytest.skip("no usable stored match in %s" % run_id)


@pytest.mark.parametrize("kind,run_id", STORED)
def test_identity_with_subprocess_and_stored(kind, run_id, tmp_path, monkeypatch):
    r = _stored(run_id)
    spec = R.MatchSpec(**{**r["spec"], "hands": HANDS})
    monkeypatch.setenv("BENCH_ONE_THREAD", "1")
    monkeypatch.setenv("BENCH_FAST", "0")                       # the process-per-bot path
    sub = R.run_one(spec, tmp_path / "sub", "subprocess", 600.0)
    inp = R.run_one(spec, tmp_path / "inp", "inproc", 600.0)
    assert sub["status"] == inp["status"] == "ok", (sub.get("detail"), inp.get("detail"))
    assert inp["mode"] == "inproc" and inp["runner_path"] == "inproc" and sub["runner_path"] == "subprocess"
    monkeypatch.delenv("BENCH_FAST")
    dflt = R.run_one(spec, tmp_path / "dflt", "subprocess", 600.0)                  # default path: in-process, same result
    assert dflt["runner_path"] == "inproc" and dflt["mode"] == "subprocess" and dflt["per_hand_net"] == sub["per_hand_net"]
    assert sub["per_hand_net"] == inp["per_hand_net"]
    assert sub["final_stacks"] == inp["final_stacks"] and sub["bot_errors"] == inp["bot_errors"]
    n = inp["n_hands_played"]
    assert {b: v[:n] for b, v in r["per_hand_net"].items()} == inp["per_hand_net"]            # the first hands of the stored 400-hand match
    assert any(t["n"] for t in inp["decision_time"].values()), "per-bot decision timing was not filled in"


# ---- reply rules -------------------------------------------------------------------------------------------------------
def _bot(tmp_path, body, name="b"):
    d = tmp_path / name
    d.mkdir()
    (d / "bot.py").write_text(body)
    return str(d)


STATE = {"type": "action_request", "hand_id": "h_0001", "street": "preflop", "pot": 150, "action_log": [{"seat": 0, "action": "call", "amount": 100}],
         "match_action_log": [{"hand_num": 0, "seat": 1, "bot_id": "x", "action": "fold", "amount": None}]}


def test_exception_folds(tmp_path):
    cases = {
        "raise": ("def decide(s):\n    raise ValueError('boom')\n", ["exception"]),
        "not_dict": ("def decide(s):\n    return 'call'\n", ["exception"]),
        "no_action_key": ("def decide(s):\n    return {'amount': 5}\n", ["exception"]),
        "unencodable": ("def decide(s):\n    return {'action': 'call', 'x': object()}\n", ["exception"]),
        "load_error": ("raise RuntimeError('at import')\ndef decide(s):\n    return {'action': 'call'}\n", ["load_failed"]),
        "no_decide": ("x = 1\n", ["load_failed"]),
    }
    for name, (body, errs) in cases.items():
        b = inproc.InProcBot("b_" + name, _bot(tmp_path, body, name))
        b.warmup()
        a = b.act(dict(STATE))
        assert a == {"action": "fold", "error": errs[0]}, (name, a)
        assert b.errors == errs, (name, b.errors)
        b.stop()


def test_good_reply_and_state_is_a_copy(tmp_path):
    body = ("def decide(s):\n    s['pot'] = -1\n    s['action_log'].append(1)\n    s['match_action_log'][0]['bot_id'] = 'zz'\n"
            "    return {'action': 'raise', 'amount': 300, '_dbg': {'k': 1}, 'tup': (1, 2)}\n")
    b = inproc.InProcBot("b", _bot(tmp_path, body))
    state = json.loads(json.dumps(STATE))
    a = b.act(state)
    assert a == {"action": "raise", "amount": 300, "_dbg": {"k": 1}, "tup": [1, 2]}           # through json, as off the pipe
    assert state == STATE and b.errors == []                                                    # the bot could not touch the caller's state


def test_reply_error_key_is_recorded(tmp_path):
    b = inproc.InProcBot("b", _bot(tmp_path, "def decide(s):\n    return {'action': 'fold', 'error': 'mine'}\n"))
    assert b.act(dict(STATE)) == {"action": "fold", "error": "mine"} and b.errors == ["mine"]


def test_timeout_is_a_fold_after_the_call_returns(tmp_path, monkeypatch):
    import sandbox.match as M
    slow = _bot(tmp_path, "import time\ndef decide(s):\n    time.sleep(0.02)\n    return {'action': 'call'}\n", "slow")
    monkeypatch.setattr(M, "ACTION_TIMEOUT", 0)                      # any call takes longer than a zero-second budget
    b = inproc.InProcBot("slow", slow)
    assert b.act(dict(STATE)) == {"action": "fold", "error": "timeout"} and b.errors == ["timeout"]
    monkeypatch.setattr(M, "ACTION_TIMEOUT", 600)                    # and none takes longer than ten minutes
    b2 = inproc.InProcBot("slow2", slow)
    assert b2.act(dict(STATE)) == {"action": "call"} and b2.errors == []


def test_mount_failure_is_no_process(tmp_path):
    b = inproc.InProcBot("gone", str(tmp_path / "does_not_exist"))
    assert b.act(dict(STATE)) == {"action": "fold", "error": "no_process"}
    assert len(b.errors) == 1 and b.errors[0].startswith("mount_prep_failed")


def test_environment_is_restored_and_bot_sees_its_own(tmp_path):
    body = "import os\nSEEN = os.environ.get('BOT_DATA_DIR')\ndef decide(s):\n    return {'action': 'call', 'data': os.environ.get('BOT_DATA_DIR'), 'seen': SEEN}\n"
    before = {k: os.environ.get(k) for k in ("BOT_PATH", "BOT_DATA_DIR", "ACTION_TIMEOUT")}
    d = _bot(tmp_path, body)
    b = inproc.InProcBot("b", d)
    a = b.act(dict(STATE))
    assert a["data"] == a["seen"] == os.path.join(d, "data")
    assert {k: os.environ.get(k) for k in before} == before


def test_fast_copy_equals_json_round_trip():
    state = {"a": [1, 2.5, True, None, "é ", {"b": (1, 2)}], "big": 10 ** 30, "nan": float("inf"), "n": {"x": []}}
    assert inproc._clone(state) == json.loads(json.dumps(state))
    with pytest.raises(TypeError):
        inproc._clone({1: "int key"})              # json would turn the key into "1": the caller falls back to the round trip
    with pytest.raises(TypeError):
        inproc._clone({"x": {1, 2}})


def test_engine_2027_is_refused():
    class S:
        engine = "2027"
    with pytest.raises(RuntimeError, match="engine '2027'"):
        inproc.install(object(), S())


# ---- thread pinning ----------------------------------------------------------------------------------------------------
def test_one_thread_env_is_opt_in(tmp_path, monkeypatch):
    seen = []

    class FakeProc:
        pid = 1

        def wait(self, timeout=None):
            return 1

    def fake_popen(cmd, **kw):
        seen.append(kw["env"])
        return FakeProc()

    monkeypatch.setattr(R.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(R, "_kill_group", lambda p: None)
    spec = R.MatchSpec(bots=[str(S2 / "bots" / "shark")] * 2, seed=1, hands=1)
    keys = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")
    for k in keys:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.delenv("BENCH_ONE_THREAD", raising=False)
    monkeypatch.setenv("BENCH_FAST", "0")
    R.run_one(spec, tmp_path / "a", "subprocess", 5.0)
    assert not any(k in seen[-1] for k in keys)                              # default: untouched
    monkeypatch.setenv("BENCH_ONE_THREAD", "1")
    R.run_one(spec, tmp_path / "b", "subprocess", 5.0)
    assert all(seen[-1].get(k) == "1" for k in keys)


# ---- slot pool ---------------------------------------------------------------------------------------------------------
def test_slot_limit_never_exceeded(tmp_path):
    live, peak, lock = [0], [0], threading.Lock()

    def job():
        with slots.hold(3, slot_dir=tmp_path):
            with lock:
                live[0] += 1
                peak[0] = max(peak[0], live[0])
            time.sleep(0.03)
            with lock:
                live[0] -= 1

    ts = [threading.Thread(target=job) for _ in range(20)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert peak[0] == 3 and live[0] == 0


def test_slots_default_20_zero_is_off_and_released_on_error(tmp_path, monkeypatch):
    monkeypatch.delenv("BENCH_SLOTS", raising=False)
    assert slots.n_slots() == 20
    monkeypatch.setenv("BENCH_SLOTS", "0")
    assert slots.n_slots() == 0
    with slots.hold() as f:
        assert f is None
    with pytest.raises(RuntimeError):
        with slots.hold(1, slot_dir=tmp_path):
            raise RuntimeError("x")
    with slots.hold(1, slot_dir=tmp_path) as f:          # the single slot is free again
        assert f is not None


# ---- default fast path (D1) ----------------------------------------------------------------------------------------------
def test_fast_path_choice_and_fallbacks(monkeypatch):
    bots = [str(S2 / "bots" / "shark")] * 2
    ok = R.MatchSpec(bots=bots, seed=1, hands=1)
    assert R.fast_path_ok(ok)
    assert not R.fast_path_ok(R.MatchSpec(bots=bots, seed=1, hands=1, engine="2027"))
    assert not R.fast_path_ok(R.MatchSpec(bots=bots, seed=1, hands=1, shim=False))
    assert not R.fast_path_ok(R.MatchSpec(bots=[str(S2 / "pool" / "candidates" / "x")] * 2, seed=1, hands=1))


def test_default_path_choice_in_run_one(tmp_path, monkeypatch):
    seen = []

    def fake(spec, run_dir, mode, timeout_s, worker_mode=None):
        seen.append((mode, worker_mode))
        return {"mode": mode}

    monkeypatch.setattr(R, "_run_one", fake)
    spec = R.MatchSpec(bots=[str(S2 / "bots" / "shark")] * 2, seed=1, hands=1)
    monkeypatch.delenv("BENCH_FAST", raising=False)
    assert R.run_one(spec, tmp_path, "subprocess", 5.0)["runner_path"] == "inproc"
    monkeypatch.setenv("BENCH_FAST", "0")
    assert R.run_one(spec, tmp_path, "subprocess", 5.0)["runner_path"] == "subprocess"
    monkeypatch.delenv("BENCH_FAST")
    e27 = R.MatchSpec(bots=[str(S2 / "bots" / "shark")] * 2, seed=1, hands=1, engine="2027")
    assert R.run_one(e27, tmp_path, "subprocess", 5.0)["runner_path"] == "subprocess"
    assert R.run_one(spec, tmp_path, "docker", 5.0)["runner_path"] == "docker"
    assert seen == [("subprocess", "inproc"), ("subprocess", None), ("subprocess", None), ("docker", None)]
