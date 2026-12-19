"""State library: 48 states from the stored standard-play ev8b arm on the rival develop field (results/runs/ev8_rival_ev8b, seeds 501-620, clean records, none naming t02/t04/t07/t10).
Cells = players dealt in (6..2) x hero stack at hand start (<50, 50-80, 80-120, 120-200, >200 BB), the cells of phase_split.py, over all hero hands. 48 states allocated in proportion to the
cells' hands (largest remainder); each state from a different match, at a random hero hand of its cell. A state = which seats of the match's lineup are dealt in, their stacks at that hand
rounded to 5 BB (500 chips, minimum 500), the button (hand number mod players dealt in), the lineup (hero in its original seat). Weight = cell share of hero hands / states in the cell,
normalised over cells that got a state. Run: .venv/bin/python results/experiments/statebench/build_states.py"""
import json, random
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
FORB = ("t02", "t04", "t07", "t10")
STK = [("<50", 0, 50), ("50-80", 50, 80), ("80-120", 80, 120), ("120-200", 120, 200), (">200", 200, 1e9)]
def bad(r): return r["status"] != "ok" or any(v for v in (r.get("bot_errors") or {}).values())
def band(s): return next(l for l, lo, hi in STK if lo <= s < hi)
recs = []
for l in open(S2 / "results/runs/ev8_rival_ev8b/matches.jsonl"):
    r = json.loads(l)
    if bad(r) or any(f in json.dumps([r["spec"]["bots"], r["spec"]["ids"]]) for f in FORB): continue
    recs.append(r)
assert len(recs) == 720
cell_hands = defaultdict(list)       # cell -> [(match index, hand, n, stacks dict)]
count = defaultdict(int)
for mi, r in enumerate(recs):
    ids = list(r["per_hand_net"]); st = {b: 10000 for b in ids}
    for h in range(len(r["per_hand_net"]["hero"])):
        alive = [b for b in ids if st[b] > 0]
        if st["hero"] > 0 and len(alive) >= 2:
            c = (len(alive), band(st["hero"] / 100)); count[c] += 1; cell_hands[c].append((mi, h, dict(st)))
        for b in ids: st[b] += r["per_hand_net"][b][h]
tot = sum(count.values()); K = 48
quota = {c: K * n / tot for c, n in count.items()}
alloc = {c: int(q) for c, q in quota.items()}
for c in sorted(quota, key=lambda c: -(quota[c] - alloc[c]))[:K - sum(alloc.values())]: alloc[c] += 1
rnd = random.Random(20261218); used = set(); states = []
for c in sorted(alloc, key=lambda c: (-c[0], STK.index(next(x for x in STK if x[0] == c[1])))):
    for _ in range(alloc[c]):
        while True:
            mi, h, st = rnd.choice(cell_hands[c])
            if mi not in used: break
        used.add(mi); r = recs[mi]; ids = list(st)
        alive = [i for i, b in enumerate(ids) if st[b] > 0]
        stacks = [max(500, int(round(st[ids[i]] / 500.0)) * 500) for i in alive]
        states.append({"cell": "%d|%s" % c, "n_in": c[0], "band": c[1], "match": r["spec"]["match_id"], "seed501": r["spec"]["seed"], "hand": h, "hero_index": ids.index("hero"),
                       "bots": r["spec"]["bots"], "ids": r["spec"]["ids"], "alive": alive, "stacks": stacks, "button": h % len(alive), "hero_stack_bb": st["hero"] / 100})
covered = sum(count[c] for c in alloc if alloc[c] > 0)
for s in states:
    c = (s["n_in"], s["band"]); s["weight"] = (count[c] / covered) / alloc[c]
for i, s in enumerate(states): s["id"] = i
print("states", len(states), "weights sum", round(sum(s["weight"] for s in states), 6), "covered share of hero hands %.3f" % (covered / tot), "cells with a state", sum(1 for c in alloc if alloc[c]), "of", len(alloc))
for c in sorted(alloc): print(c, "hands %d share %.3f states %d" % (count[c], count[c] / tot, alloc[c]))
(Path(__file__).parent / "states.json").write_text(json.dumps({"source": "results/runs/ev8_rival_ev8b (seeds 501-620)", "covered_share": covered / tot, "states": states}, indent=1))
