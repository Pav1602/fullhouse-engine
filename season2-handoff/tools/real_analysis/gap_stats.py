"""House vs real behaviour gap: per-bot situation-family action frequencies and bet sizes.
Reads cached abstract hand records (results/oppmodel/real_records.pkl from tools.real_logs; fit.jsonl = house dev agents
neutral/tight/loose/aggressive at e0/e1 only; ref.jsonl = five reference bots). Never reads val.jsonl (held out).
Writes results/gap/gap_stats.json. Run from season2-handoff:  .venv/bin/python tools/real_analysis/gap_stats.py
"""
import json, os, sys
from collections import defaultdict
import numpy as np
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from tools.oppmodel.common import load_real          # noqa: E402
from s9.obs import observe_hand                      # noqa: E402

OURS = ("9fa3d814", "695ec11e")
MIN_HANDS, MIN_OPP = 300, 20
REFS = ["aggressor", "mathematician", "ref_bot_2", "shark", "template"]
HOUSE = ["neutral", "tight", "loose", "aggressive"]

# family name -> (list of raw bases, outcome labels). hu/mw merged unless suffixed.
FAM = {}
for k, n in (("b4", "first-in EP (UTG/HJ)"), ("b3", "first-in CO"), ("b2", "first-in BTN"), ("b1", "first-in SB")):
    FAM[n] = (["pf_first_" + k], ("fold", "limp", "raise"))
FAM["vs raise, blinds"] = (["pf_vs_raise_bl_early", "pf_vs_raise_bl_late"], ("fold", "call", "3bet"))
FAM["vs raise, non-blind"] = (["pf_vs_raise_nb_early", "pf_vs_raise_nb_late"], ("fold", "call", "3bet"))
FAM["own open vs 3bet"] = (["pf_own_vs_rr1", "pf_own_vs_rr2"], ("fold", "call", "4bet"))
FAM["not-own vs 2+ raises"] = (["pf_vs_multi_notown"], ("fold", "call", "raise"))
for st in ("flop", "turn", "river"):
    FAM[st + " bet, prev aggressor"] = (["cbet_" + st], ("check", "bet"))
    FAM[st + " bet, non-aggr (checked to)"] = (["probe_" + st], ("check", "bet"))
    FAM[st + " facing bet"] = (["fb_%s_p0" % st, "fb_%s_p1" % st, "fb_%s_p2" % st], ("fold", "call", "raise"))
    FAM[st + " bettor facing raise"] = (["rrbet_" + st], ("fold", "call", "raise"))
FAM["flop bet prev aggr, HU"] = (["cbet_flop|hu"], ("check", "bet"))
FAM["flop bet non-aggr, HU"] = (["probe_flop|hu"], ("check", "bet"))
FAM["flop facing bet, HU"] = (["fb_flop_p0|hu", "fb_flop_p1|hu", "fb_flop_p2|hu"], ("fold", "call", "raise"))
FAM["flop bet prev aggr, MW"] = (["cbet_flop|mw"], ("check", "bet"))
FAM["flop bet non-aggr, MW"] = (["probe_flop|mw"], ("check", "bet"))
FAM["flop facing bet, MW"] = (["fb_flop_p0|mw", "fb_flop_p1|mw", "fb_flop_p2|mw"], ("fold", "call", "raise"))
FAM["flop facing bet, size<=0.4 pot"] = (["fb_flop_p0"], ("fold", "call", "raise"))
FAM["flop facing bet, size 0.4-0.8"] = (["fb_flop_p1"], ("fold", "call", "raise"))
FAM["flop facing bet, size>0.8"] = (["fb_flop_p2"], ("fold", "call", "raise"))
FAM["any street facing bet"] = ([f"fb_{s}_p{i}" for s in ("flop", "turn", "river") for i in range(3)], ("fold", "call", "raise"))


def stats_for(records_iter, only=None):
    """-> {bot: {"hands": n, "cnt": {key: [counts per outcome]}, "sizes": {street: [bet/pot]}}}"""
    out = {}
    for h in records_iter:
        for b in h["players"]:
            if only is None or only(b):
                out.setdefault(b, {"hands": 0, "cnt": defaultdict(lambda: [0] * 6), "sizes": defaultdict(list)})["hands"] += 1
        for b, base, o, hu, reg in observe_hand(h, raw=True):
            if b in out:
                out[b]["cnt"][base][o] += 1
                out[b]["cnt"][base + ("|hu" if hu else "|mw")][o] += 1
        for a in h["actions"]:
            if a["street"] > 0 and a["to_call"] == 0 and a["action"] in ("raise", "all_in") and a["pot_before"] > 0 and a["bot_id"] in out:
                out[a["bot_id"]]["sizes"][a["street"]].append(a["put_in"] / a["pot_before"])
    return out


def family_counts(cnt, bases):
    v = np.zeros(6)
    for b in bases:
        if b in cnt:
            v += np.array(cnt[b])
    return v


