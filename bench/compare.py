"""Paired comparison of bot A vs bot B.

For each table (five opponent dirs), seed and each of the six hero seats, one match
with A in the hero seat and one with B in the same seat: same engine seed, same
match_id (so bots that hash hand_id see the same strings), same seeded opponents.

Units: BB = 100 chips. BB/100 = chips won / hands * ... = (delta/100)/hands*100 = delta/hands,
where `hands` is the NOMINAL number requested per match (a bust ends a match early and the
remaining hands count as 0, consistent with score = final stack - 10,000).
Cluster = (table, seed), the unit resampled by the bootstrap; a cluster's value is the mean
over its six rotations.
"""
import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path

from .runner import MatchSpec, run_specs, dedupe_ids, STARTING_STACK, RUNS_ROOT

BB = 100


def hero_id(path, opp_ids):
    n = Path(path).resolve().name
    return n if n not in opp_ids else n + "_hero"


def build_specs(a, b, tables, seeds, hands, shim=True, engine="2026", stable_decks=False):
    specs = []
    for ti, table in enumerate(tables):
        opp_ids = dedupe_ids([Path(t).name for t in table])
        for seed in seeds:
            for rot in range(6):
                for arm, hero in (("A", a), ("B", b)):
                    hid = hero_id(hero, opp_ids)
                    bots = list(table[:rot]) + [hero] + list(table[rot:])
                    ids = opp_ids[:rot] + [hid] + opp_ids[rot:]
                    specs.append(MatchSpec(
                        bots=bots, ids=ids, seed=seed, hands=hands, shim=shim, engine=engine, stable_decks=stable_decks,
                        match_id="cmp_t%d_s%d_r%d" % (ti, seed, rot),
                        tag={"arm": arm, "table": ti, "rot": rot, "hero": hid, "seed": seed}))
    return specs


def bootstrap_ci(vals, n_boot=10000, seed=12345, alpha=0.05):
    import sys, pathlib
    _root = str(pathlib.Path(__file__).resolve().parents[1])      # ROOT holds harness/; appended, never first: ROOT also has sandbox/ and engine/, which must not shadow ours
    if _root not in sys.path:
        sys.path.append(_root)
    from harness.stats import bootstrap_ci as _bc       # harness/stats.py (ROOT); identical draws and index rule
    return _bc(list(vals), n_boot=n_boot, seed=seed, alpha=alpha)


def analyse(recs, hands):
    ok = [r for r in recs if r["status"] == "ok"]
    failed = [r for r in recs if r["status"] != "ok"]
    # hero chips per match, keyed (arm, table, seed, rot)
    hero = {}
    for r in ok:
        t = r["spec"]["tag"]
        hero[(t["arm"], t["table"], t["seed"], t["rot"])] = r["chip_delta"][t["hero"]]
    pair_diffs = {}
    clusters = {}   # (table, seed) -> {"A": [...], "B": [...]}
    for (arm, ti, seed, rot), d in hero.items():
        other = hero.get(("B" if arm == "A" else "A", ti, seed, rot))
        if other is None:
            continue
        clusters.setdefault((ti, seed), {"A": [], "B": []})[arm].append(d)
        if arm == "A":
            pair_diffs[(ti, seed, rot)] = d - other
    full = {k: v for k, v in clusters.items() if len(v["A"]) == 6 and len(v["B"]) == 6}
    cl = {k: {arm: sum(v[arm]) / (6.0 * hands) for arm in "AB"} for k, v in full.items()}   # BB/100 (= chips per hand)
    for v in cl.values():
        v["diff"] = v["A"] - v["B"]

    def summ(keys):
        a = bootstrap_ci([cl[k]["A"] for k in keys])
        b = bootstrap_ci([cl[k]["B"] for k in keys])
        d = bootstrap_ci([cl[k]["diff"] for k in keys])
        dv = [cl[k]["diff"] for k in keys]
        se = statistics.stdev(dv) / len(dv) ** 0.5 if len(dv) > 1 else float("nan")   # SE of the mean paired difference (clusters = table x seed)
        return {"n_clusters": len(keys), "diff_se": se, "A_bb100": a[0], "A_ci": a[1:], "B_bb100": b[0], "B_ci": b[1:],
                "diff_bb100": d[0], "diff_ci95": d[1:]}

    overall = summ(sorted(cl)) if cl else None
    tables = sorted({k[0] for k in cl})
    per_table = {t: summ([k for k in cl if k[0] == t]) for t in tables}
    worst = min(per_table, key=lambda t: per_table[t]["diff_bb100"]) if per_table else None

    # bust rates / errors / timing per (arm, bot)
    stats = {}
    for r in ok:
        t = r["spec"]["tag"]
        for b in r["spec"]["ids"]:
            s = stats.setdefault((t["arm"], b), {"matches": 0, "busts": 0, "errors": 0, "timeouts": 0, "dt_n": 0, "dt_sum": 0.0, "dt_max": 0.0})
            s["matches"] += 1
            s["busts"] += int(r["final_stacks"][b] == 0)
            errs = r["bot_errors"].get(b, [])
            s["errors"] += len(errs)
            s["timeouts"] += sum(1 for e in errs if e == "timeout")
            dt = r.get("decision_time", {}).get(b)
            if dt and dt["n"]:
                s["dt_n"] += dt["n"]
                s["dt_sum"] += dt["mean_s"] * dt["n"]
                s["dt_max"] = max(s["dt_max"], dt["max_s"])
    bots = {}
    for (arm, b), s in sorted(stats.items()):
        bots["%s:%s" % (arm, b)] = {
            "matches": s["matches"], "bust_rate": s["busts"] / s["matches"], "errors": s["errors"], "timeouts": s["timeouts"],
            "decisions": s["dt_n"], "decision_mean_ms": 1000 * s["dt_sum"] / s["dt_n"] if s["dt_n"] else None,
            "decision_max_ms": 1000 * s["dt_max"] if s["dt_n"] else None}
    return {
        "hands_per_match_nominal": hands,
        "n_matches": len(recs), "n_failed": len(failed),
        "failed": [{"match_id": r["spec"]["match_id"], "arm": r["spec"]["tag"].get("arm"), "status": r["status"], "detail": r["detail"]} for r in failed],
        "overall": overall, "per_table": per_table, "worst_table": worst,
        "paired_match_diffs_chips": {"%d/%d/%d" % k: v for k, v in sorted(pair_diffs.items())},
        "max_abs_pair_diff_chips": max((abs(v) for v in pair_diffs.values()), default=None),
        "bots": bots,
    }


