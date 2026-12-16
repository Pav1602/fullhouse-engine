"""V3 specs: for every real match one of our bots played, the ghosts of the actual opponents in their actual seats and
skantbot8 (bots/skantbot8) in each of our seats, 6 deck seeds per match, hands = the match's n_hands_target.

  .venv/bin/python -m tools.ghostfield.make_v3_specs --profiles profiles --bots-dir bots --out results/experiments/ghostfield/v3_specs.json [--seeds 6]
An opponent without a profile gets the field-average ghost (bots/field_avg).  Two of the real matches had both our bots:
both seats get skantbot8 (the table as it was).
"""
import argparse, json, os, sys
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from tools.ghostfield.common import match_files, OUR_IDS, GHOSTS, OUT



def short(b):
    return "g_" + b.replace("-", "")[:8]


def main(a):
    prof_dir = os.path.join(GHOSTS, a.profiles)
    bots_dir = os.path.join(GHOSTS, a.bots_dir)
    idx = {r["bot_id"] for r in json.load(open(os.path.join(prof_dir, "index.json")))}
    fd = os.path.join(bots_dir, "field_avg")           # written by build_profiles.py
    assert os.path.exists(os.path.join(fd, "bot.py")), "run tools.ghostfield.build_profiles first"
    specs, cover = [], {"matches": 0, "opp_seats": 0, "profiled": 0, "hero_seats": 0}
    for mid, p in sorted(match_files().items()):
        d = json.load(open(p))
        if not any(b["bot_id"] in OUR_IDS for b in d["bots"]):
            continue
        cover["matches"] += 1
        bots = sorted(d["bots"], key=lambda b: b["seat"])
        dirs, ids, nf, nh = [], [], 0, 0
        for b in bots:
            if b["bot_id"] in OUR_IDS:
                nh += 1
                dirs.append("bots/skantbot8")
                ids.append("skantbot8" if nh == 1 else "skantbot8_%d" % nh)
                cover["hero_seats"] += 1
            elif b["bot_id"] in idx and not a.all_field:
                dirs.append(os.path.relpath(os.path.join(bots_dir, short(b["bot_id"])), S2))
                ids.append(short(b["bot_id"]))
                cover["opp_seats"] += 1
                cover["profiled"] += 1
            else:
                nf += 1
                dirs.append(os.path.relpath(fd, S2))
                ids.append("field_avg_%d" % nf)
                cover["opp_seats"] += 1
        for s in range(a.seeds):
            specs.append({"name": "v3_%s_s%d" % (mid[:8], s), "bots": dirs, "ids": ids, "seed": a.seed0 + s, "hands": d["n_hands_target"],
                          "match_id": "v3_%s_s%d" % (mid[:8], s), "tag": {"real_match": mid, "seedi": s, "heroes": [i for i, x in zip(ids, bots) if x["bot_id"] in OUR_IDS]}})
    json.dump(specs, open(a.out, "w"))
    cover["share_profiled"] = cover["profiled"] / cover["opp_seats"]
    cover["specs"] = len(specs)
    cover["total_hands"] = sum(s["hands"] for s in specs)
    print(cover)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--profiles", default="profiles")
    ap.add_argument("--bots-dir", default="bots")
    ap.add_argument("--out", default=os.path.join(OUT, "v3_specs.json"))
    ap.add_argument("--seeds", type=int, default=6)
    ap.add_argument("--seed0", type=int, default=30001)
    ap.add_argument("--all-field", action="store_true", help="control: every opponent is the field-average ghost")
    main(ap.parse_args())
