"""Gate 2 G2-6 evidence for ev_lvkeys: replies that differ on the stored-decision replay set (results/s9_equiv/records.jsonl.gz) between <build> and the same flags with ev_lvkeys=off.
Copy of results/experiments/ev8/lvkeys_replay.py with the build as an argument and the flags read from the build.  python -m tools.gate2.lvkeys_replay_g2 BUILD_FOLDER"""
import sys, tempfile, json
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "tests"))
from tools.gate2.gate2_report import flags_of
import test_ev_corrections as T
build = Path(sys.argv[1]).resolve()
T.BUILD = Path(tempfile.mkdtemp())
F = flags_of(build)
on = build / "bot.py"
off = T._write(T.BUILD / "off", live_model=True, tracker=True, flags=dict(F, ev_lvkeys="off"))
by, mids = T._records()
n = d = 0
for m in mids:
    a = T._replay((m, by[m], on))[1]; b = T._replay((m, by[m], off))[1]
    assert len(a) == len(b)
    for x, y in zip(a, b): n += 1; d += x != y
print("requests", n, "differ", d)
out = S2 / "results/gate2" / build.name
out.mkdir(parents=True, exist_ok=True)
(out / "lvkeys_replay.json").write_text(json.dumps({"differ": d}))
(out / "lvkeys_replay_full.json").write_text(json.dumps({"requests": n, "differ": d, "on": "frozen/" + build.name, "off": "same flags, ev_lvkeys=off"}))
