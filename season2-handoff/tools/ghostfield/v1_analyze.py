"""V1 (habits): ghost frequencies vs real FIT frequencies per (ghost, key) with >= 50 real observations, plus table-level figures.

  .venv/bin/python -m tools.ghostfield.v1_analyze [--runs results/experiments/ghostfield/v1_out] [--out results/experiments/ghostfield/v1_result.json]
Bar (fixed before the run): median |difference| <= 0.05 and 90th percentile <= 0.12 over (ghost, key) pairs, difference = total variation
distance between the outcome distributions (equals |difference| for two-outcome keys).
"""
import argparse, glob, json, os, sys
from collections import defaultdict
import numpy as np
S2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, S2)
from tools.ghostfield.common import load_tapes, OUT, GHOSTS, real_hand_rows, real_match_busts, OUR_IDS   # noqa: E402
from tools.ghostfield.build_profiles import count_all, short                                              # noqa: E402

MIN_REAL = 50


def tv(a, b):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    return 0.5 * float(np.abs(a / a.sum() - b / b.sum()).sum())


def boot_ratio(num, den, rng, B=2000):
    num, den = np.asarray(num, float), np.asarray(den, float)
    n = len(num)
    est = num.sum() / den.sum()
    bs = []
    for _ in range(B):
        i = rng.integers(0, n, n)
        bs.append(num[i].sum() / den[i].sum())
    return est, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def main(a):
    rng = np.random.default_rng(7)
    matches, tapes = load_tapes()
    freq, crash, sizes, hfit, sdfit = count_all(matches, tapes, "fit", set())
    runs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(a.runs, "v1_*.json")))]
    gcount = defaultdict(lambda: defaultdict(lambda: np.zeros(3)))
    ghands = defaultdict(int)
    for r in runs:
        for b, kc in r["counts"].items():
            for k, c in kc.items():
                gcount[b][k] += np.asarray(c, float)
        for h in r["hands"]:
            for b in h["alive"]:
                ghands[b] += 1
    idx = json.load(open(os.path.join(GHOSTS, a.profiles, "index.json")))
    rows = []
    for r in idx:
        b, g = r["bot_id"], short(r["bot_id"])
        for k, c in (freq.get(b) or {}).items():
            n_real = c.sum()
            if n_real < MIN_REAL:
                continue
            cg = gcount[g].get(k, np.zeros(3))
            if cg.sum() == 0:
                rows.append({"bot": b, "key": k, "n_real": int(n_real), "n_ghost": 0, "d": None})
                continue
            nat = 2 if (k.startswith(("cbet_", "probe_"))) else 3
            d = tv(c[:nat], cg[:nat])
            # sampling floor: both samples drawn from the pooled frequencies
            p = (c[:nat] + cg[:nat]) / (c[:nat].sum() + cg[:nat].sum())
            sim = []
            for _ in range(40):
                x = rng.multinomial(int(n_real), p)
                y = rng.multinomial(int(cg[:nat].sum()), p)
                sim.append(tv(x, y))
            pr_ = c[:nat] / c[:nat].sum()
            sim2 = [tv(rng.multinomial(int(cg[:nat].sum()), pr_), pr_ * 1000.0) for _ in range(40)]      # ghost sampling noise alone
            rows.append({"bot": b, "key": k, "n_real": int(n_real), "n_ghost": int(cg[:nat].sum()), "d": d, "floor": float(np.mean(sim)),
                         "floor_ghost_only": float(np.mean(sim2)),
                         "fit_group": r["group"]})
    ok = [x for x in rows if x["d"] is not None]
    d = np.array([x["d"] for x in ok])
    fl = np.array([x["floor"] for x in ok])
    fl2 = np.array([x["floor_ghost_only"] for x in ok])
    res = {"pairs": len(rows), "pairs_with_ghost_obs": len(ok), "ghosts": len({x["bot"] for x in ok}), "tables": len(runs),
           "median": float(np.median(d)), "p90": float(np.percentile(d, 90)), "mean": float(d.mean()),
           "floor_median": float(np.median(fl)), "floor_p90": float(np.percentile(fl, 90)),
           "floor_ghost_only_median": float(np.median(fl2)), "floor_ghost_only_p90": float(np.percentile(fl2, 90)),
           "pass": bool(np.median(d) <= 0.05 and np.percentile(d, 90) <= 0.12),
           "median_by_group": {g: float(np.median([x["d"] for x in ok if x["fit_group"] == g])) for g in ("fit", "test") if any(x["fit_group"] == g for x in ok)},
           "share_ghost_n_lt_50": float(np.mean([x["n_ghost"] < 50 for x in ok]))}
    # per-key worst offenders
    bykey = defaultdict(list)
    for x in ok:
        bykey[x["key"]].append(x["d"])
    res["by_key_median"] = {k: [round(float(np.median(v)), 3), len(v)] for k, v in sorted(bykey.items())}
    big = sorted(ok, key=lambda x: -x["d"])[:8]
    res["worst_pairs"] = [{k: x[k] for k in ("bot", "key", "n_real", "n_ghost", "d")} for x in big]
    # --- table-level figures
    busts = np.array([sum(1 for v in r["final_stacks"].values() if v == 0) for r in runs])
    n_all = sum(len(r["hands"]) for r in runs)
    big_allin = np.array([sum(1 for h in r["hands"] if h.get("big") or h.get("allin")) for r in runs])
    hands_n = np.array([len(r["hands"]) for r in runs])
    won_all = np.array([sum(sum(v for v in h["net"].values() if v > 0) for h in r["hands"]) for r in runs])
    won_big = np.array([sum(sum(v for v in h["net"].values() if v > 0) for h in r["hands"] if h.get("big") or h.get("allin")) for r in runs])
    res["ghost"] = {"busts_per_400": [float(busts.mean()), float(busts.mean() - 1.96 * busts.std(ddof=1) / np.sqrt(len(busts))),
                                      float(busts.mean() + 1.96 * busts.std(ddof=1) / np.sqrt(len(busts)))],
                    "big_or_allin_share": list(boot_ratio(big_allin, hands_n, rng)),
                    "chips_share_big_or_allin": list(boot_ratio(won_big, won_all, rng)),
                    "hands": int(n_all), "bot_errors": int(sum(len(v) for r in runs for v in r["bot_errors"].values()))}
    # --- real
    rr = real_hand_rows()
    def real_fig(sel):
        s = [x for x in rr if sel(x)]
        ms = sorted({x["match"] for x in s})
        by = {m: [0, 0, 0, 0] for m in ms}
        for x in s:
            t = by[x["match"]]
            t[0] += 1
            t[1] += 1 if (x["big"] or x["allin"]) else 0
            t[2] += x["won"]
            t[3] += x["won"] if (x["big"] or x["allin"]) else 0
        arr = np.array([by[m] for m in ms], float)
        return {"matches": len(ms), "hands": int(arr[:, 0].sum()), "big_or_allin_share": list(boot_ratio(arr[:, 1], arr[:, 0], rng)),
                "chips_share_big_or_allin": list(boot_ratio(arr[:, 3], arr[:, 2], rng))}
    res["real_all"] = real_fig(lambda x: True)
    res["real_400"] = real_fig(lambda x: x["target"] == 400)
    rb = real_match_busts()
    b400 = np.array([v[1] for v in rb.values() if v[0] == 400 and v[2] == 6])
    res["real_busts_per_400"] = [float(b400.mean()), float(b400.mean() - 1.96 * b400.std(ddof=1) / np.sqrt(len(b400))),
                                 float(b400.mean() + 1.96 * b400.std(ddof=1) / np.sqrt(len(b400))), int(len(b400))]
    json.dump(res, open(a.out, "w"), indent=1)
    json.dump(rows, open(a.out.replace(".json", "_pairs.json"), "w"))
    print(json.dumps({k: v for k, v in res.items() if k not in ("by_key_median", "worst_pairs")}, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=os.path.join(OUT, "v1_out"))
    ap.add_argument("--profiles", default="profiles")
    ap.add_argument("--out", default=os.path.join(OUT, "v1_result.json"))
    main(ap.parse_args())
