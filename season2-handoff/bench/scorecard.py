"""Scorecard: one hero bot against scenario recipes (pool/scenarios/*.json).

python -m bench.scorecard --bot bots/skantbot8 --scenarios pool/scenarios/house_v0.json \
    --split develop,validate,reference --seeds 60 --hands 400 --workers 14 [--mode docker]

For each scenario and seed 1..N the five opponents are drawn deterministically from (scenario, seed);
the hero plays all six seats against the same five (rotation r = hero's seat), engine seed = seed.
BB = 100 chips; BB/100 = chips per nominal hand (a bust ends the match, later hands count 0).
Intervals: percentile bootstrap over seeds (cluster = one seed = its six rotations).
Output: results/scorecards/<run_id>/{scorecard.json,scorecard.md,lineups.json}; per-match and per-hand
results (per_hand_net) are in results/runs/<run_id>/matches.jsonl (the runner's file; resumable).
"""
import argparse
import datetime
import json
import random
import statistics
import sys
import time
from pathlib import Path

from . import S2_ROOT
from .runner import MatchSpec, run_specs, dedupe_ids, STARTING_STACK, RUNS_ROOT
from .scenarios import load_scenarios, lineup, load_registry, sealed_log

BB = 100
MAX_WORKERS = {"subprocess": 14, "docker": 6}     # shared machine (instruction from the project owner)
OUT_ROOT = S2_ROOT / "results" / "scorecards"


def build_specs(hero, scenarios, seeds, hands, engine="2026"):
    reg = load_registry()
    hero = str(Path(hero).resolve())
    specs, lineups = [], {}
    for scn in scenarios:
        for seed in seeds:
            opp = [str((S2_ROOT / p).resolve()) if not Path(p).is_absolute() else p for p in lineup(scn, seed, reg)]
            lineups["%s/%d" % (scn["name"], seed)] = [Path(o).name for o in opp]
            names = [Path(o).name for o in opp]
            hid = Path(hero).name if Path(hero).name not in names else Path(hero).name + "_hero"
            ids_opp = dedupe_ids(names)
            for rot in range(6):
                specs.append(MatchSpec(
                    bots=opp[:rot] + [hero] + opp[rot:], ids=ids_opp[:rot] + [hid] + ids_opp[rot:], seed=seed, hands=hands,
                    engine=engine, match_id="sc_%s_s%d_r%d" % (scn["name"], seed, rot),
                    tag={"scenario": scn["name"], "seed": seed, "rot": rot, "hero": hid}))
    return specs, lineups


def boot(vals, n_boot=4000, seed=12345):
    """mean and 95% percentile bootstrap interval of a list of cluster values"""
    vals = list(vals)
    if not vals:
        return (float("nan"),) * 3
    m = statistics.fmean(vals)
    if len(vals) < 2:
        return m, float("nan"), float("nan")
    rng = random.Random(seed)
    n = len(vals)
    means = sorted(statistics.fmean([vals[rng.randrange(n)] for _ in range(n)]) for _ in range(n_boot))
    return m, means[int(0.025 * n_boot)], means[int(0.975 * n_boot) - 1]


def boot_ratio(pairs, n_boot=4000, seed=12345):
    """pairs: per-cluster (sum, count); ratio of totals with bootstrap interval; nan when no events"""
    tot_n = sum(c for _, c in pairs)
    if tot_n == 0:
        return (float("nan"),) * 3
    est = sum(s for s, _ in pairs) / tot_n
    rng = random.Random(seed)
    n = len(pairs)
    rs = []
    for _ in range(n_boot):
        pick = [pairs[rng.randrange(n)] for _ in range(n)]
        c = sum(p[1] for p in pick)
        if c:
            rs.append(sum(p[0] for p in pick) / c)
    rs.sort()
    if len(rs) < 20:
        return est, float("nan"), float("nan")
    return est, rs[int(0.025 * len(rs))], rs[int(0.975 * len(rs)) - 1]


