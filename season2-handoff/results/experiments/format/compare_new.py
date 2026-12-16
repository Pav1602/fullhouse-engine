"""Pair a new-arm run with the earlier arm A records (same table, seed, rotation = same spec and decks).  .venv/bin/python compare_new.py V0 sfg|new"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
v, kind = sys.argv[1], sys.argv[2]
def load(run):
    d = {}
    for l in (HERE / "runs" / run / "matches.jsonl").read_text().splitlines():
        r = json.loads(l)
        if r["status"] == "ok":
            d[(r["spec"]["tag"]["arm"], r["spec"]["tag"]["table"], r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"])] = r
    return d
A = load("fmt_%s_main" % v); N = load("fmt_%s_%s" % (v, kind))
arm = "S" if kind == "sfg" else "N"
n = same_hero = same_all = 0; diff = []; fires = 0; fire_m = []
for (a, t, s, r), rec in sorted(N.items()):
    old = A.get(("A", t, s, r))
    if old is None: continue
    n += 1
    h = rec["per_hand_net"]["hero"] == old["per_hand_net"]["hero"]
    al = rec["per_hand_net"] == old["per_hand_net"]
    same_hero += h; same_all += al
    g = rec["dbg"]["hero"]["counts"].get("guard.can_raise", 0)
    fires += g; fire_m += [g] if g else []
    if not al: diff.append((t, s, r, g))
print(v, kind, "paired", n, "identical hero per-hand", same_hero, "identical whole table per-hand", same_all, "guard.can_raise firings", fires, "in matches", len(fire_m))
print("differing matches (table, seed, rot, firings):", diff[:40])
print("differing matches with no firing:", [d for d in diff if d[3] == 0][:40])
