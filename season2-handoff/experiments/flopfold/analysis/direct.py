"""Hand-matched direct effect of 'call instead of fold' on the flop. For every hand where the base arm folded to a flop bet and the
callflop arm reached the identical decision (same cards, board, pot, bet, stack), take net(callflop) - net(base) for that hand.
Usage: direct.py BASE_LOGDIR CALL_LOGDIR RUN_ID"""
import collections, json, random, statistics as st, sys
from pathlib import Path
from ffcommon import load_records, S
def nets(run, arm):
    o = {}
    for l in open(S / "results/runs" / run / "matches.jsonl"):
        r = json.loads(l); t = r["spec"]["tag"]
        if t["arm"] == arm:
            o[(t["table"], t["seed"], t["rot"])] = r["per_hand_net"]["hero"]
    return o
def bs(vals, n=4000):
    rng = random.Random(7); vals = list(vals)
    m = sorted(st.fmean(vals[rng.randrange(len(vals))] for _ in vals) for _ in range(n))
    return st.fmean(vals), m[int(.025 * n)], m[int(.975 * n) - 1]
B = [r for r in load_records(sys.argv[1]) if r["street"] == "flop" and r["decision"] == "fold"]
C = {(r["table"], r["seed"], r["rot"], r["hand_num"]): r for r in load_records(sys.argv[2]) if r["street"] == "flop"}
NB, NC = nets(sys.argv[3], "base"), nets(sys.argv[3], "callflop")
per = collections.defaultdict(float); n_match = collections.Counter(); same = 0; tot = 0; dd = collections.defaultdict(list)
for r in B:
    k = (r["table"], r["seed"], r["rot"], r["hand_num"]); tot += 1
    c = C.get(k)
    if not c or c["hole"] != r["hole"] or c["board"] != r["board"] or c["pot"] != r["pot"] or c["owed"] != r["owed"] or c["decision"] != "call":
        continue
    same += 1
    d = NC[k[:3]][k[3]] - NB[k[:3]][k[3]]
    per[k[:3]] += d; dd[r["table"]].append(d)
print("flop folds in base:", tot, "matched identical decision in callflop arm:", same)
print("|type|interventions|mean chips per intervention [95% CI]|direct effect BB/100 [95% CI, match bootstrap]|")
tabs = ["neutral", "tight", "loose", "aggressive", "ref"]
for t in tabs + ["ALL"]:
    keys = [k for k in NB if t == "ALL" or k[0] == t]
    v = [per.get(k, 0.0) / 400.0 for k in keys]
    ds = [x for tt in tabs for x in dd[tt]] if t == "ALL" else dd[t]
    print("|%s|%d|%.0f [%.0f, %.0f]|%.1f [%.1f, %.1f]|" % ((t, len(ds)) + bs(ds) + bs(v)))
