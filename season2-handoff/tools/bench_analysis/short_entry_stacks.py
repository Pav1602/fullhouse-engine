"""Entry stacks of the base arm when 3 and 2 players are first left (develop tables only, atlas_base, arm B).
Run: .venv/bin/python tools/bench_analysis/short_entry_stacks.py  -> results/experiments/short/entry_stacks.json"""
import json, os, numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
names = json.load(open(os.path.join(ROOT, "results/experiments/atlas/table_names.json")))
out = {k: {"sorted": [], "hero": []} for k in (2, 3)}
for line in open(os.path.join(ROOT, "results/runs/atlas_base/matches.jsonl")):
    d = json.loads(line)
    t = d["spec"]["tag"]
    if d["status"] != "ok" or t["arm"] != "B" or names[t["table"]] == "reference_bots":
        continue
    ids = d["spec"]["ids"]; hero = t["hero"]
    nets = np.array([d["per_hand_net"][i] for i in ids]); n = nets.shape[1]
    stack = 10000 + np.concatenate([np.zeros((len(ids), 1), np.int64), np.cumsum(nets, 1)[:, :-1]], 1)
    nal = (stack > 0).sum(0)
    for k in (2, 3):
        idx = np.where(nal == k)[0]
        if len(idx):
            s = stack[:, idx[0]]
            alive = sorted((int(x) // 100 for x in s if x > 0), reverse=True)
            out[k]["sorted"].append(alive)
            if s[ids.index(hero)] > 0:
                out[k]["hero"].append(int(s[ids.index(hero)]) // 100)
res = {}
for k in (2, 3):
    a = np.array(out[k]["sorted"]); h = np.array(out[k]["hero"])
    res[k] = {"n_matches": len(a), "mean_sorted_stacks_bb": [round(float(x), 1) for x in a.mean(0)],
              "median_sorted_stacks_bb": [float(x) for x in np.median(a, 0)],
              "pct10_pct90_of_biggest": [float(np.percentile(a[:, 0], 10)), float(np.percentile(a[:, 0], 90))],
              "pct10_pct90_of_smallest": [float(np.percentile(a[:, -1], 10)), float(np.percentile(a[:, -1], 90))],
              "hero_n": len(h), "hero_mean_bb": round(float(h.mean()), 1), "hero_median_bb": float(np.median(h)),
              "hero_pct10_pct90": [float(np.percentile(h, 10)), float(np.percentile(h, 90))],
              "share_smallest_below_100bb": round(float((a[:, -1] < 100).mean()), 3)}
json.dump(res, open(os.path.join(ROOT, "results/experiments/short/entry_stacks.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
