"""
Fullhouse Harness CLI

Usage:
    python3 -m harness.cli compare <bot_a> <bot_b> [options]

Options:
    --seeds N       Seeds per opponent (default: 100)
    --workers N     Parallel workers (default: 8)
    --hands N       Hands per match (default: 200)
    --opponents F   JSON file {bot_id: bot_path} (default: training pool)
    --pool SPLIT    legacy: season 2 split (develop|validate|sealed) of our own bots instead of the training pool;
                    validate/sealed need --i-know-this-is-a-gate (sealed looks are logged); the pool hash is printed
    --output F      Save results JSON to this path
    --protocol P    legacy (default): last season's hand_complete protocol, random pool tables.
                    official: season 2 official protocol through season2-handoff/bench: all six seat
                    rotations, identical match ids across arms, seeded opponents, bootstrap interval.
                    Needs the opponents as --table P1 P2 P3 P4 P5 (five bot folders or bot.py paths)
                    or --scenario NAME (a name from season2-handoff/pool/scenarios/*.json).
                    Engine seeds are K..K+N-1 (--seed-start K, default 1). A listed scenario stores lineups for keys 1..n
                    only, so its lineup key is ((seed-1) mod n)+1 (printed in the run header; equals the seed inside 1..n).
                    Validate/sealed splits are refused without --i-know-this-is-a-gate.
                    Third-party bots (season2-handoff/pool/{src,candidates,forecast,staged*,virtual,qual})
                    need --bench-mode docker; our generated bots (pool/virtual ghosts and meta, pool/house) run in-process.
                    Other official flags: --bench-mode, --out-dir, --run-id,
                    --runs-root, --scenario-file.

Examples:
    # Official protocol, two builds, one house table, all six rotations
    python3 -m harness.cli compare --protocol official A/bot.py B/bot.py \\
        --table season2-handoff/pool/house/nlhe6-{neutral,tight,loose,aggressive}-e0 season2-handoff/pool/house/nlhe6-neutral-e1-s0 \\
        --seeds 10 --hands 60 --workers 4

    # Compare skantbot3 vs skantbot2 against training pool
    python3 -m harness.cli compare \\
        harness/skantbot_tunable/bot.py \\
        bots/skantbot3/bot (1).py \\
        --seeds 50 --workers 8

    # A-vs-A acceptance test (paired_diff_mean must be 0.0)
    python3 -m harness.cli compare \\
        bots/aggressor/bot.py bots/aggressor/bot.py \\
        --seeds 5 --workers 2 --hands 50
"""

import argparse
import json
import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)


