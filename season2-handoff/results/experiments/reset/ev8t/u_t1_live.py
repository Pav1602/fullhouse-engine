"""T1 live for ev8u2_debug (newmatch + anymsg): hero decisions in the standard loop (rival 501-504, 24 matches) against dec_ev8t_debug (T1 of the reanchor work), and in the reset loop (rival 1501, six rotations) against ev8t_debug on the same seeds."""
import json
from pathlib import Path
H = Path(__file__).parent
def cmp(a_dir, b_dir):
    n = d = 0
    for f in sorted(a_dir.glob("*.jsonl")):
        a = f.read_text().splitlines(); b = (b_dir / f.name).read_text().splitlines(); assert len(a) == len(b), f.name
        for x, y in zip(a, b): n += 1; d += x != y
    return n, d
out = {"standard_vs_stored_ev8t_debug": cmp(H / "dec_ev8t_debug", H / "u/dec_std"), "reset_vs_ev8t_debug": cmp(H / "u/dec_reset_ev8t_debug", H / "u/dec_reset_ev8u2_debug")}
rs = [json.loads(l) for l in open(H.parents[2] / "runs/ev8u2_std_ev8u2_debug/matches.jsonl")]
out["standard_self_check_skips"] = sum(r["dbg"]["hero"]["counts"].get("live.hand_skip.self_check", 0) for r in rs); out["bot_errors"] = sum(1 for r in rs if any(r["bot_errors"].values()))
ev = {r["spec"]["match_id"]: r for r in (json.loads(l) for l in open(H.parents[2] / "runs/ev8t_t1_ev8t_debug/matches.jsonl"))}
out["standard_final_stacks_equal"] = all(ev[r["spec"]["match_id"]]["final_stacks"] == r["final_stacks"] for r in rs)
print(json.dumps(out)); (H / "u_t1_live.json").write_text(json.dumps(out, indent=1))
