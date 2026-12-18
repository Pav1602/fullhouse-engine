"""Paired comparison of eq_cal arms against the ev6 arm (records from forecast/bust/driver.py runs).

  analyze.py BASE_DIR ARM_DIR [ARM_DIR ...] [--table TABLE.py] [--rows BASE_ROWS.jsonl.gz]

Per (seed, rotation) present in both arms: score = final stack - 10,000; BB/100 = score / 400 (400-hand matches, as in
results/experiments/forecast/bust/report.py). Difference per seed = mean over its rotations; 95% interval = bootstrap over seeds (4,000
resamples, fixed rng) and a t interval over seeds. Bust = final stack 0. Matches missing in either arm (excluded by the driver after a
seat error or time-out on three attempts) are dropped as pairs and counted. Counters (eqc.*) are summed over the arm's hero decisions.
With --table and --rows (extract.py rows of BASE_DIR): Q5, the share of the base's big winning hands (net >= half the hand-start stack)
where the veto would have changed a decision (offline emulation with that table).
"""
import argparse, gzip, json, math, random, statistics, sys
from pathlib import Path
S2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(S2))
sys.path.insert(0, str(Path(__file__).resolve().parent))

T95 = {23: 2.069, 19: 2.093, 15: 2.131}


def load_dir(d):
    """d: a run directory, or several joined by commas (merged; keyed by seed, rotation and table: house and ref share seeds)."""
    out = {}
    hands = 0
    cnt = {}
    for p in sorted(q for dd in d.split(",") for q in Path(dd).glob("*.json.gz")):
        r = json.load(gzip.open(p, "rt"))
        errs = sum(len(v) for v in r["bot_errors"].values())
        hero_hands = sum(1 for h in r["hands"] if "hero" in h["start"])
        for h in r["hands"]:
            for dd in h["dec"]:
                for k, v in (dd.get("dbg") or {}).items():
                    if k.startswith("eqc.") or k.startswith("eq_cal") or k.startswith("guard."):
                        if k in ("eqc.cellf", "eqc.cellb"):
                            continue
                        cnt[k] = cnt.get(k, 0) + v
        trig_hands = {h["n"] for h in r["hands"] for dd in h["dec"] if (dd.get("dbg") or {}).get("eqc.trig")}
        offline = set()
        try:
            import extract as _X
            for h in r["hands"]:
                if any(x["trig"] for x in _X.hand_rows(r, h, "rec", "x")):
                    offline.add(h["n"])
        except Exception:
            pass
        net = {h["n"]: h["final"].get("hero", 0) - h["start"]["hero"] for h in r["hands"] if "hero" in h["start"]}
        big = sum(1 for h in r["hands"] if "hero" in h["start"] and h["final"].get("hero", 0) - h["start"]["hero"] >= h["start"]["hero"] / 2)
        out[(r["seed"], r["tag"]["rot"], r["tag"].get("table"))] = {"score": r["final_stacks"]["hero"] - 10000, "bust": r["final_stacks"]["hero"] <= 0, "errs": errs,
                                              "hero_hands": hero_hands, "big": big, "table": r["tag"].get("table"), "trig_hands": trig_hands | offline, "net": net}
        hands += hero_hands
    return out, cnt, hands


def ci(vals, rng_seed=1):
    n = len(vals)
    m = statistics.mean(vals)
    rng = random.Random(rng_seed)
    bs = sorted(statistics.mean(rng.choice(vals) for _ in vals) for _ in range(4000))
    sd = statistics.stdev(vals) if n > 1 else 0.0
    t = T95.get(n - 1, 1.96)
    return m, (bs[100], bs[3899]), (m - t * sd / math.sqrt(n), m + t * sd / math.sqrt(n))


