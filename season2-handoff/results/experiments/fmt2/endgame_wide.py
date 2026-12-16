"""HU 300 BB, all opponent families: BUILD vs BASE paired (same seeds/orders). Usage: endgame_wide.py BUILD [BASE=ev3g]"""
import json, random, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import endgame_run as E
B = sys.argv[1]; BASE = sys.argv[2] if len(sys.argv) > 2 else "ev3g"
ok = {}
for l in (E.OUT / "matches.jsonl").read_text().splitlines():
    r = json.loads(l)
    if r["ok"]: ok[r["key"]] = r
rng = random.Random(11)
def ci(v):
    m = sorted(statistics.mean(rng.choice(v) for _ in v) for _ in range(5000))
    return statistics.mean(v), m[125], m[4875]
def val(o, s, h):
    return statistics.mean(ok["hu300|%s|o%d|s%d|%s" % (o, od, s, h)]["chip_delta"]["hero"] / 200.0 for od in range(2))
def busts(os_, h):
    return sum(ok["hu300|%s|o%d|s%d|%s" % (o, od, s, h)]["final_stacks"]["hero"] == 0 for o in os_ for od in range(2) for s in range(801, 811))
f = lambda t: "%+.1f [%+.0f,%+.0f]" % t
fams = {}
for o, fam in E.FAMILY.items(): fams.setdefault(fam, []).append(o)
def row(name, os_):
    d = ci([statistics.mean(val(o, s, B) - val(o, s, BASE) for o in os_) for s in range(801, 811)])
    print("%-24s diff %s  busts [%d,%d]" % (name, f(d), busts(os_, B), busts(os_, BASE)))
for o in E.FAMILY:
    a = statistics.mean(val(o, s, B) - val(o, s, BASE) for s in range(801, 811))
    if abs(a) > 10: print("  MOVER %-22s %+.1f" % (o, a))
for fam, os_ in fams.items(): row(fam, os_)
row("ALL (%d opp)" % len(E.FAMILY), list(E.FAMILY))