def match_metrics(r, hands):
    t = r["spec"]["tag"]
    hid, ids = t["hero"], r["spec"]["ids"]
    fs = r["final_stacks"]
    hero_final = fs.get(hid, 0)
    left = sum(1 for b in ids if fs.get(b, 0) > 0)
    bust_hand = None
    if hero_final == 0:
        cum = 0
        for i, d in enumerate(r["per_hand_net"][hid]):
            cum += d
            if cum <= -STARTING_STACK:
                bust_hand = i + 1
                break
    errs = r.get("bot_errors", {})
    return {
        "chips": r["chip_delta"][hid],
        "top": float(hero_final > 0 and hero_final >= max(fs.get(b, 0) for b in ids)),
        "sole": float(hero_final > 0 and left == 1),
        "bust": float(hero_final == 0),
        "left": float(left),
        "bust_hand": bust_hand,
        "hands_played": r["n_hands_played"],
        "ended_early": float(r["n_hands_played"] < hands),
        "errors": {b: len(v) for b, v in errs.items()},
        "timeouts": {b: sum(1 for e in v if e == "timeout") for b, v in errs.items()},
        "opp_busts": sum(1 for b in ids if b != hid and fs.get(b, 0) == 0),
        "opp_n": len(ids) - 1,
        "opp_bust_ids": [b for b in ids if b != hid and fs.get(b, 0) == 0],
    }


SLOW_HERO_S = 1.0     # a hero decision slower than this means load may have changed the result


def integrity(recs):
    """Per-match check: any bot error/timeout, or the hero's slowest decision > SLOW_HERO_S (subprocess mode only:
    container mode records no decision time, so it reports hero_timing_checked=False)."""
    out = {"matches": len(recs), "failed_matches": 0, "matches_with_bot_error": 0, "bot_errors": 0, "bot_timeouts": 0,
           "slow_hero_matches": 0, "hero_max_decision_s": 0.0, "hero_timing_checked": False, "bad": []}
    for r in recs:
        if r["status"] != "ok":
            out["failed_matches"] += 1
            out["bad"].append({"match": r["spec"]["match_id"], "why": r["status"]})
            continue
        errs = r.get("bot_errors", {})
        ne = sum(len(v) for v in errs.values())
        nt = sum(1 for v in errs.values() for e in v if e == "timeout")
        out["bot_errors"] += ne
        out["bot_timeouts"] += nt
        why = []
        if ne:
            out["matches_with_bot_error"] += 1
            why.append("bot_errors=%s" % {b: v for b, v in errs.items() if v})
        dt = (r.get("decision_time") or {}).get(r["spec"]["tag"]["hero"])
        if dt and dt.get("n"):
            out["hero_timing_checked"] = True
            out["hero_max_decision_s"] = max(out["hero_max_decision_s"], dt["max_s"])
            if dt["max_s"] > SLOW_HERO_S:
                out["slow_hero_matches"] += 1
                why.append("hero_max_decision_s=%.2f" % dt["max_s"])
        if why:
            out["bad"].append({"match": r["spec"]["match_id"], "why": "; ".join(why)})
    out["ok"] = not (out["failed_matches"] or out["bot_errors"] or out["slow_hero_matches"])
    return out


