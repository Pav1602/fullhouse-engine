"""Autopsy worker: re-runs ONE baseline match spec exactly as bench/runner.py:_worker does, and additionally
dumps compact per-hand records (events, stacks, winners) plus the hero's raw action_request states and replies
for hands where the hero lost >= half its hand-start stack (or busted) or won >= 5000.
Usage: worker.py SPEC_JSON OUT_JSON.  Does not modify bench/ or sandbox/ (wraps BotProcess.act from outside)."""
import json, os, shutil, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2))
os.environ["USE_DOCKER"] = "false"
from bench.runner import MatchSpec, STARTING_STACK
from bench.seedshim import make_shim, read_timing
import sandbox.match as M

spec = MatchSpec(**json.loads(Path(sys.argv[1]).read_text()))
out_path = Path(sys.argv[2])
hero = spec.tag["hero"]
buf = {}                       # hand_id -> [(state, reply)] for the hero
orig = M.BotProcess.act
def act(self, state):
    r = orig(self, state)
    if self.bot_id == hero and state.get("type") == "action_request":
        s = {k: v for k, v in state.items() if k != "match_action_log"}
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
keep_states = {}
for h in res["hands"]:
    fs = h["final_stacks"]
    start = dict(prev)
    for b in spec.ids:
        if b in fs:
            per_hand[b].append(fs[b] - prev[b]); prev[b] = fs[b]
        else:
            per_hand[b].append(0)
    alive = list(fs.keys())          # seat order
    ev = []
    for e in h["events"]:
        if e["type"] == "action":
            ev.append(["a", e["seat"], e["street"], e["action"], e["amount"], e["pot_after"], e["stack_after"]])
        elif e["type"] == "blind":
            ev.append(["b", e["seat"], e["street"], e["action"], e["amount"]])
        elif e["type"] == "street_start":
            ev.append(["s", e["street"], e["community_cards"]])
    hands.append({"n": h["hand_num"], "alive": alive, "start": {b: start[b] for b in alive}, "final": fs,
                  "pot": h["pot"], "street": h["street"], "showdown": h["showdown"], "board": h["community_cards"],
                  "winners": h["winners"], "revealed": h["revealed_cards"], "strength": h["hand_strengths"], "ev": ev})
    d = fs.get(hero, start[hero]) - start[hero]
    if hero in fs and (d <= -0.5 * start[hero] or fs[hero] == 0 or d >= 5000):
        keep_states[h["hand_id"]] = buf.get(h["hand_id"], [])
out = {"match_id": spec.match_id, "ids": spec.ids, "hero": hero, "seed": spec.seed, "tag": spec.tag,
       "final_stacks": res["final_stacks"], "chip_delta": res["chip_delta"], "per_hand_net": per_hand,
       "n_hands": res["n_hands"], "bot_errors": res["bot_errors"], "hands": hands, "hero_states": keep_states}
out_path.write_text(json.dumps(out))