def to_markdown(rep, a, b, tables):
    eng = rep.get("engine", "2026")
    o = rep["overall"]
    L = ["# Paired comparison", "", "Engine: %s." % eng + ("  **STABLE DECKS ON: exploration only, not the official dealing.**" if rep.get("stable_decks") else ""), "", "A = `%s`, B = `%s`; BB = 100 chips; %d hands per match; %d matches (%d failed)." % (
        a, b, rep["hands_per_match_nominal"], rep["n_matches"], rep["n_failed"]), ""]
    if o:
        L += ["| scope | clusters | A BB/100 [95% CI] | B BB/100 [95% CI] | A-B BB/100 [95% CI] |", "|---|---|---|---|---|"]
        def row(name, s):
            f = lambda m, ci: "%.1f [%.1f, %.1f]" % (m, ci[0], ci[1])
            return "| %s | %d | %s | %s | %s |" % (name, s["n_clusters"], f(s["A_bb100"], s["A_ci"]), f(s["B_bb100"], s["B_ci"]), f(s["diff_bb100"], s["diff_ci95"]))
        L.append(row("all tables", o))
        for t, s in rep["per_table"].items():
            L.append(row("table %d%s: %s" % (t, " (worst)" if t == rep["worst_table"] else "", ",".join(Path(x).name for x in tables[t])), s))
        L.append("")
        L.append("Intervals: bootstrap over (table, seed) clusters; with few clusters they are rough.")
    L += ["", "| bot | matches | bust rate | errors | timeouts | decisions | mean ms | max ms |", "|---|---|---|---|---|---|---|---|"]
    for k, s in rep["bots"].items():
        fm = lambda x: "-" if x is None else "%.2f" % x
        L.append("| %s | %d | %.3f | %d | %d | %d | %s | %s |" % (k, s["matches"], s["bust_rate"], s["errors"], s["timeouts"], s["decisions"], fm(s["decision_mean_ms"]), fm(s["decision_max_ms"])))
    return "\n".join(L) + "\n"


def compare(a, b, tables, seeds, hands, workers=None, run_id=None, mode=None, timeout_s=1800.0, shim=True, out_dir=None, engine="2026", stable_decks=False):
    a, b = str(Path(a).resolve()), str(Path(b).resolve())
    tables = [[str(Path(x).resolve()) for x in t] for t in tables]
    assert all(len(t) == 5 for t in tables), "each table needs exactly five opponent directories"
    specs = build_specs(a, b, tables, seeds, hands, shim, engine, stable_decks)
    recs = run_specs(specs, run_id=run_id, workers=workers, mode=mode, timeout_s=timeout_s)
    rep = analyse(recs, hands)
    rep.update({"a": a, "b": b, "tables": tables, "seeds": list(seeds), "run_id": run_id, "shim": shim, "engine": engine, "stable_decks": stable_decks})
    out = Path(out_dir) if out_dir else (RUNS_ROOT / (run_id or "last"))
    out.mkdir(parents=True, exist_ok=True)
    (out / "compare.json").write_text(json.dumps(rep, indent=1))
    (out / "compare.md").write_text(to_markdown(rep, Path(a).name, Path(b).name, tables))
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m bench.compare")
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--tables", required=True, help="JSON file: list of tables, each a list of five bot directories")
    ap.add_argument("--seeds", type=int, required=True, help="N seeds (1..N)")
    ap.add_argument("--hands", type=int, required=True)
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--mode", default=None, choices=["subprocess", "docker", "docker-pool"])
    ap.add_argument("--timeout", type=float, default=1800.0)
    ap.add_argument("--no-shim", action="store_true")
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--engine", default="2026", choices=["2026", "2027"], help="which vendored engine+sandbox to play on (default 2026 = official a80b269)")
    ap.add_argument("--stable-decks", action="store_true", help="EXPLORATION ONLY: not the official dealing. Each original seat keeps its two deck positions and the board its five, whoever has busted (bench/stable_engine.py)")
    a = ap.parse_args(argv)
    tables = json.loads(Path(a.tables).read_text())
    run_id = a.run_id or time.strftime("cmp_%Y%m%d_%H%M%S")
    rep = compare(a.a, a.b, tables, list(range(1, a.seeds + 1)), a.hands, a.workers, run_id, a.mode, a.timeout, not a.no_shim, a.out_dir, a.engine, a.stable_decks)
    print(to_markdown(rep, Path(a.a).name, Path(a.b).name, rep["tables"]))


if __name__ == "__main__":
    main()