def analyse(recs, scenarios, seeds, hands):
    by = {}
    failed = []
    for r in recs:
        if r["status"] != "ok":
            failed.append({"match_id": r["spec"]["match_id"], "status": r["status"], "detail": r["detail"]})
            continue
        t = r["spec"]["tag"]
        by.setdefault(t["scenario"], {}).setdefault(t["seed"], []).append(match_metrics(r, hands))
    rep = {"hands_per_match_nominal": hands, "n_matches": len(recs), "failed": failed, "scenarios": {}, "integrity": integrity(recs)}
    per_seed_bb = {}
    for scn in scenarios:
        name = scn["name"]
        cl = {s: ms for s, ms in by.get(name, {}).items() if len(ms) == 6}
        keys = sorted(cl)
        def seedmean(key):
            return [statistics.fmean(m[key] for m in cl[s]) for s in keys]
        bb = [x / hands for x in seedmean("chips")]
        per_seed_bb[name] = dict(zip(keys, bb))
        allm = [m for s in keys for m in cl[s]]
        bh = boot_ratio([(sum(m["bust_hand"] for m in cl[s] if m["bust_hand"]), sum(1 for m in cl[s] if m["bust_hand"])) for s in keys])
        errs, tos, ops = {}, {}, {}
        for m in allm:
            for b, n in m["errors"].items():
                errs[b] = errs.get(b, 0) + n
            for b, n in m["timeouts"].items():
                tos[b] = tos.get(b, 0) + n
            for b in m["opp_bust_ids"]:
                ops[b] = ops.get(b, 0) + 1
        rep["scenarios"][name] = {
            "split": scn["split"], "n_seeds": len(keys), "n_matches": len(allm),
            "bb100": boot(bb), "chips_per_match": boot(seedmean("chips")),
            "top_stack_share": boot(seedmean("top")), "sole_survivor_share": boot(seedmean("sole")),
            "hero_bust_rate": boot(seedmean("bust")), "players_left": boot(seedmean("left")),
            "hero_bust_hand": bh, "share_matches_ended_early": statistics.fmean(m["ended_early"] for m in allm) if allm else float("nan"),
            "opponent_bust_rate": sum(m["opp_busts"] for m in allm) / max(1, sum(m["opp_n"] for m in allm)),
            "mean_hands_played": statistics.fmean(m["hands_played"] for m in allm) if allm else float("nan"),
            "errors": errs, "timeouts": tos, "opponent_busts_by_bot": ops,
        }
    # headline: average over scenarios (bootstrap over seed index, joint across scenarios) and the worst scenario
    names = [s["name"] for s in scenarios if s["name"] in per_seed_bb and per_seed_bb[s["name"]]]
    common = sorted(set.intersection(*[set(per_seed_bb[n]) for n in names])) if names else []
    avg_by_seed = [statistics.fmean(per_seed_bb[n][s] for n in names) for s in common]
    rep["average_bb100"] = boot(avg_by_seed)
    if names:
        worst = min(names, key=lambda n: rep["scenarios"][n]["bb100"][0])
        rep["worst_scenario"] = {"name": worst, "bb100": rep["scenarios"][worst]["bb100"]}
    tot = lambda k: sum(sum(v[k].values()) for v in rep["scenarios"].values())
    rep["total_errors"], rep["total_timeouts"] = tot("errors"), tot("timeouts")
    for key in ("top_stack_share", "sole_survivor_share", "hero_bust_rate", "players_left", "chips_per_match"):
        rep["overall_" + key] = statistics.fmean(rep["scenarios"][n][key][0] for n in names) if names else float("nan")
    rep["overall_hero_bust_hand"] = statistics.fmean(v["hero_bust_hand"][0] for v in rep["scenarios"].values() if v["hero_bust_hand"][0] == v["hero_bust_hand"][0]) \
        if any(v["hero_bust_hand"][0] == v["hero_bust_hand"][0] for v in rep["scenarios"].values()) else float("nan")
    return rep


