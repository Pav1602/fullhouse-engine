# Bench v2: 2027 engine switch and seat-stable decks

## 2027 engine
- Vendored: `engine_2027/` = `origin/fix/engine-2027-correctness` at `15d3d80` (SHAs in `VENDORED.md`). Its tests: `cd engine_2027 && ../.venv/bin/python -m pytest tests -q` = 27 passed, 1 skipped.
- `--engine 2026|2027` (default 2026) on `bench.compare` and `python -m bench.runner --bots d1..d6 --seed N --hands N`. Worker puts `engine_2027/` first on `sys.path` and asserts which `sandbox/match.py` loaded. Container mode picks image `fullhouse-sandbox:2027` (`SANDBOX_IMAGE`), built with `sandbox_local/docker build -t fullhouse-sandbox:2027 -f sandbox_local/Dockerfile.rootless engine_2027/sandbox/` (Dockerfile identical, `runner.py` differs). A Docker 2027 match (seed 7, 100 hands) equals the subprocess run per hand.
- Schema: `bench/contract/schema_2027.json`, section in `message-schema.md`. Differences: new `small_blind`, `big_blind`, `can_raise`; `match_action_log[].amount` never null (applied action; 2026 null except raise).
- Contract check (`contract.py check`) now accepts a bot only if it passes on both engines; 2027-only keys need `.get(k, default)`.
- `.venv/bin/python -m bench.engine_check --hands 400 --seeds 6`. skantbot8 plus 5 reference bots, seeds 1-6, skantbot8 in seat seed-1: no errors, no timeouts, chips conserved, both engines. Identical per-hand results in 400/400 hands (seeds 4, 6), 398-400 in seeds 1-3, 388 in seed 5 (first divergence hand 273); skantbot8 final chips equal in 5 of 6 (seed 5: 25,262 vs 26,895). Raise or all-in sent while `can_raise` was false (2027 turns it into a call): 17 in total (aggressor 6, skantbot8 4, shark 4, template 3).
- Tracker (`s9/tracker.py`, not edited), via `PYTHONPATH=tests/helpers pytest -p engine2027_plugin tests/test_tracker.py` (`results/bench_v2/tracker_2027.txt`): 58 matches, 10,197 hands. 2026: 4 passed. 2027: 3 passed, 1 failed. Mismatches: selfcheck 39 (current_bet, min_raise_to, amount_owed, bet_this_street differ from the request), action_street 7, free_check_fold 7, to_call 7 (tracker 0, engine 50). The last three share the same 7 hands; probably the new short-all-in rule (earlier actors owe extra chips), not traced. Also the coverage assert `cov_allin_null_amount` fails because 2027 never logs a null amount.

## Stable decks (exploration only, not the official dealing)
`bench/stable_engine.py` subclasses `PokerEngine` and overrides only `_deal_hole_cards`: original seat k always gets deck[2k:2k+2], board is deck[12:17]. Installed by patching `sandbox.match.PokerEngine` in the worker. Flag `--stable-decks` (runner, compare).
Tests (`tests/test_bench_v2.py`, 8 pass; all three bench test files: 37 passed): off = official per-hand results; on = identical until the first bust; engine-recorded hero cards and board identical in 100% of hands both matches played (seeds 1-3, 400 hands; official dealing: 260/400, 335/400, 8/155); chips conserved at 60,000; official engine tests pass under the subclass (2026: 8, 2027: 22).

## What it buys
A = skantbot8, B = shark, table = five reference bots, 6 rotations, 400 hands, workers 6. Scripts: `results/bench_v2/run_measure*.sh`, `analyse.py`. No bot errors.

| run | dealing | A-B BB/100 | SE by seed cluster | SE by 60 or 240 pairs |
|---|---|---|---|---|
| 10 seeds | official | 0.3 | 7.33 | 5.45 |
| 10 seeds | stable | 9.1 | 5.94 | 5.09 |
| 40 seeds | official | 5.1 | 3.47 | 2.87 |
| 40 seeds | stable | 5.9 | 2.82 | 2.89 |

SE ratio (official/stable) by seed cluster: 1.23 (10 seeds), 1.23 (40 seeds); hands needed ratio 1.52 and 1.51. By single pairs: 1.07 and 0.99. Pairs from the same seed share decks, so the cluster figure is the honest one, but with 10 or 40 clusters its own error is about 20% or 11%. Reading: at most about 1.5x fewer hands, possibly none. The sd of a paired match difference stays near 17,000 chips either way: most of the variance comes from the two bots playing differently, not from the cards. Same board and hero cards among hands both played: official 0.80-0.85, stable 1.0.
