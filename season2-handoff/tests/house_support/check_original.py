"""Fidelity test, side B. Runs the ORGANISERS' original agents (fhr3.tournament.agents.build_agent,
imported from an unmodified git export of the pinned commit) on the recorded states and compares the
action with the adapter's reply. Usage: check_original.py EXPORT_SRC_DIR POOL_JSON RECORDS.jsonl OUT.json
"""
import json
import sys

src, pool_json, rec_path, out_path = sys.argv[1:5]
sys.path.insert(0, src)
import fhr3                                                     # noqa: E402
assert fhr3.__file__.startswith(src), fhr3.__file__
from fhr3.agents import AgentSpec                               # noqa: E402
from fhr3.games.base import ActionKind, ActionRecord, LegalActions, Observation   # noqa: E402
from fhr3.rng import DecisionRNG                                # noqa: E402
from fhr3.tournament.agents import build_agent                  # noqa: E402

pool = {b["bot_id"]: b for b in json.load(open(pool_json))["bots"]}
agents = {}
n = mism = 0
kinds, mism_rows = {}, []
for line in open(rec_path):
    r = json.loads(line)
    aid = r["agent_id"]
    if aid not in agents:
        b = pool[aid]
        agents[aid] = build_agent(AgentSpec(b["bot_id"], b["kind"], b["params"]))
        assert agents[aid].version == b["version"]
    o, lg = r["obs"], r["legal"]
    obs = Observation(
        variant="nlhe", seat=o["seat"], player_count=o["k"], street=o["street"], hole_cards=tuple(o["hole"]),
        board=tuple(o["board"]), stacks=tuple(o["stacks"]), bets=tuple(o["bets"]), pot=o["pot"],
        active=tuple(o["active"]), starting_stacks=tuple(s + b for s, b in zip(o["stacks"], o["bets"])),
        bb_chips=100,
        history=tuple(ActionRecord(s, stg, ActionKind(k), a) for s, stg, k, a in o["history"]))
    legal = LegalActions(lg["can_fold"], True, lg["call_amount"], lg["raise_min"], lg["raise_max"])
    act = agents[aid].act(obs, legal, DecisionRNG("fhr3-house-decision", r["seed"], r["hand_id"], r["ordinal"]))
    assert legal.contains(act), (act, legal)
    if act.kind is ActionKind.FOLD:
        exp = {"action": "fold"}
    elif act.kind is ActionKind.CHECK_CALL:
        exp = {"action": "call" if r["owed"] > 0 else "check"}
    elif act.amount >= legal.raise_max:
        exp = {"action": "all_in"}
    else:
        exp = {"action": "raise", "amount": act.amount}
    n += 1
    key = (o["street"], exp["action"])
    kinds[str(key)] = kinds.get(str(key), 0) + 1
    if exp != r["reply"]:
        mism += 1
        if len(mism_rows) < 10:
            mism_rows.append({"agent": aid, "hand": r["hand_id"], "expected": exp, "adapter": r["reply"], "obs": o, "legal": lg})
summary = {"decisions": n, "mismatches": mism, "agents_covered": len(agents), "by_street_action": kinds,
           "by_players": {}, "first_mismatches": mism_rows}
for line in open(rec_path):
    k = json.loads(line)["n_alive"]
    summary["by_players"][str(k)] = summary["by_players"].get(str(k), 0) + 1
json.dump(summary, open(out_path, "w"), indent=1)
print(json.dumps({"decisions": n, "mismatches": mism}))
