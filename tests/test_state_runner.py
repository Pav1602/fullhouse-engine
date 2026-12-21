"""State-bench runner tests (bench/reset_runner.py: run_match_state). nice -n 19 .venv/bin/python -m pytest tests/test_state_runner.py -q"""
import json, shutil, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_specs
from bench.reset_runner import run_specs_reset

N = ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]


def spec(rot, seed, hands, state=None, hero=None, ids_override=None, mid=None):
    opp = [str(S2 / "bots" / n) for n in N]
    hero = hero or str(S2 / "bots" / "skantbot8")
    return MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=N[:rot] + ["hero"] + N[rot:], seed=seed, hands=hands,
                     match_id=mid or "st_s%d_r%d" % (seed, rot), tag={"state": state} if state else {})


def test_restore_off_equals_standard():
    full = {"alive": list(range(6)), "stacks": [10000] * 6, "button": 0}
    std = run_specs([spec(r, 1801, 120) for r in range(6)], run_id="state_test_std", workers=3, mode="subprocess", progress=False, resume=False)
    off = run_specs_reset([spec(r, 1801, 120, full) for r in range(6)], "state_test_off", reset=False, workers=3, resume=False)
    for a, b in zip(std, off):
        assert a["status"] == b["status"] == "ok"
        assert a["final_stacks"] == b["final_stacks"] and a["per_hand_net"] == b["per_hand_net"] and a["n_hands_played"] == b["n_hands_played"]


def test_state_restored_every_hand_and_zero_sum():
    st = {"alive": [0, 2, 5], "stacks": [3000, 25000, 11500], "button": 2}
    recs = run_specs_reset([spec(r, 1802, 200, st) for r in (0, 2, 5)], "state_test_on", reset=True, workers=3, resume=False)
    for r in recs:
        assert r["status"] == "ok" and r["n_hands_played"] == 200 and not any(r["bot_errors"].values())
        ids = r["spec"]["ids"]
        dealt = [ids[i] for i in st["alive"]]
        assert set(r["final_stacks"]) == set(ids)
        for b in ids:
            if b not in dealt:
                assert set(r["per_hand_net"][b]) == {0} and r["final_stacks"][b] == 0      # never dealt in
        assert r["per_hand_zero_sum"] is True
        n = r["n_hands_played"]
        assert all(sum(r["per_hand_net"][b][h] for b in ids) == 0 for h in range(n))
        assert sum(r["chip_delta"].values()) == 0
        # nobody eliminated: all three dealt in every hand (a bust would end the hand loop early or shrink the table)
    # start stacks and positions are checked on the raw hands by a direct run below


def test_start_stacks_each_hand_and_button_rotates():
    import os
    os.environ["USE_DOCKER"] = "false"
    import sandbox.match as M
    from bench.reset_runner import run_match_state
    from bench.seedshim import make_shim
    import tempfile
    st = {"alive": [1, 3, 4, 5], "stacks": [2000, 9500, 30000, 500], "button": 3}
    tmp = Path(tempfile.mkdtemp())
    ids = ["a", "b", "c", "d", "e", "f"]
    paths = {b: str(make_shim(str(S2 / "bots" / n), b, 7, tmp)) for b, n in zip(ids, N + ["skantbot8"])}
    res = run_match_state(M, "st_direct", paths, 60, 7, st, restore=True)
    want = {ids[i]: s for i, s in zip(st["alive"], st["stacks"])}
    sbs = []
    for h in res["hands"]:
        assert h["start_stacks"] == want and list(h["start_stacks"]) == [ids[i] for i in st["alive"]]
        assert sum(h["final_stacks"].values()) == sum(want.values())
        sbs.append(next(e["bot_id"] for e in h["events"] if e["type"] == "blind" and e["action"] == "small_blind"))
    assert len(set(sbs)) == 4                       # the button moves: every dealt-in seat posts the small blind
    shutil.rmtree(tmp, ignore_errors=True)


def test_requests_match_schema(tmp_path):
    sys.path.insert(0, str(S2 / "bench" / "contract"))
    from derive_schema import Acc
    rec = tmp_path / "rec"; shutil.copytree(S2 / "bench/contract/recorder_bot", rec, ignore=shutil.ignore_patterns("__pycache__"))
    out = tmp_path / "msgs.jsonl"; (rec / "record_path.txt").write_text(str(out))
    st = {"alive": [0, 2, 3, 5], "stacks": [4000, 15000, 7000, 20000], "button": 1}
    s = spec(2, 1803, 200, st, hero=str(rec), mid="st_schema")
    r = run_specs_reset([s], "state_test_schema", reset=True, workers=1, resume=False)[0]
    assert r["status"] == "ok"
    msgs = [json.loads(l) for l in out.read_text().splitlines()]
    reqs = [m for m in msgs if m["type"] == "action_request"]
    assert len(reqs) > 100 and {m["type"] for m in msgs} <= {"action_request", "warmup"}
    keys = json.loads((S2 / "bench/contract/schema.json").read_text())["message_types"]["action_request"]["keys"]
    acc = Acc()
    for m in reqs: acc.walk(m, "")
    bad = []
    for p, e in acc.paths.items():
        if p == "": continue
        if p not in keys: bad.append(("path", p)); continue
        k = keys[p]
        if not e["types"] <= set(k["types"]): bad.append(("type", p))
        if "enum" in k and not p.endswith("bot_id") and not e["values"] <= set(k["enum"]): bad.append(("enum", p))   # bot ids are names chosen per match
    assert not bad, bad
    assert all(len(m["players"]) == 4 for m in reqs)                       # only the four dealt in are at the table
    assert all(max(p["stack"] for p in m["players"]) <= 20000 for m in reqs)   # stacks never grow beyond what the state holds in total, reset each hand
    assert max(len(m["match_action_log"]) for m in reqs) == 200
