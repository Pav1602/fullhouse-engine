"""Throughput of the three modes on the same matches (reads results/runs/cm_*). hands/s per worker =
hands / sum of per-match wall time (each worker runs one match at a time); docker-pool is also given
without each worker's first match (container creation)."""
import json
import sys
from . import S2_ROOT

def load(run):
    return [json.loads(l) for l in open(S2_ROOT / "results" / "runs" / run / "matches.jsonl")]

def main():
    out = {}
    for name, run in (("subprocess", "cm_subprocess"), ("docker", "cm_docker"), ("docker-pool", "cm_docker_pool")):
        recs = [r for r in load(run) if r["status"] == "ok"]
        hands = sum(r["n_hands_played"] for r in recs)
        wall = sum(r["wall_s"] for r in recs)
        o = {"matches": len(recs), "hands": hands, "sum_wall_s": round(wall, 1), "hands_per_s_per_worker": round(hands / wall, 3),
             "mean_match_wall_s": round(wall / len(recs), 1)}
        if name == "docker-pool":
            st = [r for r in recs if r.get("seq_in_worker", 1) > 1]
            first = [r for r in recs if r.get("seq_in_worker", 1) == 1]
            if st:
                o["steady_state_hands_per_s_per_worker"] = round(sum(r["n_hands_played"] for r in st) / sum(r["wall_s"] for r in st), 3)
                o["steady_mean_match_wall_s"] = round(sum(r["wall_s"] for r in st) / len(st), 1)
                o["first_match_per_worker_mean_wall_s"] = round(sum(r["wall_s"] for r in first) / max(1, len(first)), 1)
        out[name] = o
    print(json.dumps(out, indent=1))
    return out

if __name__ == "__main__":
    main()