def freqs(bs, name, min_opp=MIN_OPP):
    """per-bot outcome frequency vectors for a family; returns {bot: (n, freq vector)} for bots with n >= min_opp"""
    bases, labels = FAM[name]
    res = {}
    for b, d in bs.items():
        v = family_counts(d["cnt"], bases)[:len(labels)]
        n = v.sum()
        if n >= min_opp:
            res[b] = (int(n), v / n)
    return res


def dist(vals):
    a = np.array(vals)
    return {"n": len(a), "mean": float(a.mean()), "sd": float(a.std(ddof=1)), "p10": float(np.percentile(a, 10)), "p90": float(np.percentile(a, 90))}


def jsonl(path, keep):
    for l in open(path):
        m = json.loads(l)
        for h in m["hands"]:
            yield h


def main():
    R = {"families": {}, "meta": {}}
    real = [h for m in load_real() for h in m["hands"]]
    bs = stats_for(real)
    field = {b: d for b, d in bs.items() if d["hands"] >= MIN_HANDS and not b.startswith(OURS)}
    ours = {b: d for b, d in bs.items() if b.startswith(OURS)}
    R["meta"] = {"real_hands": len(real), "field_bots": len(field), "ours": {b: d["hands"] for b, d in ours.items()}}
    # house (pooled over the 4 agents of an archetype; e0 and e1 only), refs
    house_recs = list(jsonl(os.path.join(S2, "results/oppmodel/fit.jsonl"), None))
    hs = stats_for(house_recs, only=lambda b: b.startswith("nlhe6-"))
    ref_recs = list(jsonl(os.path.join(S2, "results/oppmodel/ref.jsonl"), None))
    rs = stats_for(ref_recs, only=lambda b: b in REFS)
    def pool(bots):
        d = {"hands": sum(x["hands"] for x in bots), "cnt": defaultdict(lambda: [0] * 6), "sizes": defaultdict(list)}
        for x in bots:
            for k, v in x["cnt"].items():
                for i in range(6):
                    d["cnt"][k][i] += v[i]
            for s, v in x["sizes"].items():
                d["sizes"][s] += v
        return d
    groups = {}
    for a in HOUSE:
        groups["house_" + a] = pool([d for b, d in hs.items() if b.split("-")[1] == a])
        R["meta"]["house_" + a + "_hands"] = groups["house_" + a]["hands"]
    for r in REFS:
        groups["ref_" + r] = rs[r]
        R["meta"]["ref_" + r + "_hands"] = rs[r]["hands"]
    for b, d in ours.items():
        groups["ours_" + b[:8]] = d
    for name, (bases, labels) in FAM.items():
        row = {"labels": labels}
        pf = freqs(field, name)
        row["field"] = {"n_bots": len(pf), "per_outcome": [dist([f[1][i] for f in pf.values()]) for i in range(len(labels))] if len(pf) > 3 else None,
                        "pooled": None}
        tot = sum((family_counts(d["cnt"], bases) for d in field.values()), np.zeros(6))[:len(labels)]
        row["field"]["pooled"] = (tot / max(tot.sum(), 1)).tolist(); row["field"]["pooled_n"] = int(tot.sum())
        for g, d in groups.items():
            v = family_counts(d["cnt"], bases)[:len(labels)]
            row[g] = {"n": int(v.sum()), "freq": (v / v.sum()).tolist() if v.sum() else None}
        R["families"][name] = row
    # bet sizes (bet / pot before the bet), per street
    R["sizes"] = {}
    for st in (1, 2, 3):
        row = {}
        per = {b: float(np.median(d["sizes"][st])) for b, d in field.items() if len(d["sizes"][st]) >= 10}
        allv = [x for d in field.values() for x in d["sizes"][st]]
        row["field"] = {"n_bots": len(per), "median_of_bot_medians": float(np.median(list(per.values()))), "p10": float(np.percentile(list(per.values()), 10)),
                        "p90": float(np.percentile(list(per.values()), 90)), "pooled_median": float(np.median(allv)), "pooled_mean": float(np.mean(allv)), "n": len(allv)}
        for g, d in groups.items():
            v = d["sizes"][st]
            row[g] = {"n": len(v), "median": float(np.median(v)) if v else None, "mean": float(np.mean(v)) if v else None,
                      "p25": float(np.percentile(v, 25)) if v else None, "p75": float(np.percentile(v, 75)) if v else None}
        R["sizes"][st] = row
    # per-bot flop-bet-fold dist for field (for the writeup)
    os.makedirs(os.path.join(S2, "results/gap"), exist_ok=True)
    json.dump(R, open(os.path.join(S2, "results/gap/gap_stats.json"), "w"), indent=1)
    print("wrote results/gap/gap_stats.json", R["meta"])


if __name__ == "__main__":
    main()
