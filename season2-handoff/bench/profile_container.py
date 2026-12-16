"""Profile one container match: start-up, per-hand, tear-down (wraps vendored BotProcess from outside)."""
import json, os, sys, time
os.environ["USE_DOCKER"] = "true"
from pathlib import Path
S2 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S2))
from sandbox import match as M

T = {"init": [], "warmup": [], "stop": []}
oi, ow, os_ = M.BotProcess.__init__, M.BotProcess.warmup, M.BotProcess.stop
def i(self, *a, **k):
    t = time.time(); oi(self, *a, **k); T["init"].append(time.time() - t)
def w(self, *a, **k):
    t = time.time(); ow(self, *a, **k); T["warmup"].append(time.time() - t)
def s(self, *a, **k):
    t = time.time(); os_(self, *a, **k); T["stop"].append(time.time() - t)
M.BotProcess.__init__, M.BotProcess.warmup, M.BotProcess.stop = i, w, s
acts = []
oa = M.BotProcess.act
def a(self, st):
    t = time.time(); r = oa(self, st); acts.append(time.time() - t); return r
M.BotProcess.act = a

hands = int(sys.argv[1]) if len(sys.argv) > 1 else 400
names = ["aggressor", "mathematician", "ref_bot_2", "shark", "template", "skantbot8"]
paths = {n: str(S2 / "bots" / n) for n in names}
t0 = time.time()
res = M.run_match("prof", paths, n_hands=hands, seed=1)
tot = time.time() - t0
out = {"total_s": tot, "hands": res["n_hands"], "init_s": T["init"], "warmup_s": T["warmup"], "stop_s": T["stop"],
       "acts": len(acts), "act_mean_ms": 1000 * sum(acts) / max(1, len(acts)), "act_max_ms": 1000 * max(acts or [0])}
out["loop_s"] = tot - sum(T["init"]) - sum(T["warmup"]) - sum(T["stop"])
out["ms_per_hand"] = 1000 * out["loop_s"] / max(1, res["n_hands"])
print(json.dumps(out, indent=1))
