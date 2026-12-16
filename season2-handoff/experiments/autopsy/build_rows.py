"""Turn results/autopsy/raw/*.json into analysis rows (results/autopsy/rows.pkl): hero hands, match timelines, opponent busts."""
import json, pickle, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from lib import *

hero_rows, match_rows, bust_rows = [], [], []
for f in sorted(RAW.glob("*.json")):
    m = json.load(open(f))
    tag = m["tag"]; hero = m["hero"]; scen = tag["scenario"]
    stack = 10000; stacks_by_hand = []; first3 = None; alive_ct = []
    for h in m["hands"]:
        p = parse_hand(m, h)
        n = p["n"]; ids = p["ids"]
        if first3 is None and n <= 3:
            first3 = h["n"]
        alive_ct.append(n)
        # opponent busts (any bot except hero) in this hand
        for b in ids:
            if b != hero and p["final"][b] == 0:
                gains = {x: p["net"][x] for x in ids if p["net"][x] > 0}
                tot = sum(gains.values())
                hs = p["seat_of"].get(hero)
                hero_in = hero in ids and not p["folded_final"][hs]
                vol = hero in ids and p["inv"][hs] > 0
                bust_rows.append({"scen": scen, "seed": tag["seed"], "mid": m["match_id"], "hand": h["n"], "bot": b, "type": opp_type(b),
                                  "S": p["start"][b], "np": n, "hero_alive": hero in ids, "hero_in": hero_in,
                                  "hero_gain": gains.get(hero, 0), "gain_tot": tot, "gains": gains, "allin": p["allin"],
                                  "end_street": p["end_street"], "showdown": p["showdown"], "pot": p["pot"],
                                  "hero_net": p["net"].get(hero, 0), "hero_start": p["start"].get(hero, 0)})
        if hero not in ids:
            continue
        hs = p["seat_of"][hero]
        start = p["start"][hero]; net = p["net"][hero]
        hero_acts = [a for a in p["acts"] if a["seat"] == hs]
        vol = sum(a["chips"] for a in hero_acts)
        if vol == 0:
            role = "blind-only"
        elif p["last_agg"] == hs:
            role = "aggressor"
        else:
            role = "caller"
        folded_end = p["folded_final"][hs]
        # outcome kind
        if net > 0 or (net == 0 and not folded_end):
            pass
        row = {"scen": scen, "seed": tag["seed"], "rot": tag["rot"], "mid": m["match_id"], "hand": h["n"], "np": n,
               "start": start, "net": net, "pot": p["pot"], "allin": p["allin"], "end_street": p["end_street"],
               "showdown": p["showdown"], "role": role, "hero_folded": folded_end, "vol": vol,
               "hole": p["hole"][hero], "board5": p["board5"], "inv": p["inv"][hs]}
        row["hcls"] = preflop_class(row["hole"])
        row["fatal"] = net <= -0.5 * start
        row["bigwin"] = net >= 5000
        # last chips moment for hero
        last = None
        for a in hero_acts:
            if a["chips"] > 0:
                last = a
        if last is None:
            # chips only from blinds (short-stack blind all-in) -> moment is the start of the hand
            row["moment"] = {"i": -1, "street": "preflop", "role": "blind", "chips": min(start, 100), "pot_after": None}
        else:
            row["moment"] = last
        mo = row["moment"]
        live = [not x for x in [False] * n]
        # live opponents at the moment, and those who stay to the end
        folded_before = set(); folded_after = set()
        for a in p["acts"]:
            if a["kind"] == "fold":
                (folded_before if a["i"] < mo["i"] else folded_after).add(a["seat"])
        opps_live = [s for s in range(n) if s != hs and s not in folded_before]
        contend = [s for s in opps_live if s not in folded_after] or opps_live
        row["opp_ids"] = [ids[s] for s in contend]
        row["opp_live_ids"] = [ids[s] for s in opps_live]
        row["opp_hole"] = [p["hole"][ids[s]] for s in contend]
        row["opp_types"] = [opp_type(ids[s]) for s in contend]
        row["mo_board"] = p["board5"][:NBOARD[mo["street"]]]
        row["need_eq"] = bool(row["fatal"] or row["bigwin"] or (p["allin"] and p["showdown"]) or (p["showdown"] and not folded_end and vol > 0 and mo["street"] != "preflop"))
        row["n_live_end"] = n - sum(p["folded_final"])
        row["contested"] = sum(min(x, p["inv"][hs]) for x in p["inv"])
        row["opp_inv_max"] = max(x for i, x in enumerate(p["inv"]) if i != hs)
        others = sorted((b for b in ids if b != hero), key=lambda b: p["net"][b])
        row["payer"] = others[0] if others and p["net"][others[0]] < 0 else None       # opponent that lost most
        row["top_winner"] = max((b for b in ids if b != hero), key=lambda b: p["net"][b], default=None)
        row["winners"] = [w["bot_id"] for w in m["hands"][h["n"]]["winners"]] if False else [w["bot_id"] for w in h["winners"]]
        if h["showdown"] and (row["fatal"] or row["bigwin"] or row["need_eq"]):
            row["hero_cat"] = made_label(row["hole"], p["board5"])
            row["opp_cat"] = {b: made_label(p["hole"][b], p["board5"]) for b in ids if b != hero and not p["folded_final"][p["seat_of"][b]]}
            row["opp_hole_all"] = {b: p["hole"][b] for b in ids if b != hero and not p["folded_final"][p["seat_of"][b]]}
        # pot odds if hero's last chips were a call
        if mo.get("role") == "call" and mo.get("pot_after"):
            row["req_eq"] = mo["chips"] / mo["pot_after"]
        # stack depth in BB at the moment (start of hand)
        row["depth_bb"] = start / BB
        hero_rows.append(row)
        stack += net
        stacks_by_hand.append(stack)
    fin = m["final_stacks"]
    match_rows.append({"scen": scen, "seed": tag["seed"], "rot": tag["rot"], "mid": m["match_id"], "n_hands": m["n_hands"],
                       "hero_stack_after": stacks_by_hand, "first3": first3, "alive_ct": alive_ct,
                       "hero_final": fin[hero], "top": fin[hero] == max(fin.values()) and fin[hero] > 0,
                       "others_final": {b: v for b, v in fin.items() if b != hero}, "hero_bust": fin[hero] == 0,
                       "bust_hand": (len(stacks_by_hand) if fin[hero] == 0 else None)})
pickle.dump({"hero": hero_rows, "match": match_rows, "bust": bust_rows}, open(S2 / "results/autopsy/rows.pkl", "wb"))
print(len(hero_rows), "hero hands", len(match_rows), "matches", len(bust_rows), "opp busts",
      sum(r["fatal"] for r in hero_rows), "fatal", sum(r["bigwin"] for r in hero_rows), "bigwin", sum(r["need_eq"] for r in hero_rows), "need eq")
