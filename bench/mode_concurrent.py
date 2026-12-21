"""Docker vs docker-pool timing under the SAME load: both runs go at the same time, one worker each (so 2 parallel
matches), same specs. Container-mode timing on this shared machine drifts by 5x within minutes, so only
simultaneous runs can be compared."""
import json
import threading
import sys
from .runner import MatchSpec, run_specs
from . import S2_ROOT

B = S2_ROOT / "bots"
bots = [str(B / n) for n in ("aggressor", "mathematician", "ref_bot_2", "shark", "template", "skantbot8")]
N = int(sys.argv[1]) if len(sys.argv) > 1 else 8
HANDS = int(sys.argv[2]) if len(sys.argv) > 2 else 100
specs = [MatchSpec(bots=bots[s % 6:] + bots[:s % 6], seed=200 + s, hands=HANDS, match_id="cc%d" % s) for s in range(N)]
res = {}
def go(mode, rid):
    res[mode] = run_specs(specs, run_id=rid, workers=1, mode=mode, progress=False, resume=False, timeout_s=3600)
ts = [threading.Thread(target=go, args=("docker", "cmp_docker")), threading.Thread(target=go, args=("docker-pool", "cmp_docker_pool"))]
[t.start() for t in ts]; [t.join() for t in ts]
out = {}
for mode, rs in res.items():
    ok = [r for r in rs if r["status"] == "ok"]
    st = [r for r in ok if r.get("seq_in_worker", 2) > 1]
    o = {"ok": len(ok), "mean_wall_s_all": sum(r["wall_s"] for r in ok) / len(ok), "hands_per_s_all": sum(r["n_hands_played"] for r in ok) / sum(r["wall_s"] for r in ok)}
    if mode == "docker-pool":
        o["first_match_wall_s"] = [r["wall_s"] for r in ok if r["seq_in_worker"] == 1]
        o["steady_mean_wall_s"] = sum(r["wall_s"] for r in st) / len(st)
        o["steady_hands_per_s"] = sum(r["n_hands_played"] for r in st) / sum(r["wall_s"] for r in st)
        for k in ("acquire_s", "match_s", "release_s"):
            o["steady_mean_" + k] = sum(r[k] for r in st) / len(st)
    out[mode] = o
same = [a["per_hand_net"] for a in res["docker"]] == [a["per_hand_net"] for a in res["docker-pool"]]
out["identical_per_hand"] = same
print(json.dumps(out, indent=1))