def to_markdown(rep, hero, run_id, mode):
    f = lambda t, nd=1: "%.*f [%.*f, %.*f]" % (nd, t[0], nd, t[1], nd, t[2])
    p = lambda t: "%.1f%% [%.1f, %.1f]" % (100 * t[0], 100 * t[1], 100 * t[2])
    ig = rep["integrity"]
    banner = [] if ig["ok"] else ["**INTEGRITY FAILURE: this result is not trustworthy** (%d bad matches, first: %s)" % (len(ig["bad"]), json.dumps(ig["bad"][:3])), ""]
    L = ["# Scorecard `%s`" % run_id, ""] + banner + [
        "Integrity: %d matches, %d failed, %d with bot errors (%d errors, %d timeouts), %d with a hero decision over %.0f s (hero slowest %s)." % (
            ig["matches"], ig["failed_matches"], ig["matches_with_bot_error"], ig["bot_errors"], ig["bot_timeouts"], ig["slow_hero_matches"], SLOW_HERO_S,
            ("%.3f s" % ig["hero_max_decision_s"]) if ig["hero_timing_checked"] else "not recorded in container mode"), "", "Hero `%s`, mode %s, %d hands per match (nominal), %d matches, %d failed. BB = 100 chips; intervals are 95%% bootstrap over seeds." % (
        hero, mode, rep["hands_per_match_nominal"], rep["n_matches"], len(rep["failed"])), "",
        "| scenario | split | seeds | BB/100 | chips/match | top stack | sole survivor | hero bust | players left | hero bust hand | opp bust rate |",
        "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, s in rep["scenarios"].items():
        bh = s["hero_bust_hand"]
        L.append("| %s | %s | %d | %s | %s | %s | %s | %s | %s | %s | %.3f |" % (
            n, s["split"], s["n_seeds"], f(s["bb100"]), f(s["chips_per_match"], 0), p(s["top_stack_share"]), p(s["sole_survivor_share"]),
            p(s["hero_bust_rate"]), f(s["players_left"], 2), "-" if bh[0] != bh[0] else "%.0f" % bh[0], s["opponent_bust_rate"]))
    L += ["", "**Headline**: average over scenarios %s BB/100; worst scenario `%s` %s BB/100." % (
        f(rep["average_bb100"]), rep["worst_scenario"]["name"], f(rep["worst_scenario"]["bb100"])) if "worst_scenario" in rep else "",
        "Overall (mean of scenario values): top stack %.1f%%, sole survivor %.1f%%, hero bust %.1f%%, players left %.2f." % (
            100 * rep["overall_top_stack_share"], 100 * rep["overall_sole_survivor_share"], 100 * rep["overall_hero_bust_rate"], rep["overall_players_left"]),
        "", "Errors in all bots: %d; timeouts: %d." % (rep["total_errors"], rep["total_timeouts"])]
    if rep["failed"]:
        L += ["", "Failed matches: %s" % json.dumps(rep["failed"][:10])]
    bots = {}
    for n, s in rep["scenarios"].items():
        for b, c in list(s["errors"].items()) + []:
            if c:
                bots.setdefault(b, [0, 0])[0] += c
        for b, c in s["timeouts"].items():
            if c:
                bots.setdefault(b, [0, 0])[1] += c
    if bots:
        L += ["", "| bot with errors | errors | timeouts |", "|---|---|---|"] + ["| %s | %d | %d |" % (b, e, t) for b, (e, t) in sorted(bots.items())]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m bench.scorecard")
    ap.add_argument("--bot", required=True)
    ap.add_argument("--scenarios", required=True)
    ap.add_argument("--split", default="develop,validate", help="comma list of split labels (develop, validate, reference, sealed)")
    ap.add_argument("--only", default=None, help="comma list of scenario names (overrides --split)")
    ap.add_argument("--seeds", type=int, required=True, help="N seeds (1..N)")
    ap.add_argument("--hands", type=int, required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--mode", default="subprocess", choices=["subprocess", "docker"])
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--timeout", type=float, default=1800.0)
    ap.add_argument("--unseal", default=None, metavar="REASON", help="REQUIRED to touch a sealed scenario; writes a line to SEALED_LOG.md")
    a = ap.parse_args(argv)
    scs = load_scenarios(a.scenarios)
    if a.only:
        want = a.only.split(",")
        sel = [s for s in scs if s["name"] in want]
        assert len(sel) == len(want), "unknown scenario in --only"
    else:
        splits = a.split.split(",")
        sel = [s for s in scs if s["split"] in splits]
    run_id = a.run_id or time.strftime("sc_%Y%m%d_%H%M%S")
    if any(s["split"] == "sealed" for s in sel):
        if not a.unseal:
            sys.exit("REFUSED: sealed scenarios selected (%s). Pass --unseal \"<reason>\" to run them; the look is logged in SEALED_LOG.md." % ",".join(s["name"] for s in sel if s["split"] == "sealed"))
        sealed_log("%s | %s | seeds=%d | hands=%d | bot=%s | run=%s | reason: %s" % (
            datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%SZ"), ",".join(s["name"] for s in sel if s["split"] == "sealed"),
            a.seeds, a.hands, Path(a.bot).name, run_id, a.unseal))
    workers = min(a.workers, MAX_WORKERS[a.mode])
    specs, lineups = build_specs(a.bot, sel, list(range(1, a.seeds + 1)), a.hands)
    t0 = time.time()
    recs = run_specs(specs, run_id=run_id, workers=workers, mode=a.mode, timeout_s=a.timeout)
    wall = time.time() - t0
    rep = analyse(recs, sel, list(range(1, a.seeds + 1)), a.hands)
    rep.update({"run_id": run_id, "bot": str(Path(a.bot).resolve()), "mode": a.mode, "seeds": a.seeds, "workers": workers, "wall_s": wall,
                "hands_played": sum(r.get("n_hands_played", 0) for r in recs), "scenario_file": str(Path(a.scenarios).resolve()),
                "matches_file": str(RUNS_ROOT / run_id / "matches.jsonl")})
    out = OUT_ROOT / run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "scorecard.json").write_text(json.dumps(rep, indent=1))
    (out / "lineups.json").write_text(json.dumps(lineups, indent=1))
    md = to_markdown(rep, Path(a.bot).name, run_id, a.mode)
    (out / "scorecard.md").write_text(md)
    print(md)
    print("wall %.0fs, hands played %d" % (wall, rep["hands_played"]), file=sys.stderr)
    if not rep["integrity"]["ok"]:
        print("INTEGRITY FAILURE (bot error/timeout, failed match, or hero decision > %.0f s): %s" % (SLOW_HERO_S, json.dumps(rep["integrity"]["bad"][:5])), file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main()
