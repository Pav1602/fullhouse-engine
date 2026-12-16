"""nr_rest: where does the 'rest' of the benchmark difference (non-firing hands) sit? Split matches by bust status of hero in probe arm / base arm.
Per match: diff = chips(probe) - chips(base); fire = sum of paired delta over firing hands; rest = diff - fire. Reported per 100 hands over 72 matches."""
import sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nr_common as C, nr_part1 as P1
H = 400
base_by = {(r["spec"]["tag"]["seed"], r["spec"]["tag"]["rot"]): r for r in C.base_arm() if r["status"] == "ok"}
print("| probe | bust status (probe/base) | matches | diff | firing delta | rest |\n|---|---|---|---|---|---|")
for pr in ("squeeze", "stab", "value_big"):
    rows, ms, recs, _ = P1.enrich(pr, base_by)
    fire = defaultdict(float)
    for r in rows:
        fire[(r["seed"], r["rot"])] += r["delta"]
    g = defaultdict(lambda: [0, 0.0, 0.0])
    for k, rec in recs.items():
        pb = rec["final_stacks"].get("hero", 0) == 0
        bb = base_by[k]["final_stacks"].get("hero", 0) == 0
        d = rec["chip_delta"]["hero"] - base_by[k]["chip_delta"]["hero"]
        x = g[("bust" if pb else "alive") + "/" + ("bust" if bb else "alive")]
        x[0] += 1; x[1] += d; x[2] += fire[k]
    for k, (n, d, f) in sorted(g.items()):
        print("| %s | %s | %d | %+.1f | %+.1f | %+.1f |" % (pr, k, n, d / (72 * H), f / (72 * H), (d - f) / (72 * H)))
