import json, sys, statistics
from collections import defaultdict
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(S2))
from bench.scorecard import boot
acc = defaultdict(list); err = defaultdict(int); nm = 0; bad = 0
for l in open(S2 / "results/runs/fp3/matches.jsonl"):
    r = json.loads(l)
    if r["status"] != "ok": bad += 1; continue
    nm += 1; assert sum(r["chip_delta"].values()) == 0
    for b, c in r["chip_delta"].items(): acc[b].append(c / 400)
    for b, v in r["bot_errors"].items(): err[b] += len(v)
rk = sorted(acc, key=lambda b: -statistics.fmean(acc[b]))
L = ["| rank | bot | matches | mean BB/100 [95% over matches] | busts | errors |", "|---|---|---|---|---|---|"]
for i, b in enumerate(rk, 1):
    t = boot(acc[b]); L.append("| %d | %s | %d | %+.1f [%+.1f, %+.1f] | %d | %d |" % (i, b, len(acc[b]), t[0], t[1], t[2], sum(1 for x in acc[b] if x <= -24.99), err[b]))
L.append("matches ok %d, failed %d" % (nm, bad)); print("\n".join(L)); Path(__file__).with_name("part3_report.md").write_text("\n".join(L) + "\n")
json.dump(rk, open(Path(__file__).with_name("part3_rank.json"), "w"))