def cmd_compare_official(args: argparse.Namespace) -> None:
    """Official protocol: delegate to season2-handoff/bench (paired, six rotations, bootstrap)."""
    from pathlib import Path as _P
    from harness import official as off

    if args.mode != "6max":
        sys.exit("REFUSED: --protocol official is six-max only (the bench seats the hero in all six seats).")
    sources = [bool(args.table), bool(args.scenario), bool(args.opponents)]
    if sum(sources) != 1:
        sys.exit("REFUSED: official mode needs exactly one of --table P1..P5, --scenario NAME, --opponents FILE (five entries).")
    bc, br, bs = off.import_bench()
    if args.runs_root:
        br.RUNS_ROOT = _P(args.runs_root).resolve()
    a, b = off.hero_dir(args.bot_a), off.hero_dir(args.bot_b)
    container = args.bench_mode in ("docker", "docker-pool")
    seeds = list(range(args.seed_start, args.seed_start + args.seeds))
    run_id = args.run_id or ("front_" + __import__("time").strftime("%Y%m%d_%H%M%S"))

    if args.scenario:
        scn = off.find_scenario(args.scenario, args.scenario_file)
        if scn["kind"] not in ("listed", "fixed", "one_type", "mixed"):
            sys.exit("REFUSED: scenario %r has kind %r, which is not a five-opponent table scenario." % (scn["name"], scn["kind"]))
        gated = off.check_split([scn["split"]], args.i_know_this_is_a_gate, "scenario %r" % scn["name"])
        reg = bs.load_registry()
        lineups = {}
        for sd in seeds:
            lineups[sd] = [str(((off.S2_ROOT / p) if not _P(p).is_absolute() else _P(p)).resolve()) for p in bs.lineup(scn, off.lineup_key(scn, sd), reg)]
        off.require_container([a, b] + [x for l in lineups.values() for x in l], container)
        label = "scenario " + scn["name"]
    else:
        if args.opponents:
            opp = json.loads(_P(args.opponents).read_text())
            if len(opp) != 5:
                sys.exit("REFUSED: official mode needs exactly five opponents, %s has %d." % (args.opponents, len(opp)))
            table = [off.hero_dir(v) for v in opp.values()]
        else:
            table = [off.hero_dir(t) for t in args.table]
        if len(table) != 5:
            sys.exit("REFUSED: --table needs exactly five bots.")
        splits = off.table_splits(table, bs)
        gated = off.check_split(splits.values(), args.i_know_this_is_a_gate, "this table (%s)" % ", ".join(
            "%s=%s" % (_P(k).name, v) for k, v in splits.items() if v in ("validate", "sealed")))
        off.require_container([a, b] + table, container)
        lineups = {sd: table for sd in seeds}
        label = "table " + ",".join(_P(t).name for t in table)
    if "sealed" in gated:
        bs.sealed_log("%s | %s | seeds=%d | hands=%d | A=%s B=%s | run=%s | reason: harness.cli compare --i-know-this-is-a-gate" % (
            __import__("datetime").datetime.utcnow().strftime("%Y-%m-%d %H:%M:%SZ"), label, len(seeds), args.hands, a, b, run_id))

    print(f"Official protocol: {label}; {len(seeds)} seeds x 6 rotations x 2 arms, {args.hands} hands/match, "
          f"{args.workers} workers, bench mode {args.bench_mode}")
    print(f"  bot_a: {a}\n  bot_b: {b}")
    print(f"  engine seeds {seeds[0]}..{seeds[-1]}" + ("; lineup keys " + ",".join(str(off.lineup_key(scn, sd)) for sd in seeds) if args.scenario else ""))
    print()
    specs = []
    for sd in seeds:
        specs += bc.build_specs(a, b, [lineups[sd]], [sd], args.hands)
    recs = br.run_specs(specs, run_id=run_id, workers=args.workers, mode=args.bench_mode, timeout_s=args.timeout)
    rep = bc.analyse(recs, args.hands)
    rep.update({"a": a, "b": b, "seeds": seeds, "run_id": run_id, "label": label, "lineups": {str(k): v for k, v in lineups.items()}})
    out = _P(args.out_dir) if args.out_dir else (br.RUNS_ROOT / run_id)
    out.mkdir(parents=True, exist_ok=True)
    (out / "compare.json").write_text(json.dumps(rep, indent=1))

    o = rep["overall"]
    if not o:
        sys.exit("No complete clusters (failed matches: %d). See %s" % (rep["n_failed"], out))
    print(f"{'Opponents':<40} {'A_mean':>9} {'B_mean':>9} {'Diff':>9} {'Diff_se':>8} {'n':>4}   (BB/100; n = table x seed clusters)")
    print("-" * 100)
    def row(name, s):
        print(f"{name:<40} {s['A_bb100']:>+9.2f} {s['B_bb100']:>+9.2f} {s['diff_bb100']:>+9.2f} {s['diff_se']:>8.2f} {s['n_clusters']:>4}")
    row(label[:40], o)
    d = o["diff_ci95"]
    print(f"\nPaired A-B = {o['diff_bb100']:+.2f} BB/100, bootstrap 95% interval [{d[0]:+.2f}, {d[1]:+.2f}] "
          f"(A {o['A_bb100']:+.2f} [{o['A_ci'][0]:+.2f}, {o['A_ci'][1]:+.2f}], B {o['B_bb100']:+.2f} [{o['B_ci'][0]:+.2f}, {o['B_ci'][1]:+.2f}])")
    print(f"Seeds: {len(seeds)}   rotations per seed: 6   clusters: {o['n_clusters']}   matches: {rep['n_matches']} ({rep['n_failed']} failed)   "
          f"max |paired match diff|: {rep['max_abs_pair_diff_chips']} chips")
    print(f"Saved {out / 'compare.json'}\n")
    if args.output:
        _P(args.output).write_text(json.dumps(rep, indent=2))
        print(f"Results saved to {args.output}")


def _seeds_arg(v):
    """--seeds: a count (legacy, official) or, for --protocol ab, a range such as 14501-14524 or weak=14501-14524,strong=14401-14416."""
    return int(v) if v.isdigit() else v


