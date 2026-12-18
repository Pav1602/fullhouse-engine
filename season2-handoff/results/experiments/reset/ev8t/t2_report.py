"""T2: reset-mode debug-twin matches (results/runs/ev8t_t2_<build>, rival seeds 1501-1502, six rotations) with the standard-mode figures from T1 (results/runs/ev8t_t1_<build>, seeds 501-504)."""
import json, statistics as st
from pathlib import Path
S2 = Path(__file__).resolve().parents[4]
RULES = [("steal", ["ev_steal", "evs.fired", "evs.first_in"]), ("light re-raise", ["ev_reraise", "ev.fired"]), ("re-raise back", ["ev_rr4", "ev4.fired", "ev4.trig"]),
         ("hold", ["ev_hold", "hold.fired", "hold.trig"]), ("re-raise answer", ["ev_def3", "def3.trig"]), ("calibrated-equity veto", ["eq_cal", "eqc.changed", "eqc.trig", "eqc.view_bad"])]
def load(p): return [json.loads(l) for l in open(S2 / "results/runs" / p / "matches.jsonl")]
def cnt(r): return r["dbg"]["hero"]["counts"]
def opp_obs(r):
    c = cnt(r); v = [x for k, x in c.items() if k.startswith("live.opp.") and not k.startswith("live.opp_") and k != "live.opp.hero"]
    return v
out = {}
for b in ("ev8b_debug", "ev8t_debug"):
    R, S = load("ev8t_t2_" + b), load("ev8t_t1_" + b)
    o = {"reset_matches": len(R), "std_matches": len(S), "bot_errors": sum(1 for r in R if any(r["bot_errors"].values()))}
    sk = [cnt(r).get("live.hands_flagged", 0) for r in R]
    o["reset_hands_skipped_per_match"] = {"mean": st.fmean(sk), "min": min(sk), "max": max(sk), "all": sk}
    o["reset_skip_reasons_total"] = {k: sum(cnt(r).get(k, 0) for r in R) for k in sorted({k for r in R for k in cnt(r) if k.startswith("live.hand_skip.")})}
    o["reset_hands_tracked_mean"] = st.fmean(cnt(r).get("live.hands_tracked", 0) for r in R)
    o["reset_reanchor_per_match"] = st.fmean(cnt(r).get("live.reanchor", 0) for r in R)
    o["std_hands_skipped_per_match_mean"] = st.fmean(cnt(r).get("live.hands_flagged", 0) for r in S)
    o["std_hands_tracked_mean"] = st.fmean(cnt(r).get("live.hands_tracked", 0) for r in S)
    for tag, X in (("reset", R), ("std", S)):
        per_opp = [x for r in X for x in opp_obs(r)]
        o[tag + "_obs_per_opponent_per_match_mean"] = st.fmean(per_opp)
        o[tag + "_obs_per_opponent_min"] = min(per_opp)
        o[tag + "_opponents_with_ge100_obs_per_match"] = st.fmean(cnt(r).get("live.opp_ge100", 0) for r in X)
        o[tag + "_rules_per_match"] = {name: {k: round(st.fmean(cnt(r).get(k, 0) for r in X), 2) for k in ks} for name, ks in RULES}
    out[b] = o
print(json.dumps(out, indent=1)); (Path(__file__).parent / "t2_report.json").write_text(json.dumps(out, indent=1))
