"""Survival-rule worker: re-runs ONE stored match spec exactly as bench/runner.py:_worker does (subprocess mode, shim) and dumps
compact per-hand event records plus ALL of the hero's action_request states (full, incl. match_action_log, so the bot can be replayed faithfully) and replies.
Usage: worker.py SPEC_JSON OUT_JSON.GZ.  Wraps BotProcess.act from outside; bench/, sandbox/, s9/, bots/ are not edited."""
import gzip, json, os, shutil, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
os.environ["USE_DOCKER"] = "false"
from bench.runner import MatchSpec, STARTING_STACK
from bench.seedshim import make_shim
import sandbox.match as M

spec = MatchSpec(**json.loads(Path(sys.argv[1]).read_text()))
out_path = Path(sys.argv[2])
hero = spec.tag["hero"]
buf = {}
orig = M.BotProcess.act
def act(self, state):
    r = orig(self, state)
    if self.bot_id == hero and state.get("type") == "action_request":
        s = dict(state)
        buf.setdefault(state["hand_id"], []).append([s, {k: v for k, v in r.items() if k != "_dbg"} if isinstance(r, dict) else r])
    return r
M.BotProcess.act = act
tmp = out_path.parent / ("tmp_" + spec.match_id + "_" + str(os.getpid()))
shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
try:
    paths = {}
    for bid, bdir in zip(spec.ids, spec.bots):
        paths[bid] = str(make_shim(bdir, bid, spec.seed, tmp)) if spec.shim else bdir
    res = M.run_match(spec.match_id, paths, n_hands=spec.hands, seed=spec.seed)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
prev = {b: STARTING_STACK for b in spec.ids}
hands, per_hand = [], {b: [] for b in spec.ids}
hs_out = {}
for h in res["hands"]:
    fs = h["final_stacks"]; start = dict(prev)
    for b in spec.ids:
        if b in fs:
            per_hand[b].append(fs[b] - prev[b]); prev[b] = fs[b]
        else:
            per_hand[b].append(0)
    alive = list(fs.keys())
    ev = []
    for e in h["events"]:
        if e["type"] == "action":
            ev.append(["a", e["seat"], e["street"], e["action"], e["amount"], e["pot_after"], e["stack_after"]])
        elif e["type"] == "blind":
            ev.append(["b", e["seat"], e["street"], e["action"], e["amount"]])
        elif e["type"] == "street_start":
            ev.append(["s", e["street"], e["community_cards"]])
    hands.append({"n": h["hand_num"], "alive": alive, "start": {b: start[b] for b in alive}, "final": fs, "pot": h["pot"],
                  "street": h["street"], "showdown": h["showdown"], "board": h["community_cards"], "winners": h["winners"], "ev": ev})
    if hero in fs:
        hs_out[h["hand_id"]] = buf.get(h["hand_id"], [])
out = {"match_id": spec.match_id, "ids": spec.ids, "hero": hero, "seed": spec.seed, "tag": spec.tag, "final_stacks": res["final_stacks"],
       "per_hand_net": per_hand, "n_hands": res["n_hands"], "bot_errors": res["bot_errors"], "hands": hands, "hero_states": hs_out}
with gzip.open(out_path, "wt") as f:
    json.dump(out, f)
