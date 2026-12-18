"""Gate 2 number: replies that differ on the stored-decision replay set (results/s9_equiv/records.jsonl.gz, 10,405 requests) between ev8b and the same flags with ev_lvkeys=off.
Run from season2-handoff: .venv/bin/python results/experiments/ev8/lvkeys_replay.py"""
import sys, tempfile, json
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "tests"))
import test_ev_corrections as T
T.BUILD = Path(tempfile.mkdtemp())
F = {"ev_def3": "v2", "ev_hold": "v2", "ev_reraise": "v13p", "ev_rr4": "min:ind:c", "ev_rr4_sq": "on", "ev_steal": "v3", "ev_lvkeys": "on", "guard_can_raise": "on", "stack_from_game": "on", "eq_cal": "veto"}
on = S2 / "results/experiments/ev3/frozen/ev8b/bot.py"
off = T._write(T.BUILD / "off", live_model=True, tracker=True, flags=dict(F, ev_lvkeys="off"))
by, mids = T._records()
n = d = 0
for m in mids:
    a = T._replay((m, by[m], on))[1]; b = T._replay((m, by[m], off))[1]
    assert len(a) == len(b)
    for x, y in zip(a, b): n += 1; d += x != y
print("requests", n, "differ", d)
Path(S2 / "results/gate2/ev8b/lvkeys_replay.json").write_text(json.dumps({"differ": d}))
Path(S2 / "results/gate2/ev8b/lvkeys_replay_full.json").write_text(json.dumps({"requests": n, "differ": d, "on": "frozen/ev8b", "off": "same flags, ev_lvkeys=off"}))