def cmd_compare(args: argparse.Namespace) -> None:
    if args.protocol == "ab":
        from pathlib import Path as _P
        sys.path.append(str(_P(__file__).parent.parent / "season2-handoff"))
        from bench import ab
        return ab.cli_main(args)
    if args.protocol == "battery":
        from pathlib import Path as _P
        sys.path.append(str(_P(__file__).parent.parent / "season2-handoff"))
        from bench import battery
        return battery.cli_main(args)
    if args.hands is None:
        args.hands = 200
    if not isinstance(args.seeds, int) or args.bot_a is None or args.bot_b is None:
        sys.exit("REFUSED: a seed range and --report-only need --protocol ab; the other protocols take two bots and a seed count.")
    if args.protocol == "official":
        return cmd_compare_official(args)
    from harness.match_runner import compare
    from harness.opponents.registry import load_pool, validate_pool

    if args.pool:
        from harness import official as off
        from harness.opponents.season2 import load_split, pool_hash
        pool = {k: v for k, v in load_split(args.pool, args.i_know_this_is_a_gate).items() if not off.is_third_party(v)}
        print(f"Season 2 {args.pool} pool: {len(pool)} own bots (third-party bots skipped: they run only in the container); "
              f"pool hash {pool_hash(pool)}")
    elif args.opponents:
        pool = json.loads(Path(args.opponents).read_text())
    else:
        pool = load_pool(include_heldout=False)

    validate_pool(pool)

    print(f"Comparing bots against {len(pool)} opponents, "
          f"{args.seeds} seeds, {args.workers} workers, {args.hands} hands/match")
    print(f"  bot_a: {args.bot_a}")
    print(f"  bot_b: {args.bot_b}\n")

    results = compare(
        bot_a_path=args.bot_a,
        bot_b_path=args.bot_b,
        opponent_pool=pool,
        n_seeds=args.seeds,
        n_workers=args.workers,
        n_hands=args.hands,
        show_progress=True,
        mode=args.mode,
        n_tables=args.n_tables,
    )

    # --- formatted table ---
    COL_W = 25
    print(f"\n{'Opponent':<{COL_W}} {'A_mean':>9} {'±':>2} {'A_se':>7} "
          f"{'B_mean':>9} {'±':>2} {'B_se':>7} "
          f"{'Diff':>9} {'±':>2} {'Diff_se':>7} {'n':>5}")
    print("-" * (COL_W + 9 + 2 + 7 + 9 + 2 + 7 + 9 + 2 + 7 + 5 + 12))

    if args.mode == "6max":
        from harness.match_runner import aggregate_by_opponent
        display_results = aggregate_by_opponent(results)
    else:
        display_results = results

    for opp_id, s in sorted(display_results.items()):
        print(
            f"{opp_id:<{COL_W}} "
            f"{s['a_mean']:>+9.1f} {'±':>2} {s['a_stderr']:>7.1f} "
            f"{s['b_mean']:>+9.1f} {'±':>2} {s['b_stderr']:>7.1f} "
            f"{s['paired_diff_mean']:>+9.1f} {'±':>2} {s['paired_diff_stderr']:>7.1f} "
            f"{s['n']:>5}"
        )
    print()

    if args.output:
        Path(args.output).write_text(json.dumps(results, indent=2))
        print(f"Results saved to {args.output}")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python3 -m harness.cli",
        description="Fullhouse bot evaluation harness",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sys.path.append(str(Path(__file__).parent.parent / "season2-handoff"))
    from bench import ab
    p = sub.add_parser("compare", help="Compare two bots against an opponent pool", epilog=ab.USAGE, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("bot_a", nargs="?", help="Path to bot_a's bot.py")
    p.add_argument("bot_b", nargs="?", help="Path to bot_b's bot.py")
    ab.add_arguments(p)
    p.add_argument("--opponents", default=None,
                   help="JSON file {bot_id: path}. Default: full training pool.")
    p.add_argument("--seeds",   type=_seeds_arg, default=100)
    p.add_argument("--seed-start", "--start-seed", dest="seed_start", type=int, default=1, help="official: first engine seed; seeds are K..K+N-1")
    p.add_argument("--pool", default=None, choices=["develop", "validate", "sealed"],
                   help="legacy: season 2 split of our own bots instead of the training pool (validate/sealed need --i-know-this-is-a-gate)")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--hands",   type=int, default=None, help="matches' hands (default 200; 400 for --protocol ab)")
    p.add_argument("--mode", default="6max", choices=["hu", "6max"])
    p.add_argument("--n-tables", type=int, default=10)
    p.add_argument("--output",  default=None)
    p.add_argument("--protocol", default="legacy", choices=["legacy", "official", "ab", "battery"],
                   help="legacy (default), official (season 2 bench; see module docstring) ab (the standard A/B experiment, season2-handoff/bench/ab.py; see the usage block at the end of --help) or battery (the five-leg battery, season2-handoff/bench/battery.py; --legs own,exploiters,real6,real478,llm)")
    p.add_argument("--legs", default=None, help="battery: comma list of own, exploiters, real6, real478, llm (default all five)")
    p.add_argument("--table", nargs=5, metavar="BOT", default=None, help="official: five opponent bot folders / bot.py paths")
    p.add_argument("--scenario", default=None, help="official: scenario name from season2-handoff/pool/scenarios/*.json")
    p.add_argument("--scenario-file", default=None, help="official: restrict the scenario search to this file")
    p.add_argument("--i-know-this-is-a-gate", action="store_true", help="official: allow validate/sealed splits (sealed looks are logged)")
    p.add_argument("--bench-mode", default="subprocess", choices=["subprocess", "docker", "docker-pool"],
                   help="official: bench execution mode; third-party bots need docker or docker-pool")
    p.add_argument("--out-dir", default=None, help="official: where compare.json goes (default: bench runs root / run id)")
    p.add_argument("--run-id", default=None, help="official: bench run id")
    p.add_argument("--runs-root", default=None, help="official: override the bench runs directory")
    p.add_argument("--timeout", type=float, default=1800.0, help="official: per-match wall-clock kill, seconds")

    args = parser.parse_args()
    if args.command == "compare":
        cmd_compare(args)


if __name__ == "__main__":
    main()
