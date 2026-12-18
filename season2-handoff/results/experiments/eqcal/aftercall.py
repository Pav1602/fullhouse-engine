"""What happened after ev9b's added calls (first added call of each hand), from c1real.py --suffix ev9bd_y (the same 94 rival matches).
Groups: hero folded on a later street; reached showdown (won / lost); won without showdown (everyone else folded later).
  .venv/bin/python results/experiments/eqcal/aftercall.py      -> aftercall.json and a printed table (BB = chips / 100)"""
import collections, json
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
p = S2 / "results/runs/ev8_rival_ev9bd_y/matches.jsonl"
g = collections.defaultdict(list)
bad = chk = 0
for l in p.read_text().splitlines():
    r = json.loads(l)
    if r.get("status") != "ok" or any(v for v in (r.get("bot_errors") or {}).values()):
        continue
    seen = set()
    for a in r.get("added", []):
        if a["hand"] in seen or a["net"] is None:
            continue
        seen.add(a["hand"])
        x = a.get("after") or {}
        if not x or x.get("bad_index"):
            bad += 1
            continue
        chk += x.get("call_action") in ("call", "all_in")
        k = "folded later" if x["folded_later"] else ("showdown won" if x["showdown"] and x["won"] else ("showdown lost" if x["showdown"] else "won, no showdown"))
        if x["showdown"] and x["won"]:
            pass
        g[k].append(a["net"] / 100.0)
        g["all"].append(a["net"] / 100.0)
        g["street:" + a["street"]].append(a["net"] / 100.0)
N = len(g["all"])
out = {"hands": N, "index_bad": bad, "index_is_call": chk}
for k in ("folded later", "showdown won", "showdown lost", "won, no showdown", "all"):
    v = g[k]
    out[k] = {"n": len(v), "share": round(len(v) / N, 3), "mean_bb": round(sum(v) / max(1, len(v)), 2), "total_bb": round(sum(v), 1)}
sd = out["showdown won"]["n"] + out["showdown lost"]["n"]
out["showdown_share"] = round(sd / N, 3)
out["showdown_win_rate"] = round(out["showdown won"]["n"] / max(1, sd), 3)
json.dump(out, open(Path(__file__).resolve().parent / "aftercall.json", "w"), indent=1)
print(json.dumps(out, indent=1))
