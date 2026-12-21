"""Step 1: does each re-run reproduce the baseline final chip counts (and per-hand nets) exactly? Also parser invariants."""
import json, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from lib import *
base = {}
for line in open(S2 / "results/runs/base400/matches.jsonl"):
    r = json.loads(line)
    base[r["spec"]["match_id"]] = r
files = sorted(RAW.glob("*.json"))
ok_final = ok_hand = bad = 0; bad_ids = []; inv_ok = inv_bad = 0; ver_bad = 0; ver_n = 0
for f in files:
    m = json.load(open(f))
    b = base[m["match_id"]]
    fin = m["final_stacks"] == b["final_stacks"]
    ph = m["per_hand_net"] == b["per_hand_net"]
    ok_final += fin; ok_hand += ph
    if not (fin and ph): bad += 1; bad_ids.append(m["match_id"])
    for h in m["hands"]:
        p = parse_hand(m, h)
        # invested == pot, and net == -inv + won
        won = {w["bot_id"]: 0 for w in h["winners"]}
        for w in h["winners"]: won[w["bot_id"]] += w["amount"]
        good = sum(p["inv"]) == h["pot"] and all(p["net"][b_] == won.get(b_, 0) - p["inv"][p["seat_of"][b_]] for b_ in p["ids"])
        inv_ok += good; inv_bad += (not good)
        if h["showdown"]:
            ver_n += 1
            for b_, cards in h["revealed"].items():
                if sorted(cards) != sorted(p["hole"][b_]): ver_bad += 1
            if h["board"] != p["board5"]: ver_bad += 1
res = {"matches": len(files), "final_stacks_identical": ok_final, "per_hand_net_identical": ok_hand, "mismatch": bad_ids[:10],
       "hands_invariant_ok": inv_ok, "hands_invariant_bad": inv_bad, "showdowns_checked": ver_n, "showdown_card_mismatch": ver_bad}
print(json.dumps(res, indent=1))
(S2 / "results/autopsy/repro_check.json").write_text(json.dumps(res, indent=1))
