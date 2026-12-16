"""V3 (anchor): our bot at ghost tables vs the same bot at the real tables.

  .venv/bin/python -m tools.ghostfield.v3_analyze --runs results/experiments/ghostfield/v3_out --out results/experiments/ghostfield/v3_result.json
Real figures come from the real logs (final stacks; hands dealt in from the reconstructed hands; big pots = contested pot >= 50 BB).
Ghost figures from the ghost runs (same definitions).  Intervals: bootstrap over the real matches (a real match and its ghost seeds are one cluster).
Bars (fixed before the run): |ghost - real| <= 6 BB/100 for the hero result, <= 8 points for the hero bust rate.
"""
import argparse, glob, json, os, sys
from collections import defaultdict
import numpy as np
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from tools.ghostfield.common import match_files, real_hand_rows, OUR_IDS, OUT      # noqa: E402

HERO_PREFIX = "skantbot8"


def real_entries():
    """-> list of dict(match, bot, net, hands, bust, big_net, small_net, big_hands) per our-bot seat, plus per-match opponent busts."""
    rows = real_hand_rows()
    by = defaultdict(list)
    for r in rows:
        by[r["match"]].append(r)
    out, opp = [], {}
    for mid, p in sorted(match_files().items()):
        d = json.load(open(p))
        ours = [b for b in d["bots"] if b["bot_id"] in OUR_IDS]
        if not ours:
            continue
        opp[mid] = sum(1 for b in d["bots"] if b["bot_id"] not in OUR_IDS and b["final_stack"] == 0)
        for b in ours:
            hs = [r for r in by[mid] if b["bot_id"] in r["net"]]
            hands = len(hs) if hs else len(d["hands"])
            tracked = len(hs) > 0
            out.append({"match": mid, "bot": OUR_IDS[b["bot_id"]], "net": b["final_stack"] - 10000, "hands": hands, "bust": b["final_stack"] == 0,
                        "big_net": sum(r["net"][b["bot_id"]] for r in hs if r["big"]), "all_net": sum(r["net"][b["bot_id"]] for r in hs),
                        "tracked": tracked, "dual": len(ours) > 1})
    return out, opp


def ghost_entries(runs):
    out, opp = [], defaultdict(list)
    for r in runs:
        mid = r["tag"]["real_match"]
        heroes = r["tag"]["heroes"]
        for h in heroes:
            hs = [x for x in r["hands"] if h in x["alive"]]
            out.append({"match": mid, "seed": r["tag"]["seedi"], "bot": h, "net": r["chip_delta"][h], "hands": len(hs),
                        "bust": r["final_stacks"][h] == 0, "big_net": sum(x["net"][h] for x in hs if x.get("big")),
                        "all_net": sum(x["net"][h] for x in hs)})
        opp[mid].append(sum(1 for b, v in r["final_stacks"].items() if b not in heroes and v == 0))
    return out, {m: float(np.mean(v)) for m, v in opp.items()}


def figs(ent, opp, matches):
    e = [x for x in ent if x["match"] in matches]
    hands = sum(x["hands"] for x in e)
    net = sum(x["net"] for x in e)
    big = sum(x["big_net"] for x in e if x.get("all_net") is not None)
    alln = sum(x["all_net"] for x in e)
    big_hands_net = None
    return {"bb100": net / hands if hands else float("nan"), "bust": float(np.mean([x["bust"] for x in e])),
            "opp_busts": float(np.mean([opp[m] for m in matches])), "big_share": big / alln if alln else float("nan"),
            "big_bb100": big / hands, "small_bb100": (alln - big) / hands, "n_entries": len(e), "hands": hands}


