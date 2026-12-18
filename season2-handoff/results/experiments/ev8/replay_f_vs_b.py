"""ev8f vs ev8b on the 10,405 stored requests: number of differing replies and their kind. .venv/bin/python results/experiments/ev8/replay_d_vs_b.py"""
import sys, tempfile, json
from pathlib import Path
from collections import Counter
S2 = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "tests"))
import test_ev_corrections as T
FR = S2 / "results/experiments/ev3/frozen"
by, mids = T._records(); n = 0; kinds = Counter()
for m in mids:
    a = T._replay((m, by[m], FR / "ev8b/bot.py"))[1]; b = T._replay((m, by[m], FR / "ev8f/bot.py"))[1]
    for s, x, y in zip(by[m], a, b):
        n += 1
        if x != y:
            kinds[(x.get("action"), y.get("action"), "amount" if x.get("amount") != y.get("amount") else "same_amount")] += 1
print("requests", n, "differ", sum(kinds.values())); print(json.dumps({str(k): v for k, v in kinds.items()}, indent=1))
