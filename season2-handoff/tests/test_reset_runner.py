"""Reset-stack runner tests. Run under nice: nice -n 19 .venv/bin/python -m pytest tests/test_reset_runner.py -q  (<= 2 matches at once)."""
import gzip, json, os, shutil, sys
from pathlib import Path
import pytest
S2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(S2))
from bench.runner import MatchSpec, run_specs
from bench.reset_runner import run_specs_reset

REF = ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]
HERO = str(S2 / "bots" / "mathematician")


def six(rot, seed, hands, hero=None):
    opp = [str(S2 / "bots" / n) for n in REF[:5]]
    ids = ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]
    hero = hero or str(S2 / "bots" / "skantbot8")
    return MatchSpec(bots=opp[:rot] + [hero] + opp[rot:], ids=ids[:rot] + ["hero"] + ids[rot:], seed=seed, hands=hands, match_id="rt_s%d_r%d" % (seed, rot))


def test_reset_off_equals_standard():
    specs = [six(r, 1601, 120) for r in range(6)]
    std = run_specs(specs, run_id="reset_test_std", workers=2, mode="subprocess", progress=False, resume=False)
    off = run_specs_reset(specs, "reset_test_off", reset=False, workers=2, resume=False)
    for s, o in zip(std, off):
        assert s["status"] == o["status"] == "ok"
        assert s["final_stacks"] == o["final_stacks"], (s["spec"]["match_id"], s["final_stacks"], o["final_stacks"])
        assert s["per_hand_net"] == o["per_hand_net"] and s["n_hands_played"] == o["n_hands_played"]


def test_reset_invariants():
    recs = run_specs_reset([six(r, 1602, 400) for r in (0, 3)], "reset_test_on", reset=True, workers=2, resume=False)
    for r in recs:
        assert r["status"] == "ok" and r["n_hands_played"] == 400
        assert r["all_hands_start_10000"] is True          # every hand, every seat (six) starts at 10,000
        assert r["per_hand_zero_sum"] is True
        n = r["n_hands_played"]
        assert all(len(v) == n for v in r["per_hand_net"].values())
        assert all(sum(v[h] for v in r["per_hand_net"].values()) == 0 for h in range(n))
        assert sum(r["chip_delta"].values()) == 0


def test_requests_match_schema(tmp_path):
    sys.path.insert(0, str(S2 / "bench" / "contract"))
    from derive_schema import Acc
    rec = tmp_path / "rec"; shutil.copytree(S2 / "bench/contract/recorder_bot", rec, ignore=shutil.ignore_patterns("__pycache__"))
    out = tmp_path / "msgs.jsonl"; (rec / "record_path.txt").write_text(str(out))
    opp = [str(S2 / "bots" / n) for n in REF]
    spec = MatchSpec(bots=opp[:2] + [str(rec)] + opp[2:5], ids=["aggressor", "mathematician", "recorder_bot", "ref_bot_2", "shark", "template"], seed=1603, hands=400, match_id="rt_schema")
    r = run_specs_reset([spec], "reset_test_schema", reset=True, workers=1, resume=False)[0]
    assert r["status"] == "ok"
    msgs = [json.loads(l) for l in out.read_text().splitlines()]
    sch = json.loads((S2 / "bench/contract/schema.json").read_text())["message_types"]
    assert {m["type"] for m in msgs} <= {"action_request", "warmup"}
    reqs = [m for m in msgs if m["type"] == "action_request"]
    assert len(reqs) > 500
    acc = Acc()
    for m in reqs:
        acc.walk(m, "")
    keys = sch["action_request"]["keys"]
    bad = []
    for p, e in acc.paths.items():
        if p == "":
            continue
        if p not in keys: bad.append(("path not in schema", p)); continue
        k = keys[p]
        if not e["types"] <= set(k["types"]): bad.append(("type", p, e["types"], k["types"]))
        if "enum" in k and not e["values"] <= set(k["enum"]): bad.append(("enum", p, e["values"] - set(k["enum"])))
    assert not bad, bad
    # own stack and the cross-hand log arrive; every request in reset mode shows stacks <= 10,000 + nothing above a reset
    assert all(p["stack"] <= 20000 for m in reqs for p in m["players"])
    hn = lambda m: int(m["hand_id"].rsplit("_h", 1)[1])
    assert max(len(m["match_action_log"]) for m in reqs) == 200
    assert any(m["match_action_log"] and m["match_action_log"][0]["hand_num"] < hn(m) for m in reqs)
