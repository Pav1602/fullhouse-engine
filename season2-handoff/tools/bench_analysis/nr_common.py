"""nr_common: shared loader for the next-rungs analysis (Batch C probe runs, TOUGH = develop_strong, seeds 1-12).
A row = one probe firing: the host-side `fire` record (results/experiments/realcode/rcfire.py) joined, by position in the match's lists, with the
`atlas` record (bench/atlascollect.py), which carries the opponents' replies after the firing in the same betting round (`resp`) and the base
action. Both lists have equal length and equal (hand_num, street, net) in every match (checked in load_rows)."""
import json, sys, statistics
from pathlib import Path
S2 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S2)); sys.path.insert(0, str(S2 / "results/experiments/realcode"))
import arc  # noqa: E402  (results/experiments/realcode/arc.py)

SCN = "develop_strong"
OUT = S2 / "results/experiments/next_rungs"
SHORT = {"TimoJanssen1_tumbleweed_bots_gunslinger_bot": "gunslinger", "TimoJanssen1_tumbleweed_bots_tumbleweed_q1_bot": "q1",
         "TimoJanssen1_tumbleweed_bots_tumbleweeddutch_v21_bot": "dutch", "linxkon_hellopockerFH_hero_bots_bot_v16_ship_bot": "v16_ship",
         "linxkon_hellopockerFH_hero_bots_bot_v16_squeeze_C_metacap_bot": "v16_sqC", "hero": "hero"}
OPPS = ["gunslinger", "q1", "dutch", "v16_ship", "v16_sqC"]


def short(b):
    return SHORT.get(b, str(b)[:12])


def load_rows(probe):
    """-> (rows, matches). rows: dicts with fire fields + resp, base, match id, seed, rot, hero alive hand index."""
    recs = arc.load("c_" + probe, SCN)
    rows, ms = [], []
    for r in recs:
        if r["status"] != "ok":
            continue
        t = r["spec"]["tag"]
        ms.append({"seed": t["seed"], "rot": t["rot"], "alive": arc.hero_hands(r), "chips": arc.hero_chips(r), "bust": r["final_stacks"].get("hero", 0) == 0,
                   "match": r["spec"]["match_id"]})
        assert len(r["fire"]) == len(r["atlas"])
        for f, a in zip(r["fire"], r["atlas"]):
            assert f["hand_num"] == a["hand_num"] and f["street"] == a["street"] and f["net"] == a["net"], (r["spec"]["match_id"], f["hand_num"])
            d = dict(f)
            d.update(match=r["spec"]["match_id"], seed=t["seed"], rot=t["rot"], resp=a["resp"], base_act=a["base"], probes_a=a["feats"])
            rows.append(d)
    return rows, ms


def outcome(row):
    """Opponents' replies after the firing, same betting round, until the hero acts again: 'raised' if any raise/all_in, else 'called' if any call,
    else 'fold' if at least one reply and all are folds, else 'none' (no reply recorded: hero all-in, or round closed)."""
    ac = [x[1] for x in row["resp"]]
    if any(a in ("raise", "all_in") for a in ac):
        return "raised"
    if any(a == "call" for a in ac):
        return "called"
    if ac and all(a == "fold" for a in ac):
        return "fold"
    return "none"


def base_arm():
    return arc.load("base", SCN)


def diff_vs_base(probe, seeds=range(1, 13)):
    """(point, lo, hi) BB/100 over seed clusters, from arc.diff (the benchmark's own routine); n seeds."""
    d, n, common = arc.diff(arc.load("c_" + probe, SCN), arc.load("base", SCN), set(seeds))
    return d, n


def band(h):
    return min(3, int(h) // 100)   # hand_num 0-99, 100-199, 200-299, 300+ (400-hand match)
