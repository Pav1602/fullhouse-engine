# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Two layers live here:

1. **Public Fullhouse Hackathon engine** (`engine/`, `sandbox/`, `bots/`, `tests/`, `demo.py`) — the frozen NLHE game engine, the bot sandbox protocol, reference bots, and a Flask demo UI. This is the shipped artifact competitors fork. Per `CONTRIBUTING.md`, `engine/game.py`, `sandbox/runner.py`, and `db/schema.sql` are **frozen**.
2. **Private skantbot R&D harness** (`harness/`, `bots/skantbot*/`, the many `apply_*`, `eval_*`, `patch_*`, `run_*`, `test_*` scripts, now in `archive/season1/scripts/`) — the parameter-sweep and evaluation pipeline used to develop our tournament entry. Last season's one-off scripts and notes live in `archive/season1/scripts/` and `docs/season1/` (see `archive/season1/README.md`); treat the scripts as scratch unless asked otherwise.

## Common commands

```bash
# Run the demo UI (6 ref bots, live leaderboard, replay)
python3 demo.py                                    # http://localhost:5000

# Single match between two (or more) bots
python3 sandbox/match.py bots/A/bot.py bots/B/bot.py --hands 200 [--verbose] [--json]

# Validate a submission bot (static AST + behavioural checks)
python3 sandbox/validator.py bots/skantbot7/bot.py

# Engine unit tests
python3 -m pytest tests/

# Harness: compare two bots against opponent pool with CRN
python3 -m harness.cli compare <bot_a/bot.py> <bot_b/bot.py> \
    --mode 6max --seeds 50 --n-tables 20 --hands 400 --workers 28

# Harness: baseline / heldout reports
python3 -m harness.baseline --mode 6max
python3 -m harness.baseline_heldout --mode 6max

# Optuna sweep over skantbot's Config — see harness/sweep.py for full args
python3 -m harness.sweep --trials 1500 --seeds 40 --workers 16 \
    --study-name <name> --storage sqlite:///harness/results/<name>.db
```

`USE_DOCKER=true` switches `sandbox/match.py` from subprocess mode to the locked-down Docker sandbox (`sandbox/Dockerfile`, image `fullhouse-sandbox:latest`).

## Bot contract (load-bearing for everything)

A bot is a single `bot.py` exposing `decide(game_state: dict) -> dict`. Communication with the runner is newline-delimited JSON over stdin/stdout. **2s budget per call**, **no network/filesystem**, **256 MB RAM / 0.5 CPU** under Docker. Crashes auto-fold the hand. Full schema in `README.md`.

After the hand resolves, the runner sends one extra `hand_complete` state to every bot (with `all_hole_cards` injected for stat-tracking) — `decide()` may be called for this terminal broadcast even though no action is required. See `sandbox/match.py:_play_hand` and the bots that track opponent stats.

## Two flavours of skantbot

This is the most important architectural split in the harness:

- **Submission bot** (`bots/skantbot*/bot.py`, `harness/skantbot_tunable/bot.py`) — MUST NOT `import os`. The validator's static AST check rejects `os` regardless of usage (see `BOT_BUGS.md`). Best params from sweeps are **baked in as `Config` defaults**.
- **Dev bot** (`harness/skantbot7_2_dev/bot.py`, `harness/skantbot_dev/bot.py`, etc.) — keeps `load_config_from_env()` reading `SKANT_<FIELD>` env vars so the harness can inject trial parameters. `harness/opponents/registry.py:SKANTBOT_TUNABLE_PATH` currently points at the latest dev bot, and `harness/match_runner.py:_run_one_match` sets the env vars per trial.

Workflow: tune the dev bot via `harness.sweep`, then port best params into the submission bot's `Config` defaults and re-run `sandbox/validator.py` before shipping.

## CRN (Common Random Numbers) — do not break this

`harness/match_runner.py:compare()` runs 4 matches per (opponent, seed): A normal, A swapped, B normal, B swapped, all sharing the same `seed`, so both candidates see the identical shuffled decks. Positional bias cancels in the swap, and the paired difference's variance collapses across the shared randomness.

Acceptance test: `compare(path_X, path_X, pool, n_seeds=5)` must produce `paired_diff_mean == 0.0` exactly for every opponent. Any change to bot.py, the engine, or the runner that introduces nondeterminism (unseeded RNG, dict-order dependence, wall-clock branching, floating-point reordering) silently invalidates every sweep result. Seed all RNG from `hand_id` or the injected seed — never from `random.random()` / `time.time()`.

The fast self-compare path (`bot_a_path == bot_b_path`) only runs 2 matches per seed and copies a_* onto b_*; preserve that branch.

## Opponent pools

`harness/opponents/registry.py` defines the canonical pools — never hand-roll a pool, always go through `load_pool(include_heldout=...)` and `validate_pool()`. The training pool (`TRAIN_EXPANDED`) mixes reference bots, archetypes, and LLM-generated bots; `UNSEEN_VALIDATION` is the holdout used to catch overfitting. The reference-bot entries are symlinks under `harness/opponents/reference/` — if you see `FileNotFoundError` from `validate_pool`, a symlink is broken.

## Modes: `hu` vs `6max`

`compare()` and the engine support heads-up and 6-max. The 6-max path runs multiple tables per seed and is aggregated by `aggregate_by_opponent()` before display — any new analysis code needs to branch on `args.mode` and call the aggregator before reading `a_mean`/`b_mean`/`paired_diff_*`. The `code-reviewer` agent specifically flags missing mode handling.

## Agents

`.claude/agents/` defines three local subagents for this repo. Use them rather than re-implementing their roles:

- `harness-runner` (haiku) — runs `harness.cli compare` / `harness.baseline` and reports numbers.
- `skantbot-implementer` (sonnet) — applies a specific, agreed code change to bot.py or harness files; always runs the validator after touching a submission bot.
- `code-reviewer` (sonnet) — pre-commit review focused on CRN preservation, mode branching, float-determinism, and validator pass.

## House rules from `BOT_BUGS.md` / contributing

- Don't `import os` in any file under `bots/skantbot*/` that's a submission candidate. Use the dev/tunable shim for env-driven config.
- Don't modify `engine/game.py`, `sandbox/runner.py`, or `db/schema.sql` — frozen pre-event.
- `harness/results/*.db` is the Optuna study state; it's in `.gitignore` and should never be committed.
- Bot-process stderr is best-effort drained, not captured per-action — don't rely on stderr to surface bot bugs during a match; use the bot's own decision logs (`decision_log_*.jsonl`).