def boot(ent, opp, mids, B=2000, seed=3):
    rng = np.random.default_rng(seed)
    mids = list(mids)
    out = defaultdict(list)
    for _ in range(B):
        pick = [mids[i] for i in rng.integers(0, len(mids), len(mids))]
        # resample matches with replacement: entries repeated by multiplicity
        cnt = defaultdict(int)
        for m in pick:
            cnt[m] += 1
        e = [x for x in ent if x["match"] in cnt for _ in range(cnt[x["match"]])]
        hands = sum(x["hands"] for x in e)
        alln = sum(x["all_net"] for x in e)
        out["bb100"].append(sum(x["net"] for x in e) / hands)
        out["bust"].append(np.mean([x["bust"] for x in e]))
        out["opp_busts"].append(np.mean([opp[m] for m in pick]))
        out["big_share"].append(sum(x["big_net"] for x in e) / alln if alln else np.nan)
        out["big_bb100"].append(sum(x["big_net"] for x in e) / hands)
    return {k: [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))] for k, v in out.items()}


def paired_diff_boot(rent, ropp, gent, gopp, mids, B=2000, seed=5):
    rng = np.random.default_rng(seed)
    mids = list(mids)
    res = defaultdict(list)
    for _ in range(B):
        pick = [mids[i] for i in rng.integers(0, len(mids), len(mids))]
        cnt = defaultdict(int)
        for m in pick:
            cnt[m] += 1
        r = [x for x in rent if x["match"] in cnt for _ in range(cnt[x["match"]])]
        g = [x for x in gent if x["match"] in cnt for _ in range(cnt[x["match"]])]
        res["bb100"].append(sum(x["net"] for x in g) / sum(x["hands"] for x in g) - sum(x["net"] for x in r) / sum(x["hands"] for x in r))
        res["bust"].append(np.mean([x["bust"] for x in g]) - np.mean([x["bust"] for x in r]))
        res["opp_busts"].append(np.mean([gopp[m] for m in pick]) - np.mean([ropp[m] for m in pick]))
    return {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in res.items()}


def main(a):
    runs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(a.runs, "v3_*.json")))]
    rent, ropp = real_entries()
    gent, gopp = ghost_entries(runs)
    mids = sorted(ropp)
    res = {"matches": len(mids), "hero_entries_real": len(rent), "ghost_runs": len(runs), "seeds": sorted({r["tag"]["seedi"] for r in runs}),
           "bot_errors_ghost_runs": int(sum(len(v) for r in runs for v in r["bot_errors"].values()))}
    for name, keep in (("all", lambda m: True), ("no_dual", lambda m: not any(x["dual"] for x in rent if x["match"] == m)),
                       ("tracked_only", lambda m: all(x["tracked"] for x in rent if x["match"] == m))):
        ms = [m for m in mids if keep(m)]
        rf, gf = figs(rent, ropp, ms), figs(gent, gopp, ms)
        res[name] = {"matches": len(ms), "real": rf, "ghost": gf, "real_ci": boot(rent, ropp, ms), "ghost_ci": boot(gent, gopp, ms),
                     "diff_ci": paired_diff_boot(rent, ropp, gent, gopp, ms),
                     "diff_bb100": gf["bb100"] - rf["bb100"], "diff_bust_pts": 100 * (gf["bust"] - rf["bust"])}
    r = res["all"]
    res["pass_result"] = bool(abs(r["diff_bb100"]) <= 6.0)
    res["pass_bust"] = bool(abs(r["diff_bust_pts"]) <= 8.0)
    res["pass"] = res["pass_result"] and res["pass_bust"]
    # per-match table
    rows = []
    for m in mids:
        re_ = [x for x in rent if x["match"] == m]
        ge = [x for x in gent if x["match"] == m]
        rows.append({"match": m[:8], "real_bb100": sum(x["net"] for x in re_) / sum(x["hands"] for x in re_), "real_bust": [x["bust"] for x in re_],
                     "ghost_bb100": sum(x["net"] for x in ge) / sum(x["hands"] for x in ge), "ghost_bust_rate": float(np.mean([x["bust"] for x in ge])),
                     "n_ghost": len(ge)})
    res["per_match"] = rows
    json.dump(res, open(a.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "per_match"}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=os.path.join(OUT, "v3_out"))
    ap.add_argument("--out", default=os.path.join(OUT, "v3_result.json"))
    main(ap.parse_args())
