"""T1 matches: decision-for-decision diff of hero replies (dec_ev8b_debug vs dec_ev8t_debug) and the standard-mode skip counters per match."""
import json
from pathlib import Path
H = Path(__file__).parent
n = d = 0; kinds = {}
for f in sorted((H / "dec_ev8b_debug").glob("*.jsonl")):
    a = f.read_text().splitlines(); b = (H / "dec_ev8t_debug" / f.name).read_text().splitlines()
    assert len(a) == len(b), (f.name, len(a), len(b))
    for x, y in zip(a, b):
        n += 1
        if x != y: d += 1; k = "%s->%s" % (json.loads(x)[3], json.loads(y)[3]); kinds[k] = kinds.get(k, 0) + 1
out = {"decisions": n, "differing": d, "kinds": kinds}
for b in ("ev8b_debug", "ev8t_debug"):
    rs = [json.loads(l) for l in open(H.parents[2] / "runs" / ("ev8t_t1_" + b) / "matches.jsonl")]
    c = [r["dbg"]["hero"]["counts"] for r in rs]
    out[b] = {"matches": len(rs), "bot_errors": sum(1 for r in rs if any(r["bot_errors"].values())),
              "skip_self_check_per_match": [x.get("live.hand_skip.self_check", 0) for x in c],
              "hands_flagged_per_match_mean": sum(x.get("live.hands_flagged", 0) for x in c) / len(c),
              "reanchor_total": sum(x.get("live.reanchor", 0) for x in c),
              "hands_tracked_mean": sum(x.get("live.hands_tracked", 0) for x in c) / len(c),
              "chip_delta_hero": [r["chip_delta"]["hero"] for r in rs]}
out["same_chip_delta"] = out["ev8b_debug"]["chip_delta_hero"] == out["ev8t_debug"]["chip_delta_hero"]
print(json.dumps(out, indent=1)); (H / "t1_matches.json").write_text(json.dumps(out, indent=1))
