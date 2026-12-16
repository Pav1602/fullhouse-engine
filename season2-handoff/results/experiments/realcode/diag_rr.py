"""Why the re-raise rung (ev_reraise) does what it does on develop_strong. No new matches: reads the probe rows (bench/evcollect, rung-one rows
= lone open decisions) of the ev2 and ev2_r12 arms. An attempt = a fired row where the hero raised. Opponent = the opener (row["opener"]).
Response = the opener's first action after our re-raise (opener_resp). Net = the hero's whole-hand net in chips. BB/100 = chips per hero hand."""
import json, statistics, sys
from collections import defaultdict, Counter
from arc import *
scn = sys.argv[1] if len(sys.argv) > 1 else "develop_strong"
out = {}
def short(b): return b.replace("TimoJanssen1_tumbleweed_", "tw_").replace("linxkon_hellopockerFH_hero_bots_bot_", "lx_")
for arm in ("ev2", "ev2_r12"):
    recs = load(arm, scn); base = load("base", scn)
    d = by_seed(recs); ms = [r for v in d.values() for r in v.values()]
    hh = sum(hero_hands(r) for r in ms)
    att = []
    for r in ms:
        for x in r.get("probe", []):
            if x.get("kind") != "steal" and x.get("fired") and x.get("our") not in ("fold", "call", "check"):
                att.append((r["spec"]["match_id"], x))
    o = {"matches": len(ms), "hero_hands": hh, "attempts": len(att), "attempts_net_bb100": sum(x["net"] for _, x in att) / hh}
    resp = lambda x: x.get("opener_resp") or "none"
    per = defaultdict(list)
    for m, x in att: per[x.get("opener")].append(x)
    o["per_opponent"] = {short(b): {"n": len(v), "resp": dict(Counter(resp(x) for x in v)),
        "mean_net_by_resp": {k: round(statistics.fmean(x["net"] for x in v if resp(x) == k)) for k in set(resp(x) for x in v)},
        "net_bb100_total": sum(x["net"] for x in v) / hh} for b, v in sorted(per.items(), key=lambda t: str(t[0]))}
    rng = {"1-100": (0, 100), "101-200": (100, 200), "201-400": (200, 400)}
    o["by_hand_range"] = {}
    for k, (lo, hi) in rng.items():
        v = [x for _, x in att if lo < x["hand_num"] <= hi]
        hrs = sum(max(0, min(hero_hands(r), hi) - lo) for r in ms)
        o["by_hand_range"][k] = {"attempts": len(v), "per100_hero_hands": 100.0 * len(v) / hrs if hrs else None, "fold_rate": (sum(1 for x in v if resp(x) == "fold") / len(v)) if v else None,
                                 "raise_back_rate": (sum(1 for x in v if resp(x) in ("raise", "all_in")) / len(v)) if v else None, "mean_net": statistics.fmean(x["net"] for x in v) if v else None}
    # per (match, opener): attempts and last hand; first-half vs second-half fold rate
    mo = defaultdict(list)
    for m, x in att: mo[(m, x.get("opener"))].append(x)
    counts = [len(v) for v in mo.values()]
    lastp = [max(x["hand_num"] for x in v) for v in mo.values()]
    h1 = h2 = f1 = f2 = 0
    for v in mo.values():
        v = sorted(v, key=lambda x: x["hand_num"]); k = len(v) // 2
        if len(v) >= 4:
            for x in v[:k]: h1 += 1; f1 += resp(x) == "fold"
            for x in v[k:]: h2 += 1; f2 += resp(x) == "fold"
    o["attempts_per_match_opener"] = {"mean": statistics.fmean(counts), "median": statistics.median(counts), "max": max(counts), "pairs": len(counts),
                                      "mean_last_hand": statistics.fmean(lastp), "share_with_attempt_after_hand_300": sum(1 for h in lastp if h > 300) / len(lastp)}
    ph_ = {}
    for (m, op), v in mo.items():
        v = sorted(v, key=lambda x: x["hand_num"]); k = len(v) // 2
        if len(v) >= 4:
            e = ph_.setdefault(short(op), [0, 0, 0, 0])
            for x in v[:k]: e[0] += 1; e[1] += resp(x) == "fold"
            for x in v[k:]: e[2] += 1; e[3] += resp(x) == "fold"
    o["per_opponent_fold_first_vs_second_half"] = {b: {"first": e[1] / e[0], "second": e[3] / e[2], "n": [e[0], e[2]]} for b, e in ph_.items()}
    o["per_opponent_by_range"] = {short(b): {k: {"n": len(w), "fold": (sum(1 for x in w if resp(x) == "fold") / len(w)) if w else None} for k, (lo, hi) in rng.items() for w in [[x for x in v if lo < x["hand_num"] <= hi]]} for b, v in per.items()}
    o["fold_rate_first_vs_second_half_of_attempts"] = {"first": f1 / h1 if h1 else None, "second": f2 / h2 if h2 else None, "n_first": h1, "n_second": h2}
    dd = diff(recs, base)
    o["arm_minus_base_bb100"] = dd[0]
    o["share_of_difference_explained_by_attempt_net"] = (o["attempts_net_bb100"] / dd[0][0]) if dd[0][0] else None
    out[arm] = o
json.dump(out, open("diag_rr_%s.json" % scn, "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
