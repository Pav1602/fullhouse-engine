# House adapter notes (organisers' synthetic agents in the official engine)

Source: organisers__fullhouse-research-03, branch `origin/research/fhr3b-swiss-baseline`, commit `c933747` (checkout HEAD `3590dfc`, left untouched). Pool: `configs/fhr3b/fields/nlhe6/pool.json`, 96 `fhr3b_heuristic` agents.

## Read before running
In full: `fhr3/__init__`, `rng`, `games/__init__`, `games/base`, `agents/__init__`, `agents/base`, `agents/heuristic`, `agents/features`, `tournament/__init__`, `tournament/agents`, plus `tournament/match.py` and `eval/matched.py` (seeding and calling). Imports are stdlib only; no network, file, subprocess, `os`, `sys` or dynamic imports. PokerKit appears only in `games/pokerkit_board.py`, which is not used. Everything touching their code ran under `unshare --user --map-root-user --net`. Nothing installed.

## Import, not re-implementation
The ten modules run unchanged on Python 3.10 (their `requires-python` says 3.11; nothing needs it). They are copied byte for byte into `pool/adapters/fhr3_house/vendor/fhr3/` and every bot folder (hashes in `fhr3_house_source.json`). All 96 rebuilt agents reproduce the organisers' version strings (parameter hashes).

## Randomness
Their agents are stateless; each decision draws one uniform from `DecisionRNG("fhr3b-decision", decision_seed, round, table, hand, bot_id, ordinal)`. The adapter uses `("fhr3-house-decision", seed, hand_id, ordinal)`: `seed` is in `config.json`, `ordinal` is the bot's decision count in the hand. Their `agent_seed` only built parameters; kept as `parameter_seed`.

## State mapping (`bot.py`: `to_fhr3`, `to_engine`)
- fhr3 seat 0 = SB, 1 = BB, k-1 = button, taken from the SB seat in `action_log`. Heads-up: SB/button = 1, BB = 0. k = players in the request.
- Stacks, bets, pot, folds, cards direct. `call_amount = min(owed, stack)`; fold legal only when owed > 0; `raise_max = stack + bet`; `raise_min = min(min_raise_to, raise_max)`.
- Preflop history rebuilt from `action_log`; raise = the bet went up.
- Reply: fold, call/check, raise amount, or `all_in` when the target reaches `raise_max`. No try/except.

## Gaps
1. No `starting_stacks` in the official state (stand-in: stack + bet). Only the AoF agent reads it.
2. No street markers in the log, so history is rebuilt preflop only; the agents read history only preflop (`heuristic.py:158`).
3. `bb_chips` fixed at 100.
4. PokerKit's legality rules were not tested (pokerkit 0.7.5 needs Python 3.11 and a network install). I block raising when every opponent is all-in, an assumption; the official engine allows it. Rare.

## Fidelity test (`tests/test_house_adapter.py`)
40 tables, 6 of 96 agents each, real `run_match` on `engine/game.py`. Each decision gets an independent Observation built from engine internals, fed to the original agent (git export of the pinned commit, separate process) with the same RNG key. 52,012 decisions, 0 mismatches, 87 of 96 agents, 2- to 6-handed. Two deliberate breaks (heads-up seats swapped, limps counted as raises) are caught. Output: `pool/house_family/fidelity_result.json`.

## Smoke
Two tables of six, 400 hands, subprocess mode: 0 errors, 0 timeouts. Alone: mean 0.4 to 0.6 ms per decision, worst 4.2 ms (wall clock including pipe and JSON). In the 28-way run: mean at most 1.8 ms, worst 77 ms.

## Statistics
960 tables (60 rounds; each splits all 96 agents into 16 random tables), 364,863 hands, up to 400 per table, stacks carried. `measured_stats.csv`: archetype x perturbation, all hands and by table size (6, 3-5, 2). Busts make most hands short-handed, so use the "6" rows for full-table play. VPIP, PFR, opens and 3-bet spots were recounted from the states the bots saw: exact match.

## Commands (from `season2-handoff/`)
```
.venv/bin/python pool/adapters/fhr3_house/generate.py
.venv/bin/python -m pytest tests/test_house_adapter.py
unshare --user --map-root-user --net .venv/bin/python pool/adapters/fhr3_house/run_tables.py smoke
unshare --user --map-root-user --net .venv/bin/python pool/adapters/fhr3_house/run_tables.py stats --rounds 60
```
Outputs: `pool/house/<id>/`, `pool/house/registry_house.json`, `pool/house_family/`. `pool/registry.json` untouched.
