# Fullhouse season 2

## Mission

Build the bot that wins season 2 of the Fullhouse Hackathon (London, Q1 2027; Munich, Q2 2027). The season 2 rules and starter kit are not published yet. The organisers say it will reward adapting to opponent populations during play. So build a strong bot for last season's game, and build tools that carry over if the game changes.

## How compute is spent

The budget on this project is model compute, not human time. Guneet is mostly away, so do not wait on him and do not plan by the calendar. Your compute is for thinking. Cheaper models do the doing.

The lead session, on the most capable model, does four things: decides what matters next, writes briefs for workers, judges the evidence that comes back, and thinks up ideas no other team will have. It does not read long files end to end, browse the web, write routine code, generate bots in bulk, watch experiments run or dig through logs.

Everything else goes to sub-agents on cheaper models, chosen per task:
- Haiku: searching, fetching, running commands and reporting the output, formatting, mechanical edits, bulk generation of simple bots.
- Sonnet: writing and reviewing code, analysing results, reading papers and repositories and summarising them.
- The lead model: only when the task is itself a design question, or a cheaper model has failed at it twice.

Delegating well:
- A brief gives the goal, the inputs as paths, the exact deliverable (a file path and a format), the test that shows it is done, and a word limit for the reply.
- Workers write results to files and reply with a short summary. Large outputs never come back into the lead's context.
- Run independent jobs in parallel. Long CPU jobs run in the background. Do not sit waiting on them.
- Check cheaply. Workers return the command and its output. Spot-check with a grep or one re-run. For a claim that matters, have a second cheap agent check it independently.
- Keep the lead's context small. Files are the memory: `STATUS.md`, `EXPERIMENTS.md`, `IDEAS.md`. Start a fresh session sooner than carry a huge one.

What the saved compute is for:
- At every gate, and whenever a result is surprising, stop and think properly. What did this show? What is the non-obvious next move? What would no other team try?
- Keep `IDEAS.md` going the whole time: each idea, why it might work in this game, and the cheapest test that would kill it. Wild ideas belong there. The test decides, not the first impression.
- Send cheap research agents after niche sources: papers, theses, repositories, forums, post-mortems from other bot contests, other games with hidden information. They bring back short summaries. You combine and judge.

Waste to avoid: re-running an experiment without a new question, parameter sweeps against a pool the bot can memorise, redoing work already in `docs/season2/`, polishing code that has not yet shown it helps, long narration.

Writing code is fast for agents. The slow part is running enough hands to trust a result, and that is CPU time on this machine. Start long runs early and size them to the machine.

## Read first

- `docs/season2/strategy.md`: the plan, the ideas and the build order
- `docs/season2/opponent-pool.md`: the pool every result is judged against
- `docs/season2/season1-results.md`: real results from last season
- `docs/season2/finalist-bots-code-review.md`: how last year's posted finalist bots play
- `docs/season2/repo-audit.md`: audit of this repo and the official engine
- `docs/season2/research.md`: literature and field intelligence, with sources
- `docs/season2/notes/`: the raw research notes behind `research.md`

The older planning files in `docs/season1/` (`Tournament analysis.md`, `PLAN_*`, `V8*`, `REMEDIATION_*`) are history. Their lessons are summarised in `repo-audit.md`. Their format facts are stale (200 hands, 256 MB, 32 finalists).

## Ground truth

From the official season 1 engine, github.com/uzlez/fullhouse-engine at commit a80b269 (24 May 2026):

- Six-player No-Limit Hold'em, blinds 50/100, no antes, 10,000 chips each. Stacks carry over between hands. A bot that loses its stack is dropped for the rest of the match. Score is final stack minus 10,000.
- 2 seconds per decision, half a CPU core, 768 MB, Python 3.10, eval7 0.1.7, numpy 1.26.4, scipy 1.13.0, treys 0.1.8, scikit-learn 1.5.2. A timeout, exception or illegal action is a fold.
- Upload: `bot.py` up to 5 MB plus an optional read-only `data/` folder up to 200 MB, read at import time only. A warm-up call with 30 seconds allowed comes before the first hand.
- Not allowed: threading, multiprocessing, subprocess, pickle, sockets, ctypes, importlib, eval or exec, file writes, any network call.
- The bot receives action requests only. Each carries `match_action_log`: the last 200 actions at the table across hands, with `hand_num`, `seat`, `bot_id`, `action`, `amount`. It is never sent hand results, showdowns or other players' cards. A `{"type": "warmup"}` message arrives first.
- This repo's own `sandbox/` and `harness/` are an older copy and do not match the above. They broadcast `hand_complete` with every player's cards. skantbot8's opponent model only updates on `hand_complete` (`bots/skantbot8/bot.py:706`) and never reads `match_action_log`, so it very probably never ran in the real event.

## Rules of evidence

1. Nothing counts unless it ran in the real sandbox. A fast in-process runner is for exploring, and only once a test shows it gives the same decisions and results as the Docker sandbox on the same seeds.
2. Every feature proves it fired. A debug build counts how often each module changed a decision. A count of zero in a sandbox match means the feature is dead, whatever any report says.
3. A claim about code comes with file and line. A claim about a result comes with the command, the seeds and the output. Never state something about code you have not read.
4. Three opponent sets: develop, validate, sealed. Never tune against validate or sealed. Log every look at sealed.
5. Paired comparisons only: same decks, all seat rotations, an interval on the difference, and a bar stated before the run. Report the average and the worst scenario.
6. Few dials. Prefer structure and computed decisions to tuned numbers.
7. Legal game actions only. Nothing that touches the sandbox, other bots' files or the clock.
8. Third-party bots are untrusted code. Read before running, and run only inside the sandbox container with no network.

## How to work

- Work the way "How compute is spent" says, in every session.
- Log every experiment in `EXPERIMENTS.md`: the question, the command, the seeds, the result with its interval, the decision.
- End every session by rewriting `STATUS.md`, one page at most: the bottom line first, in plain English, with numbers; what is verified and what is not; what is blocked; the next step. `STATUS.md` is what gets reviewed from outside, so give every claim in it a file and line or a command that can be re-run.
- At the start of every session check github.com/uzlez/fullhouse-engine and fullhousehackathon.com for season 2 rules or a new kit. If anything has changed, report the differences before doing anything else.
- Do not push to any remote until Guneet says which remote to use. The existing remote is public.
- Ask before spending money or deleting data. Otherwise keep going.
- New ideas beyond the plan are wanted. Test them the same way as everything else.
---

> NOTE ADDED BY THE FOLD (21 Dec 2026; not part of either original): there is now ONE tree. The text above is the season 2 file, the text below is the season 1 root file; both are verbatim. Read the season 2 part first and let it win any conflict. Paths in both parts now resolve at this root (`season2-handoff` is a symlink to `.`, so old absolute paths still work). Season 1 copies the fold displaced (engine, sandbox, db, demo.py, venv, three bots) are under `archive/season1/displaced/`; the legacy harness uses last season's aggressor and shark from there. The originals are kept byte for byte: this root file as `archive/season1/displaced/CLAUDE.md`, the season 2 file as `docs/season2/CLAUDE.season2.md`. Where the season 1 commands below now live: `sandbox/` is the OFFICIAL season 2 sandbox (match.py, runner.py, validator.py, Dockerfile); the legacy match and validator commands (with `--protocol {legacy,official}` and `--rules official`) are `python3 harness/match_cli.py ...` and `python3 harness/validator_cli.py ...` (read `sandbox/match.py` / `sandbox/validator.py` below as those); last season's `runner.py` and `Dockerfile` are in `archive/season1/displaced/sandbox/`.

---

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