def q5(rows_path, table_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("eqt", table_path)
    T = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(T)
    from s9 import eq_cal as E
    big = {}
    for line in gzip.open(rows_path, "rt"):
        r = json.loads(line)
        if r["net"] < r["S0"] / 2:
            continue
        key = r["hand"]
        big.setdefault(key, False)
        if not r["trig"]:
            continue
        changed = False
        face = T.EQC_FACE[r["cell_face"]] / 1000 if r["cell_face"] is not None else None
        bet = T.EQC_BET[r["cell_bet"]] / 1000 if r["cell_bet"] is not None else None
        if r["act"] == "call":
            changed = face < r["call_price"]
        elif r["act"] == "raise":
            changed = bet < r["allin_price"]
        else:
            allowed = int(E.EQC_QUARTER * r["S0"]) - r["inv"]
            changed = bet < 0.5 and allowed < r["add"]
        big[key] = big[key] or changed
    return sum(big.values()), len(big)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("arms", nargs="+")
    ap.add_argument("--table")
    ap.add_argument("--rows")
    a = ap.parse_args()
    base, bcnt, bh = load_dir(a.base)
    res = {"base": {"dir": a.base, "matches": len(base), "hero_hands": bh, "bust_rate": sum(m["bust"] for m in base.values()) / max(1, len(base)),
                    "bb100": statistics.mean(m["score"] / 400 for m in base.values()), "big_per100": 100 * sum(m["big"] for m in base.values()) / max(1, bh)}}
    for d in a.arms:
        arm, cnt, hh = load_dir(d)
        keys = sorted(set(base) & set(arm))
        arm_seeds = {k[0] for k in arm}
        missing = sorted(({k for k in base if k[0] in arm_seeds} | set(arm)) - set(keys))      # base matches of seeds the arm did not run are not pairs
        by = {}
        for k in keys:
            by.setdefault(k[0], []).append((arm[k]["score"] - base[k]["score"]) / 400)
        seeds = sorted(by)
        per_seed = [statistics.mean(by[s]) for s in seeds]
        m, bs, tci = ci(per_seed)
        worst = min(zip(per_seed, seeds))
        # diagnostics (lower noise): bust-rate difference per seed; hero net on the hands where the rule triggered in either arm
        # (bot counter in the arm, offline trigger in either), paired by hand number, in BB per 100 base hero hands
        bust_by, trig_by = {}, {}
        for k in keys:
            bust_by.setdefault(k[0], []).append(int(arm[k]["bust"]) - int(base[k]["bust"]))
            H = arm[k]["trig_hands"] | base[k]["trig_hands"]
            dchips = sum(arm[k]["net"].get(h, 0) - base[k]["net"].get(h, 0) for h in H)
            trig_by.setdefault(k[0], []).append((dchips, base[k]["hero_hands"], len(H)))
        bm, bbs, bt = ci([statistics.mean(bust_by[s]) for s in seeds])
        tv = [sum(c for c, _, _ in trig_by[s]) / max(1, sum(n for _, n, _ in trig_by[s])) for s in seeds]
        tm, tbs, tt = ci(tv)
        diag = {"bust_diff": bm, "bust_diff_ci_boot": bbs, "trig_hand_net_bb100": tm, "trig_hand_net_ci_boot": tbs,
                "trig_hands_per100": 100 * sum(x for s in seeds for _, _, x in trig_by[s]) / max(1, sum(n for s in seeds for _, n, _ in trig_by[s]))}
        tables = {}
        for k in keys:
            tables.setdefault(base[k]["table"], []).append((arm[k]["score"] - base[k]["score"]) / 400)
        res[d] = {"pairs": len(keys), "seeds": len(seeds), "missing_pairs": missing, "diff_bb100": m, "ci_boot": bs, "ci_t": tci, "worst_seed": worst,
                  "bust_base": sum(base[k]["bust"] for k in keys) / len(keys), "bust_arm": sum(arm[k]["bust"] for k in keys) / len(keys),
                  "arm_bb100": statistics.mean(arm[k]["score"] / 400 for k in keys), "base_bb100": statistics.mean(base[k]["score"] / 400 for k in keys),
                  "by_table": {t: (round(statistics.mean(v), 2), len(v)) for t, v in sorted(tables.items())},
                  "hero_hands": hh, "per100": {k: round(100 * v / hh, 3) for k, v in sorted(cnt.items()) if not k.endswith("_milli")},
                  "means_per_trigger": {k: round(v / max(1, cnt.get("eqc.trig", 0)) / 1000, 3) for k, v in cnt.items() if k.endswith("_milli")},
                  "big_per100_arm": 100 * sum(arm[k]["big"] for k in keys) / max(1, hh), "diagnostics": diag}
    if a.table and a.rows:
        s, n = q5(a.rows, a.table)
        res["q5_big_wins_veto_would_change"] = {"changed": s, "big_win_hands": n, "share": s / max(1, n)}
    print(json.dumps(res, indent=1, default=lambda x: round(x, 4) if isinstance(x, float) else str(x)))


if __name__ == "__main__":
    main()
