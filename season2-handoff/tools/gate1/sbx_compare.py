"""Sandbox equivalence: g1_sbx_ev2g_<family> (bench docker mode) vs g1_sub_ev2g_<family> (subprocess), per-hand net of every seat, matched by (scenario, seed, rot).
  .venv/bin/python -m tools.gate1.sbx_compare"""
import json, os, sys
S2 = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
def load(rid):
    p = os.path.join(S2, "results/runs", rid, "matches.jsonl")
    if not os.path.exists(p): p = os.path.join(S2, "results/gate1/backup", rid + ".jsonl")
    d = {}
    for l in open(p):
        r = json.loads(l)
        if r["status"] == "ok":
            t = r["spec"]["tag"]; d[(t["scenario"], t["seed"], t["rot"])] = r
    return d
tot = same = 0
for fam in ("house", "ghost"):
    try: sb, su = load("g1_sbx_ev2g_" + fam), load("g1_sub_ev2g_" + fam)
    except FileNotFoundError: print(fam, "PENDING"); continue
    n = s = 0; bad = []; hh = 0; herr = 0
    for k, r in sb.items():
        u = su[k]; n += 1
        ok = [r["spec"]["ids"] == u["spec"]["ids"]] and r["per_hand_net"] == u["per_hand_net"]
        s += int(ok); herr += len(r["bot_errors"].get("hero", []))
        if not ok:
            bad.append(k); 
            hands = [i for i in range(len(r["per_hand_net"]["hero"])) if any(r["per_hand_net"][b][i] != u["per_hand_net"][b][i] for b in r["per_hand_net"])]
            print("  differs", k, "first differing hand", hands[:1], "hero final", r["chip_delta"]["hero"], u["chip_delta"]["hero"])
    print("%s: %d of %d matches identical (per-hand net, all six seats); hero errors in docker %d; docker matches with counters %d" % (fam, s, n, herr, sum(1 for r in sb.values() if (r.get("dbg") or {}).get("hero", {}).get("dbg_replies"))))
    tot += n; same += s
print("TOTAL %d of %d" % (same, tot))
